"""V8 - Quyền theo từng sự kiện và điều kiện chuyển trạng thái."""
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, Role, User
from organizing.models import Task

from .access import can_do
from .models import Event, EventDuty, EventStaff, EventStatus, TicketType
from .services import EventError, advance_event_statuses, change_event_status

DAY = timezone.timedelta(days=1)


class ScopeBase(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.lead = User.objects.create_user("lead", password="x", role=Role.LEAD)
        self.member = User.objects.create_user("member", password="x", role=Role.MEMBER)
        self.event, self.other = self.make("A"), self.make("B")

    def make(self, name, start=5, **kw):
        kw.setdefault("status", EventStatus.OPEN)
        starts = self.now + start * DAY
        return Event.objects.create(name=name, location="A", capacity=10, starts_at=starts,
                                    register_deadline=kw.pop("deadline", starts - DAY), **kw)


class EventDutyTests(ScopeBase):
    MANAGER_PAGES = ("events:update", "events:staff", "events:tt_create", "organizing:board",
                     "organizing:budget", "organizing:report", "registrations:participants",
                     "feedback:list")

    def status(self, name, event):
        return self.client.get(reverse(name, args=[event.pk])).status_code

    def test_manager_duty_opens_only_that_event(self):
        EventStaff.objects.create(event=self.event, user=self.member, duty=EventDuty.MANAGER)
        self.client.force_login(self.member)
        for name in self.MANAGER_PAGES:
            with self.subTest(name):
                self.assertEqual((self.status(name, self.event), self.status(name, self.other)),
                                 (200, 403))
        self.assertTrue(can_do(self.member, self.event, EventDuty.CHECKIN))

    def test_checkin_duty_is_not_management(self):
        EventStaff.objects.create(event=self.event, user=self.member, duty=EventDuty.CHECKIN)
        self.client.force_login(self.member)
        self.assertEqual(self.status("registrations:checkin", self.event), 200)
        self.assertEqual(self.status("registrations:checkin", self.other), 403)
        self.assertEqual(self.status("events:update", self.event), 403)

    def test_department_head_manages_own_events_only(self):
        from organization.models import PositionCode
        from organization.services import appoint_officer, bootstrap_organization_catalog
        catalog = bootstrap_organization_catalog()
        admin = User.objects.create_user("root", password="x", role=Role.ADMIN)
        appoint_officer(admin, self.member, catalog["positions"][PositionCode.DEPT_HEAD],
                        department=catalog["departments"]["TECHNICAL"])
        head = User.objects.get(pk=self.member.pk)
        own = self.make("Của tôi", created_by=head)
        task = Task.objects.create(title="Việc B", event=self.other)
        self.assertTrue(head.is_lead)
        self.assertFalse(head.is_club_executive)
        self.client.force_login(head)
        self.assertEqual(self.status("organizing:budget", own), 200)
        self.assertEqual(self.status("organizing:budget", self.other), 403)
        self.client.post(reverse("organizing:delete", args=[task.pk]))
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())
        rows = self.client.get(reverse("events:dashboard")).context["rows"]
        self.assertEqual([r["event"].pk for r in rows], [own.pk])

    def test_assign_and_revoke(self):
        self.client.force_login(self.lead)
        url = reverse("events:staff", args=[self.event.pk])
        self.client.post(url, {"user": self.member.pk, "duty": EventDuty.CHECKIN})
        row = EventStaff.objects.get()
        self.assertEqual(row.assigned_by, self.lead)
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(reverse("events:staff_remove", args=[row.pk])).status_code, 403)
        self.client.force_login(self.lead)
        self.client.post(reverse("events:staff_remove", args=[row.pk]))
        self.assertFalse(can_do(self.member, self.event, EventDuty.CHECKIN))
        self.assertEqual(AuditLog.objects.filter(
            action__in=["Phân công sự kiện", "Thu hồi phân công sự kiện"]).count(), 2)

    def test_locked_or_left_member_loses_duty(self):
        EventStaff.objects.create(event=self.event, user=self.member, duty=EventDuty.MANAGER)
        self.member.is_locked = True
        self.member.save()
        self.assertFalse(can_do(self.member, self.event, EventDuty.MANAGER))


class StatusRuleTests(ScopeBase):
    def test_open_needs_tickets_and_future_deadline(self):
        draft = self.make("Nháp", status=EventStatus.DRAFT)
        with self.assertRaisesMessage(EventError, "loại vé"):
            change_event_status(self.lead, draft, EventStatus.OPEN)
        TicketType.objects.create(event=draft, name="T", price=0, quota=5)
        change_event_status(self.lead, draft, EventStatus.OPEN)
        late = self.make("Trễ", status=EventStatus.DRAFT, deadline=self.now - DAY)
        TicketType.objects.create(event=late, name="T", price=0, quota=5)
        with self.assertRaisesMessage(EventError, "Hạn đăng ký"):
            change_event_status(self.lead, late, EventStatus.OPEN)

    def test_future_event_cannot_be_done(self):
        with self.assertRaisesMessage(EventError, "chưa diễn ra"):
            change_event_status(self.lead, self.event, EventStatus.DONE)
        self.assertNotIn(EventStatus.DONE, [s for s, _ in self.event.next_statuses()])
        self.client.force_login(self.lead)
        self.client.post(reverse("events:set_status", args=[self.event.pk]), {"status": "DONE"})
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, EventStatus.OPEN)

    def test_periodic_job_follows_the_clock(self):
        past = self.make("Đã qua", start=-2)
        closed = self.make("Hết hạn", deadline=self.now - DAY)
        self.assertEqual(advance_event_statuses(), 2)
        for event, expected in ((past, EventStatus.DONE), (closed, EventStatus.CLOSED),
                                (self.event, EventStatus.OPEN)):
            event.refresh_from_db()
            self.assertEqual(event.status, expected)
