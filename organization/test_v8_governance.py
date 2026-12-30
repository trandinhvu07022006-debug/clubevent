"""V8 · Quyền theo nhiệm kỳ, thẩm quyền bổ nhiệm, tách nhiệm vụ và đồng bộ Ban cũ."""
from datetime import timedelta
from io import StringIO

from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, Role, User
from accounts.selectors import btc_members, club_members
from notifications.models import Notification
from organization.models import (
    Appointment,
    DepartmentMembership,
    GrantBundleCode,
    MemberLifecycleEvent,
    PositionCode,
)
from organization.permissions import PermissionEngine
from organization.services import (
    GovernanceError,
    add_member_to_department,
    appoint_officer,
    approve_club_member,
    bootstrap_organization_catalog,
    close_expired_appointments,
    end_appointment,
    extend_appointment,
    grant_delegated_permissions,
    restore_club_member,
    revoke_permission_grant,
    send_term_reminders,
    set_primary_department,
    suspend_club_member,
    transfer_member_department,
)
from organizing.models import Department as LegacyDepartment


def fresh(user):
    return User.objects.get(pk=user.pk)


class ClubCase(TestCase):
    """CLB tối thiểu cho các bài kiểm thử quản trị: ba Ban, một Admin và một Chủ nhiệm."""

    @classmethod
    def setUpTestData(cls):
        catalog = bootstrap_organization_catalog()
        cls.depts, cls.pos = catalog["departments"], catalog["positions"]
        cls.media, cls.specialty = cls.depts["MEDIA_EVENT"], cls.depts["SPECIALTY"]
        cls.admin = cls.user("v8_admin", role=Role.ADMIN)
        cls.chair = cls.user("v8_chair")
        appoint_officer(cls.admin, cls.chair, cls.pos[PositionCode.CHAIRMAN])
        cls.chair = fresh(cls.chair)

    @staticmethod
    def user(name, role=Role.GUEST):
        return User.objects.create_user(
            name, email=f"{name}@example.test", password="x", full_name=name, role=role,
            email_verified_at=timezone.now(),
        )

    def head_of(self, dept, name="v8_head"):
        user = self.user(name)
        appt = appoint_officer(self.chair, user, self.pos[PositionCode.DEPT_HEAD], department=dept)
        return fresh(user), appt


class GovernanceV8Tests(ClubCase):
    # --- Quyền theo nhiệm kỳ -------------------------------------------------
    def test_guest_promoted_to_leadership_gets_rights_without_lead_role(self):
        self.assertEqual(self.chair.role, Role.MEMBER)
        self.assertTrue(self.chair.is_lead and self.chair.is_staff_btc and self.chair.is_club_member)
        self.assertIn(self.chair, btc_members())
        self.assertIn(self.chair, club_members())

    def test_term_end_revokes_derived_rights_and_keeps_independent_role(self):
        head, appt = self.head_of(self.media)
        self.assertTrue(head.is_lead)
        end_appointment(self.chair, appt, "Bàn giao")
        self.assertFalse(fresh(head).is_lead)
        self.assertTrue(fresh(head).is_club_member)

        granted = self.user("v8_btc", role=Role.LEAD)
        appt = appoint_officer(self.chair, granted, self.pos[PositionCode.DEPT_HEAD], department=self.specialty)
        end_appointment(self.chair, appt)
        self.assertTrue(fresh(granted).is_lead)

    def test_future_term_gives_no_rights_yet(self):
        user = self.user("v8_future")
        appoint_officer(
            self.chair, user, self.pos[PositionCode.VICE_CHAIRMAN],
            starts_at=timezone.now() + timedelta(days=3),
        )
        self.assertFalse(fresh(user).is_lead)

    def test_suspension_closes_btc_rights_even_with_lead_role(self):
        user = self.user("v8_susp", role=Role.LEAD)
        approve_club_member(self.chair, user, [self.media])
        suspend_club_member(self.chair, user, "Vi phạm nội quy")
        user = fresh(user)
        self.assertFalse(user.is_lead or user.is_staff_btc or user.is_club_member)
        self.assertNotIn(user, btc_members())
        restore_club_member(self.chair, user)
        self.assertTrue(fresh(user).is_lead)

    def test_core_member_reviews_and_teaches_only_when_assigned(self):
        head, _ = self.head_of(self.specialty)
        core = self.user("v8_core")
        approve_club_member(self.chair, core, [self.specialty])
        appt = appoint_officer(head, core, self.pos[PositionCode.CORE_MEMBER], department=self.specialty)

        def allowed(code, department=self.specialty):
            return PermissionEngine.authorize(fresh(core), code, department=department)

        self.assertFalse(allowed("dept.task.approve") or allowed("dept.training.manage"))
        grant = grant_delegated_permissions(head, appt, GrantBundleCode.BUNDLE_TASK_OPS, "Phụ trách nhóm", department=self.specialty)
        grant_delegated_permissions(head, appt, GrantBundleCode.BUNDLE_TRAINING_CONTENT, "Trợ giảng", department=self.specialty)
        self.assertTrue(allowed("dept.task.approve") and allowed("dept.training.manage"))
        self.assertFalse(allowed("dept.task.approve", self.media))
        self.assertFalse(allowed("dept.member.manage") or allowed("dept.deputy.appoint"))
        for bundle in (GrantBundleCode.BUNDLE_HR_SCREENING, GrantBundleCode.CUSTOM, GrantBundleCode.PORTFOLIO_HR):
            with self.assertRaises(GovernanceError):
                grant_delegated_permissions(head, appt, bundle, "Thử", department=self.specialty)
        revoke_permission_grant(head, grant)
        self.assertFalse(allowed("dept.task.approve"))
        self.assertTrue(allowed("dept.training.manage"))

    def test_department_page_appoints_core_member(self):
        head, _ = self.head_of(self.specialty)
        core = self.user("v8_core")
        approve_club_member(self.chair, core, [self.specialty])
        self.client.force_login(head)
        url = reverse("organization:department_appoint_deputy", args=[self.specialty.slug])
        self.client.post(url, {"user_id": core.pk, "position": "CORE_MEMBER"})
        appt = Appointment.objects.get(user=core, is_active=True)
        self.assertEqual(appt.position.code, PositionCode.CORE_MEMBER)
        self.client.post(reverse("organization:department_grant_bundle", args=[self.specialty.slug]),
                         {"appointment_id": appt.pk, "bundle_code": "BUNDLE_TASK_OPS"})
        self.assertTrue(PermissionEngine.authorize(fresh(core), "dept.task.assign", department=self.specialty))

    # --- Thẩm quyền bổ nhiệm (Quyết định 09) ----------------------------------
    def test_chairman_appoints_vices_and_heads_but_not_chairman_or_advisor(self):
        vices = [self.user("v8_vice1"), self.user("v8_vice2")]
        for vice in vices:
            appoint_officer(self.chair, vice, self.pos[PositionCode.VICE_CHAIRMAN])
        self.assertEqual(Appointment.objects.filter(
            position__code=PositionCode.VICE_CHAIRMAN, is_active=True).count(), 2)
        self.head_of(self.media)
        for code in (PositionCode.CHAIRMAN, PositionCode.ADVISOR):
            with self.assertRaises(PermissionDenied):
                appoint_officer(self.chair, self.user(f"x{code}"), self.pos[code])
        with self.assertRaises(PermissionDenied):
            appoint_officer(fresh(vices[0]), self.user("v8_y"),
                            self.pos[PositionCode.DEPT_HEAD], department=self.specialty)

    def test_head_appoints_only_inside_own_department(self):
        head, _ = self.head_of(self.media)
        inside, outside = self.user("v8_in"), self.user("v8_out")
        approve_club_member(self.chair, inside, [self.media])
        approve_club_member(self.chair, outside, [self.specialty])
        appoint_officer(head, inside, self.pos[PositionCode.DEPUTY_HEAD], department=self.media)
        with self.assertRaises(PermissionDenied):
            appoint_officer(head, outside, self.pos[PositionCode.DEPUTY_HEAD], department=self.specialty)

    def test_chairman_uses_governance_page_to_appoint_and_extend(self):
        self.client.force_login(self.chair)
        url = reverse("organization:governance_center")
        page = self.client.get(url)
        self.assertContains(page, 'value="DEPT_HEAD"')
        self.assertNotContains(page, 'value="CHAIRMAN"')
        user = self.user("v8_web")
        approve_club_member(self.chair, user, [self.media])
        end = timezone.localdate() + timedelta(days=60)
        self.client.post(url, {"action": "appoint_officer", "user_id": user.pk,
                               "position_code": "DEPT_HEAD", "department_id": self.media.pk,
                               "ends_on": end.isoformat()})
        appt = Appointment.objects.get(user=user)
        self.assertEqual(timezone.localtime(appt.ends_at).date(), end)
        later = end + timedelta(days=30)
        self.client.post(url, {"action": "extend_appointment", "appointment_id": appt.pk,
                               "ends_on": later.isoformat(), "reason": "Chờ đại hội"})
        appt.refresh_from_db()
        self.assertEqual(timezone.localtime(appt.ends_at).date(), later)

    # --- Nhiệm kỳ (Quyết định 13, 43) -----------------------------------------
    def test_default_term_is_twelve_months(self):
        appt = Appointment.objects.get(user=self.chair)
        self.assertAlmostEqual((appt.ends_at - appt.started_at).days, 365, delta=1)

    def test_expired_term_is_closed_with_grants_and_successor_can_start(self):
        vice = self.user("v8_vice")
        appt = appoint_officer(self.chair, vice, self.pos[PositionCode.VICE_CHAIRMAN])
        grant = grant_delegated_permissions(self.chair, appt, GrantBundleCode.PORTFOLIO_HR, "HR")
        head, head_appt = self.head_of(self.media)
        Appointment.objects.filter(pk__in=[appt.pk, head_appt.pk]).update(
            started_at=timezone.now() - timedelta(days=400), ends_at=timezone.now() - timedelta(days=1))
        self.assertFalse(fresh(head).is_lead)  # hết quyền ngay cả khi chu trình chưa chạy
        self.head_of(self.media, "v8_head2")   # khoá đơn nhiệm cũ được giải phóng
        self.assertEqual(close_expired_appointments(), 1)
        self.assertEqual(close_expired_appointments(), 0)
        grant.refresh_from_db()
        self.assertFalse(grant.is_active)
        self.assertTrue(MemberLifecycleEvent.objects.filter(user=vice, event_type="ROLE_ENDED").exists())

    def test_term_reminders_are_sent_once_per_stage(self):
        head, appt = self.head_of(self.media)
        for days, expected in ((40, 0), (29, 2), (28, 0), (13, 2), (6, 2), (5, 0)):
            Appointment.objects.filter(pk=appt.pk).update(ends_at=timezone.now() + timedelta(days=days))
            self.assertEqual(send_term_reminders(), expected, days)
        self.assertEqual(Notification.objects.filter(user=head, title__startswith="Nhiệm kỳ").count(), 3)

    def test_extension_requires_reason_and_later_date(self):
        _, appt = self.head_of(self.media)
        for end, reason in ((appt.ends_at - timedelta(days=1), "x"), (appt.ends_at + timedelta(days=9), " ")):
            with self.assertRaises(GovernanceError):
                extend_appointment(self.chair, appt, end, reason)

    # --- Tách nhiệm vụ ----------------------------------------------------------
    def test_duties_are_separate_and_conflicting_ones_rejected(self):
        vice = self.user("v8_fin")
        appt = appoint_officer(self.chair, vice, self.pos[PositionCode.VICE_CHAIRMAN])
        grant_delegated_permissions(self.chair, appt, GrantBundleCode.FINANCE_MAKER, "Thủ quỹ")
        can = lambda code: PermissionEngine.authorize(fresh(vice), code)  # noqa: E731
        self.assertTrue(can("club.finance.create_transaction"))
        for code in ("club.finance.approve_transaction", "club.document.manage_confidential",
                     "club.report.export", "ai.studio.view"):
            self.assertFalse(can(code), code)
        with self.assertRaises(GovernanceError):
            grant_delegated_permissions(self.chair, appt, GrantBundleCode.FINANCE_CHECKER, "x")
        with self.assertRaises(GovernanceError):
            grant_delegated_permissions(self.chair, appt, GrantBundleCode.PORTFOLIO_FINANCE_DOC, "x")

    def test_only_the_export_duty_exports_the_ledger(self):
        """Xem, lập, duyệt và đối soát đều không kéo theo quyền xuất sổ; quyền xuất sổ không mở báo cáo khác của CLB."""
        from evaluations.analytics import can_view_club_analytics
        from finance.services import can_export_ledger, can_view_club_finance

        for bundle in (GrantBundleCode.FINANCE_VIEW, GrantBundleCode.FINANCE_MAKER, GrantBundleCode.FINANCE_CHECKER,
                       GrantBundleCode.FINANCE_RECONCILE, GrantBundleCode.FINANCE_EXPORT):
            user = self.user(f"v8_{bundle.lower()}")
            approve_club_member(self.chair, user, [self.media])
            appt = appoint_officer(self.chair, user, self.pos[PositionCode.CORE_MEMBER], department=self.media)
            grant_delegated_permissions(self.chair, appt, bundle, "Phân công")
            user = fresh(user)
            self.assertTrue(can_view_club_finance(user), bundle)
            self.assertEqual(can_export_ledger(user), bundle == GrantBundleCode.FINANCE_EXPORT, bundle)
            self.assertFalse(can_view_club_analytics(user), bundle)

    def test_duty_does_not_open_department_management(self):
        user = self.user("v8_core")
        approve_club_member(self.chair, user, [self.media])
        appt = appoint_officer(self.chair, user, self.pos[PositionCode.CORE_MEMBER], department=self.media)
        grant_delegated_permissions(self.chair, appt, GrantBundleCode.FINANCE_MAKER, "Thủ quỹ")
        user = fresh(user)
        self.assertTrue(PermissionEngine.authorize(user, "club.finance.create_transaction"))
        self.assertEqual(PermissionEngine.get_department_access_mode(user, self.media), "MEMBER")

    def test_advisor_cannot_receive_duties(self):
        advisor = self.user("v8_adv")
        appt = appoint_officer(self.admin, advisor, self.pos[PositionCode.ADVISOR])
        with self.assertRaises(GovernanceError):
            grant_delegated_permissions(self.chair, appt, GrantBundleCode.FINANCE_VIEW, "x")

    # --- Ban chính & đồng bộ Ban cũ -------------------------------------------
    def test_primary_and_concurrent_departments(self):
        user = self.user("v8_multi")
        cm = approve_club_member(self.chair, user, [self.media])
        add_member_to_department(self.chair, fresh(user), self.specialty)
        cm.refresh_from_db()
        self.assertEqual(cm.primary_department, self.media)
        set_primary_department(self.chair, user, self.specialty)
        transfer_member_department(self.chair, user, self.specialty, self.depts["TECHNICAL"])
        cm.refresh_from_db()
        self.assertEqual(cm.primary_department, self.depts["TECHNICAL"])

    def test_legacy_department_follows_canonical_membership_and_head(self):
        old = LegacyDepartment.objects.create(name="Truyền thông sự kiện", slug="truyen-thong")
        head, appt = self.head_of(self.media)
        old.refresh_from_db()
        self.assertEqual((old.canonical, old.lead), (self.media, head))
        self.assertTrue(old.members.filter(pk=head.pk).exists())
        self.assertEqual(LegacyDepartment.objects.filter(canonical=self.media).count(), 1)
        end_appointment(self.chair, appt)
        old.refresh_from_db()
        self.assertIsNone(old.lead)
        transfer_member_department(self.chair, head, self.media, self.specialty)
        self.assertFalse(old.members.filter(pk=head.pk).exists())
        self.assertTrue(LegacyDepartment.objects.get(canonical=self.specialty).members.filter(pk=head.pk).exists())
        suspend_club_member(self.chair, head, "Tạm nghỉ")
        self.assertFalse(LegacyDepartment.objects.filter(members=head).exists())

    def test_failed_revocation_rolls_back_the_whole_transfer(self):
        from unittest import mock

        user = self.user("v8_tx")
        approve_club_member(self.chair, user, [self.media])
        with mock.patch("programs.services.revoke_bound_document_acls", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                transfer_member_department(self.chair, user, self.media, self.specialty)
        self.assertEqual(
            DepartmentMembership.objects.get(user=user, department=self.media).status, "ACTIVE")

    # --- Dữ liệu cũ ---------------------------------------------------------------
    def test_audit_lead_roles_is_read_only_unless_applied(self):
        old = self.user("v8_old", role=Role.LEAD)
        appt = appoint_officer(self.chair, old, self.pos[PositionCode.DEPT_HEAD], department=self.media)
        end_appointment(self.chair, appt)
        kept = self.user("v8_kept", role=Role.LEAD)
        appt = appoint_officer(self.chair, kept, self.pos[PositionCode.DEPT_HEAD], department=self.specialty)
        AuditLog.write(self.admin, "Gán role", kept, "Thành viên -> Trưởng BTC")
        out = StringIO()
        call_command("audit_lead_roles", stdout=out)
        self.assertIn("v8_old", out.getvalue())
        self.assertNotIn("v8_kept", out.getvalue())
        self.assertEqual(fresh(old).role, Role.LEAD)
        call_command("audit_lead_roles", "--apply", stdout=out)
        self.assertEqual((fresh(old).role, fresh(kept).role), (Role.MEMBER, Role.LEAD))
