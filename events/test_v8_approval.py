"""V8 · Sự kiện do một Ban lập phải qua Ban Chủ nhiệm trước khi mở đăng ký."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from notifications.models import Notification
from operations.models import ClubEventApprovalStatus, ClubEventProfile
from operations.services import review_club_event
from organization.models import GrantBundleCode, PositionCode
from organization.services import appoint_officer, approve_club_member, grant_delegated_permissions
from organization.test_v8_governance import ClubCase, fresh

from .access import can_create_events
from .models import Event, EventStatus, EventVisibility, TicketType
from .services import EventError, change_event_status


class EventApprovalTests(ClubCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.head = cls.user("v8_head")
        appoint_officer(cls.chair, cls.head, cls.pos[PositionCode.DEPT_HEAD], department=cls.media)
        cls.head = fresh(cls.head)
        cls.event_vice, cls.hr_vice = (
            cls.vice(name, bundle) for name, bundle in (
                ("v8_vice_event", GrantBundleCode.PORTFOLIO_EVENT), ("v8_vice_hr", GrantBundleCode.PORTFOLIO_HR)))

    @classmethod
    def vice(cls, name, bundle):
        user = cls.user(name)
        approve_club_member(cls.chair, user, [cls.media])
        appointment = appoint_officer(cls.chair, user, cls.pos[PositionCode.VICE_CHAIRMAN])
        grant_delegated_permissions(cls.chair, appointment, bundle, reason="Phụ trách mảng")
        return fresh(user)

    def create(self, user, **extra):
        self.client.force_login(user)
        starts = timezone.localtime() + timedelta(days=10)
        return self.client.post(reverse("events:create"), {
            "name": "Đêm acoustic", "category": "MUSIC", "location": "Sân A", "capacity": 50, "budget": 0,
            "starts_at": f"{starts:%Y-%m-%dT%H:%M}", "register_deadline": f"{starts - timedelta(days=1):%Y-%m-%dT%H:%M}",
            **extra}, follow=True)

    def test_who_may_plan_events(self):
        deputy = self.user("v8_deputy")
        approve_club_member(self.chair, deputy, [self.media])
        for user, allowed in ((self.chair, True), (self.event_vice, True), (self.head, True), (self.admin, True),
                              (self.hr_vice, False), (deputy, False)):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(can_create_events(fresh(user)), allowed)
                self.assertEqual(self.client.get(reverse("events:create")).status_code, 200 if allowed else 403)
                listing = self.client.get(reverse("events:list"))
                (self.assertContains if allowed else self.assertNotContains)(listing, reverse("events:create"))

    def test_a_department_event_opens_only_after_approval(self):
        page = self.create(self.head)
        event = Event.objects.get()
        profile = event.club_profile
        self.assertEqual((profile.approval_status, profile.lead_department), (ClubEventApprovalStatus.DRAFT, self.media))
        self.assertContains(page, "Thêm loại vé rồi gửi Ban Chủ nhiệm duyệt")
        self.assertNotContains(page, reverse("events:submit", args=[event.pk]))

        submit = reverse("events:submit", args=[event.pk])
        self.assertContains(self.client.post(submit, follow=True), "Hãy thêm ít nhất một loại vé")
        TicketType.objects.create(event=event, name="Vé mời", price=0, quota=30)
        with self.assertRaises(EventError):
            change_event_status(self.head, event, EventStatus.OPEN)
        self.assertNotContains(self.client.get(event.get_absolute_url()), "Mở đăng ký</option>")

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(submit)
        profile.refresh_from_db()
        self.assertEqual(profile.approval_status, ClubEventApprovalStatus.SUBMITTED)
        self.assertEqual(set(Notification.objects.filter(title__startswith="Sự kiện chờ duyệt").values_list(
            "user__username", flat=True)), {"v8_chair", "v8_vice_event"})

        with self.captureOnCommitCallbacks(execute=True):
            review_club_event(actor=self.event_vice, club_event=profile, approved=False, review_note="Đổi địa điểm")
        self.assertContains(self.client.get(event.get_absolute_url()), "Đổi địa điểm")
        self.assertTrue(Notification.objects.filter(user=self.head, title__startswith="Chưa duyệt").exists())
        self.client.post(submit)
        profile.refresh_from_db()
        review_club_event(actor=self.chair, club_event=profile, approved=True, auto_publish=True)
        event.refresh_from_db()
        self.assertEqual((event.status, event.visibility), (EventStatus.OPEN, EventVisibility.PUBLIC))

    def test_old_event_without_a_file_also_needs_approval(self):
        starts = timezone.now() + timedelta(days=10)
        event = Event.objects.create(name="Sự kiện cũ", location="A", capacity=10, starts_at=starts,
                                     register_deadline=starts - timedelta(days=1), created_by=self.head)
        TicketType.objects.create(event=event, name="Vé", price=0, quota=5)
        with self.assertRaisesMessage(EventError, "Hãy gửi Ban Chủ nhiệm duyệt"):
            change_event_status(self.head, event, EventStatus.OPEN)
        self.client.force_login(self.head)
        self.client.post(reverse("events:submit", args=[event.pk]))
        self.assertEqual(ClubEventProfile.objects.get(event=event).approval_status, ClubEventApprovalStatus.SUBMITTED)
        with self.assertRaisesMessage(EventError, "Ban Chủ nhiệm cần duyệt"):
            change_event_status(self.chair, event, EventStatus.OPEN)

    def test_an_approver_opens_their_own_event_directly(self):
        self.create(self.event_vice)
        event = Event.objects.get()
        self.assertFalse(ClubEventProfile.objects.exists())
        TicketType.objects.create(event=event, name="Vé", price=0, quota=5)
        self.assertEqual(change_event_status(self.event_vice, event, EventStatus.OPEN).status, EventStatus.OPEN)

    def test_head_of_two_departments_chooses_the_lead(self):
        appoint_officer(self.chair, self.head, self.pos[PositionCode.DEPT_HEAD], department=self.specialty)
        self.create(self.head, lead_department=self.specialty.pk)
        self.assertEqual(Event.objects.get().club_profile.lead_department, self.specialty)

    def test_unapproved_plan_is_hidden_from_other_departments(self):
        other = self.user("v8_other")
        approve_club_member(self.chair, other, [self.specialty])
        self.create(self.head)
        url = reverse("operations:event_detail", args=[ClubEventProfile.objects.get().pk])
        for user, status in ((other, 404), (self.head, 200), (self.chair, 200)):
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, status, user.username)
