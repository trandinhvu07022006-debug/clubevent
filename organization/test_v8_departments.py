"""V8 · Cơ cấu Ban: thành lập, đổi tên, hợp nhất, ngừng hoạt động (quyết định 07)."""
from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog
from events.models import Event, EventStatus
from notifications.models import Notification
from operations.models import ClubEventProfile, ClubTask, EventDepartmentRole
from operations.services import create_and_assign_task, create_club_event
from organization import departments
from organization.models import (
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    GrantBundleCode,
    MembershipApplication,
    PositionCode,
)
from organization.services import (
    GovernanceError,
    add_member_to_department,
    appoint_officer,
    approve_club_member,
    grant_delegated_permissions,
    suspend_club_member,
)
from organizing.models import Department as LegacyDepartment, Task
from programs.models import ConfidentialDocument
from recruitment.models import RecruitmentRound

from .test_v8_governance import ClubCase, fresh

REASON = "Gộp để tập trung nhân sự học kỳ mới"


class DepartmentStructureTests(ClubCase):
    def vice(self, *bundles):
        user = self.user("v8_vice")
        approve_club_member(self.chair, user, [self.media])
        appointment = appoint_officer(self.chair, user, self.pos[PositionCode.VICE_CHAIRMAN])
        for bundle in bundles:
            grant_delegated_permissions(self.chair, appointment, bundle, reason="Phụ trách mảng")
        return fresh(user)

    def member(self, name, *depts):
        user = self.user(name)
        approve_club_member(self.chair, user, list(depts))
        return fresh(user)

    # --- Thành lập và đổi tên ------------------------------------------------
    def test_new_department_appears_everywhere(self):
        self.client.force_login(self.chair)
        url = reverse("organizing:department_create")
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {"name": "Ban Đối ngoại", "icon": "bi-briefcase",
                                          "short_description": "Tài trợ và khách mời"})
        department = Department.objects.get(name="Ban Đối ngoại")
        self.assertEqual((department.slug, department.code, department.is_active), ("doi-ngoai", "DOI_NGOAI", True))
        self.assertRedirects(response, department.legacy_department.get_absolute_url())
        for page in ("organizing:department_list", "organization:governance_center", "recruitment:home"):
            self.assertContains(self.client.get(reverse(page)), "Ban Đối ngoại", msg_prefix=page)
        self.assertEqual(self.client.get(reverse("organization:department_detail", args=["doi-ngoai"])).status_code, 200)
        self.assertTrue(AuditLog.objects.filter(action="Thành lập Ban", target="Ban Đối ngoại").exists())

    def test_name_must_be_new_and_icon_from_the_list(self):
        self.client.force_login(self.chair)
        url = reverse("organizing:department_create")
        for data in ({"name": "ban  kỹ THUẬT", "icon": "bi-people"}, {"name": "", "icon": "bi-people"},
                     {"name": "Ban X", "icon": 'bi-x" onmouseover="alert(1)'}):
            with self.subTest(data=data):
                self.assertEqual(self.client.post(url, data).status_code, 200)
        self.assertEqual(Department.objects.count(), 3)

    def test_rename_keeps_the_links_and_updates_both_lists(self):
        self.member("v8_sync", self.media)
        departments.update_department(self.chair, self.media, name="Ban Truyền thông", icon="bi-megaphone")
        media = Department.objects.get(pk=self.media.pk)
        self.assertEqual((media.name, media.slug, media.code), ("Ban Truyền thông", "truyen-thong-su-kien", "MEDIA_EVENT"))
        self.assertEqual(LegacyDepartment.objects.get(canonical=media).name, "Ban Truyền thông")

    def test_a_name_left_behind_in_the_old_list_does_not_block_a_new_department(self):
        """Ban đã đổi tên từ trước V8 nhưng danh sách cũ còn tên cũ và đường dẫn cũ."""
        row = LegacyDepartment.objects.create(name="Ban Hậu cần", slug="hau-can", canonical=self.specialty)
        department = departments.create_department(self.chair, name="Ban Hậu cần")
        row.refresh_from_db()
        self.assertEqual((row.name, row.canonical), (self.specialty.name, self.specialty))
        self.assertEqual((department.legacy_department.name, department.slug), ("Ban Hậu cần", "hau-can-2"))
        self.assertNotEqual(department.legacy_department.pk, row.pk)

    def test_a_department_that_only_exists_in_the_old_list_is_not_duplicated(self):
        old = LegacyDepartment.objects.create(name="Ban Hậu cần", slug="hau-can")
        for change in (lambda: departments.create_department(self.chair, name="hậu cần"),
                       lambda: departments.update_department(self.chair, self.media, name="Ban Hậu Cần")):
            with self.assertRaisesMessage(GovernanceError, "Đã có Ban Hậu cần"):
                change()
        self.assertEqual(departments.official(old).slug, "hau-can")

    def test_only_the_chairman_and_admin_change_the_structure(self):
        vice = self.vice(GrantBundleCode.PORTFOLIO_HR, GrantBundleCode.PORTFOLIO_OPS, GrantBundleCode.PORTFOLIO_EVENT)
        head, _ = self.head_of(self.specialty)
        for user in (vice, head):
            self.client.force_login(user)
            with self.subTest(user=user.username):
                self.assertEqual(self.client.get(reverse("organizing:department_create")).status_code, 403)
                self.assertNotContains(self.client.get(reverse("organizing:department_list")), "Thành lập Ban")
                for call in (lambda: departments.create_department(user, name="Ban Lậu"),
                             lambda: departments.merge_department(user, self.media, self.specialty, reason=REASON),
                             lambda: departments.deactivate_department(user, self.media, reason=REASON)):
                    self.assertRaises(PermissionDenied, call)
        self.assertTrue(departments.create_department(self.admin, name="Ban Hậu cần"))

    # --- Hợp nhất --------------------------------------------------------------
    def test_merge_moves_people_and_open_work_and_keeps_history(self):
        head, _ = self.head_of(self.media, "v8_media_head")
        both = self.member("v8_both", self.media, self.specialty)
        paused = self.member("v8_paused", self.media)
        suspend_club_member(self.chair, paused, reason="Bảo lưu", on_leave=True,
                            suspended_until=timezone.now() + timedelta(days=30))
        soon = timezone.now() + timedelta(days=7)
        task = create_and_assign_task(actor=head, department=self.media, title="Dựng clip", deadline=soon,
                                      assignees=[both])
        done = ClubTask.objects.create(department=self.media, title="Việc cũ", deadline=soon, created_by=head,
                                       workflow_status="APPROVED")
        old_row = Task.objects.create(title="Việc sự kiện", department=LegacyDepartment.objects.get(canonical=self.media))
        event = create_club_event(actor=head, lead_department=self.media, name="Họp Ban", location="A1", starts_at=soon)
        document = ConfidentialDocument.objects.create(code="QA-1", title="Kịch bản", department=self.media)
        round_ = RecruitmentRound.objects.create(name="Đợt 1", opens_at=timezone.now(), closes_at=soon)
        round_.departments.add(LegacyDepartment.objects.get(canonical=self.media))

        with self.captureOnCommitCallbacks(execute=True):
            departments.merge_department(self.chair, self.media, self.specialty, reason=REASON)

        for user in (head, both, paused):
            self.assertEqual(
                list(DepartmentMembership.objects.filter(user=user, status=DeptMembershipStatus.ACTIVE)
                     .values_list("department__code", flat=True)), ["SPECIALTY"], user.username)
            self.assertEqual(fresh(user).club_membership.primary_department, self.specialty)
        self.assertFalse(fresh(head).is_lead)
        self.assertEqual(fresh(paused).club_status, "SUSPENDED")
        for row in (task, old_row, document):
            row.refresh_from_db()
        done.refresh_from_db()
        self.assertEqual((task.department, document.department), (self.specialty, self.specialty))
        self.assertFalse(task.reassignment_needed)
        self.assertTrue(task.assignees.filter(user=both, is_active=True).exists())
        self.assertEqual(old_row.department.canonical, self.specialty)
        self.assertEqual(done.department, self.media)
        event.refresh_from_db()
        self.assertEqual(event.lead_department, self.specialty)
        self.assertEqual(list(EventDepartmentRole.objects.filter(club_event=event).values_list("department__code", "role_type")),
                         [("SPECIALTY", "LEAD")])
        self.assertEqual([d.canonical for d in round_.departments.all()], [self.specialty])
        self.assertFalse(Department.objects.get(pk=self.media.pk).is_active)
        self.assertTrue(Notification.objects.filter(user=both, title__contains="hợp nhất").exists())

        self.client.force_login(self.chair)
        page = self.client.get(reverse("organizing:department_list"))
        self.assertEqual([d.canonical_id for d in page.context["closed"]], [self.media.pk])
        self.assertNotIn(self.media.pk, [d.canonical_id for d in page.context["departments"]])

    def test_merge_waits_for_undecided_applications(self):
        guest = self.user("v8_guest")
        MembershipApplication.objects.create(user=guest, primary_department=self.media)
        with self.assertRaisesMessage(GovernanceError, "1 đơn gia nhập đang chờ"):
            departments.merge_department(self.chair, self.media, self.specialty, reason=REASON)
        self.assertTrue(Department.objects.get(pk=self.media.pk).is_active)

    def test_merge_needs_another_active_department_and_a_reason(self):
        technical = self.depts["TECHNICAL"]
        departments.deactivate_department(self.chair, technical, reason=REASON)
        for source, target, reason in ((self.media, self.media, REASON), (self.media, technical, REASON),
                                       (technical, self.media, REASON), (self.media, self.specialty, "gộp")):
            with self.subTest(source=source.code, target=target.code, reason=reason):
                self.assertRaises(GovernanceError, departments.merge_department, self.chair, source, target, reason=reason)

    def test_the_chairman_can_be_in_the_merged_department(self):
        add_member_to_department(self.chair, self.chair, self.media)
        appoint_officer(self.admin, self.chair, self.pos[PositionCode.CORE_MEMBER], department=self.media)
        departments.merge_department(self.chair, self.media, self.specialty, reason=REASON)
        self.assertTrue(DepartmentMembership.objects.filter(
            user=self.chair, department=self.specialty, status=DeptMembershipStatus.ACTIVE).exists())

    # --- Ngừng hoạt động và mở lại -------------------------------------------
    def test_a_department_with_people_or_work_cannot_be_closed(self):
        self.member("v8_stay", self.media)
        event = Event.objects.create(name="Đêm nhạc", location="A", capacity=10, status=EventStatus.DRAFT,
                                     starts_at=timezone.now() + timedelta(days=5),
                                     register_deadline=timezone.now() + timedelta(days=4))
        ClubEventProfile.objects.create(event=event, lead_department=self.media)
        self.client.force_login(self.chair)
        legacy = LegacyDepartment.objects.get(canonical=self.media)
        page = self.client.get(reverse("organizing:department_update", args=[legacy.slug]))
        self.assertContains(page, "1 thành viên đang sinh hoạt")
        self.assertContains(page, "1 sự kiện đang chuẩn bị hoặc diễn ra")
        response = self.client.post(reverse("organizing:department_delete", args=[legacy.slug]), {"reason": REASON}, follow=True)
        self.assertContains(response, "Hãy hợp nhất vào Ban khác hoặc bàn giao hết trước")
        self.assertTrue(Department.objects.get(pk=self.media.pk).is_active)

    def test_an_empty_department_closes_and_opens_again_without_losing_data(self):
        self.client.force_login(self.chair)
        department = departments.create_department(self.chair, name="Ban Thử nghiệm")
        document = ConfidentialDocument.objects.create(code="QA-2", title="Quy trình", department=department)
        self.client.post(reverse("organizing:department_delete", args=[department.slug]), {"reason": REASON}, follow=True)
        self.assertFalse(Department.objects.get(pk=department.pk).is_active)
        self.assertTrue(ConfidentialDocument.objects.filter(pk=document.pk, department=department).exists())
        self.assertNotContains(self.client.get(reverse("recruitment:home")), "Ban Thử nghiệm")
        with self.assertRaisesMessage(GovernanceError, "Hãy mở lại Ban đó"):
            departments.create_department(self.chair, name="Ban thử nghiệm")
        self.client.post(reverse("organizing:department_reopen", args=[department.slug]))
        self.assertTrue(Department.objects.get(pk=department.pk).is_active)

    def test_an_old_department_row_joins_the_official_structure(self):
        legacy = LegacyDepartment.objects.create(name="Ban Hậu cần", slug="hau-can")
        self.client.force_login(self.chair)
        self.assertEqual(self.client.get(reverse("organizing:department_update", args=["hau-can"])).status_code, 200)
        self.assertFalse(Department.objects.filter(slug="hau-can").exists())
        self.client.post(reverse("organizing:department_update", args=["hau-can"]), {
            "name": "Ban Hậu cần", "icon": "bi-box-seam", "display_order": 4})
        legacy.refresh_from_db()
        self.assertEqual((legacy.canonical.slug, legacy.canonical.icon), ("hau-can", "bi-box-seam"))
