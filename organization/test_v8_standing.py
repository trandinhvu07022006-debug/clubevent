"""V8 · Vòng đời thành viên: bảo lưu, đình chỉ, rời CLB, khai trừ và tái gia nhập (quyết định 40)."""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from notifications.models import Notification
from organization.models import GrantBundleCode, LifecycleEventType, PositionCode
from organization.services import (
    GovernanceError,
    appoint_officer,
    approve_club_member,
    bootstrap_organization_catalog,
    grant_delegated_permissions,
    mark_member_left_club,
    restore_club_member,
    send_leave_reminders,
    suspend_club_member,
)
from recruitment.models import RecruitmentRound
from recruitment.services import eligibility


def fresh(user):
    return User.objects.get(pk=user.pk)


class StandingTests(TestCase):
    @staticmethod
    def user(name, role=Role.GUEST):
        return User.objects.create_user(name, email=f"{name}@example.test", password="x", full_name=name, role=role,
                                        email_verified_at=timezone.now())

    @classmethod
    def setUpTestData(cls):
        catalog = bootstrap_organization_catalog()
        cls.pos = catalog["positions"]
        cls.media, cls.specialty = catalog["departments"]["MEDIA_EVENT"], catalog["departments"]["SPECIALTY"]
        cls.admin, cls.chair = cls.user("st_admin", Role.ADMIN), cls.user("st_chair")
        appoint_officer(cls.admin, cls.chair, cls.pos[PositionCode.CHAIRMAN])
        cls.chair = fresh(cls.chair)
        cls.member = cls.user("st_member")
        approve_club_member(cls.chair, cls.member, departments=[cls.media])
        cls.member = fresh(cls.member)
        cls.later = timezone.now() + timedelta(days=60)

    def events(self):
        return set(self.member.lifecycle_events.values_list("event_type", flat=True))

    def test_leave_pauses_access_without_being_a_punishment(self):
        with self.assertRaisesMessage(GovernanceError, "ngày dự kiến"):
            suspend_club_member(self.chair, self.member, "Đi thực tập", on_leave=True)
        cm = suspend_club_member(self.chair, self.member, "Đi thực tập", suspended_until=self.later, on_leave=True)
        self.assertEqual((cm.state_label, cm.on_leave), ("Bảo lưu", True))
        member = fresh(self.member)
        self.assertFalse(member.has_active_club_access)
        self.assertFalse(member.is_locked)
        self.client.force_login(member)
        page = self.client.get(reverse("accounts:membership_status"))
        self.assertContains(page, "Bảo lưu")
        self.assertNotContains(page, "submit_appeal")
        self.assertEqual(self.client.get(reverse("registrations:my_tickets")).status_code, 200)
        self.assertRedirects(self.client.get(reverse("organization:workspace_home")), reverse("accounts:membership_status"))
        restore_club_member(self.chair, self.member)
        self.assertTrue(fresh(self.member).has_active_club_access)
        self.assertLessEqual({LifecycleEventType.ON_LEAVE, LifecycleEventType.RESTORED}, self.events())
        with self.assertRaises(GovernanceError):
            restore_club_member(self.chair, self.member)

    def test_end_of_leave_is_announced_once_and_not_applied_automatically(self):
        cm = suspend_club_member(self.chair, self.member, "Đi thực tập", suspended_until=self.later, on_leave=True)
        self.assertEqual(send_leave_reminders(), 0)
        type(cm).objects.filter(pk=cm.pk).update(suspended_until=timezone.now() - timedelta(hours=1))
        self.assertEqual(send_leave_reminders(), 2)
        self.assertEqual(send_leave_reminders(), 0)
        self.assertEqual(set(Notification.objects.filter(title="Hết hạn bảo lưu").values_list("user", flat=True)),
                         {self.member.pk, self.chair.pk})
        cm.refresh_from_db()
        self.assertEqual(cm.state_label, "Bảo lưu")

    def test_expelled_member_can_only_return_through_the_chairman(self):
        vice = self.user("st_vice")
        appt = appoint_officer(self.admin, vice, self.pos[PositionCode.VICE_CHAIRMAN])
        grant_delegated_permissions(self.chair, appt, GrantBundleCode.PORTFOLIO_HR, "Nhân sự")
        cm = mark_member_left_club(self.chair, self.member, reason="Vi phạm nghiêm trọng", expelled=True)
        self.assertEqual((cm.status, cm.state_label), ("LEFT", "Khai trừ"))
        now = timezone.now()
        rnd = RecruitmentRound.objects.create(name="HK2", opens_at=now, closes_at=now + timedelta(days=3))
        self.assertIn("khai trừ", eligibility(fresh(self.member), rnd))
        with self.assertRaisesMessage(GovernanceError, "khai trừ"):
            approve_club_member(fresh(vice), self.member, departments=[self.media])
        cm = approve_club_member(self.chair, self.member, departments=[self.media], note="Đã khắc phục")
        self.assertEqual(cm.state_label, "Thành viên chính thức")
        self.assertIn(LifecycleEventType.REJOINED, self.events())

    def test_alumni_keep_their_code_when_they_rejoin(self):
        code = self.member.club_membership.member_code
        mark_member_left_club(self.chair, self.member, reason="Tốt nghiệp")
        with self.assertRaises(GovernanceError):
            mark_member_left_club(self.chair, self.member, reason="Tốt nghiệp")
        self.assertEqual(approve_club_member(self.chair, self.member, departments=[self.specialty]).member_code, code)

    def test_governance_page_records_each_decision(self):
        self.client.force_login(self.chair)
        url = reverse("organization:governance_center")
        self.assertContains(self.client.get(url), "Đổi tư cách")
        send = {"action": "change_standing", "user_id": self.member.pk, "reason": "Đi thực tập"}
        self.client.post(url, {**send, "kind": "LEAVE", "until": f"{timezone.localtime(self.later):%Y-%m-%d}"})
        self.assertEqual(fresh(self.member).club_membership.state_label, "Bảo lưu")
        self.client.post(url, {**send, "kind": "ALUMNI"})
        self.assertEqual(fresh(self.member).club_membership.state_label, "Cựu thành viên")
        self.client.post(url, {**send, "user_id": self.chair.pk, "kind": "LEFT"})
        self.assertEqual(fresh(self.chair).club_membership.status, "ACTIVE")
