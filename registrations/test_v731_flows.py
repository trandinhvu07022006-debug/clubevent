"""Confirm the database effect of ticket redirects in the isolated test suite."""
from django.urls import reverse

from .models import Ticket, TicketStatus, WaitlistEntry, WaitlistStatus
from .services import CHECKIN_OK, CHECKIN_USED
from .tests import BookingTestBase


class TicketFlowTests(BookingTestBase):
    def book_one(self, tier):
        self.client.force_login(self.member)
        response = self.client.post(
            reverse("registrations:book", args=[self.event.pk]),
            {"ticket_type": tier.pk, "quantity": 1},
        )
        self.assertEqual(response.status_code, 302)
        tier.refresh_from_db()
        self.assertEqual(tier.sold, 1)
        return Ticket.objects.get(user=self.member, ticket_type=tier)

    def test_payment_then_two_scans(self):
        ticket = self.book_one(self.paid)
        self.assertEqual(ticket.status, TicketStatus.PENDING)
        self.client.force_login(self.staff)
        confirm = reverse("registrations:payment_confirm", args=[ticket.pk])
        self.assertEqual(self.client.post(confirm).status_code, 302)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.CONFIRMED)
        scan = reverse("registrations:checkin", args=[self.event.pk])
        for expected in (CHECKIN_OK, CHECKIN_USED):
            response = self.client.post(scan, {"code": ticket.code})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["result"], expected)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.CHECKED_IN)
        self.assertEqual(ticket.checked_in_by_id, self.staff.pk)
        self.paid.refresh_from_db()
        self.assertEqual(self.paid.sold, 1)

    def test_waitlist_leave_before_owner_cancels(self):
        self.free.quota = 1
        self.free.save(update_fields=["quota"])
        ticket = self.book_one(self.free)
        self.assertEqual(ticket.status, TicketStatus.CONFIRMED)
        self.client.force_login(self.staff)
        join = reverse("registrations:waitlist_join", args=[self.free.pk])
        self.assertEqual(self.client.post(join).status_code, 302)
        entry = WaitlistEntry.objects.get(user=self.staff, ticket_type=self.free)
        self.assertEqual(entry.status, WaitlistStatus.WAITING)
        leave = reverse("registrations:waitlist_leave", args=[entry.pk])
        self.assertEqual(self.client.post(leave).status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, WaitlistStatus.CANCELLED)
        self.client.force_login(self.member)
        cancel = reverse("registrations:cancel", args=[ticket.pk])
        self.assertEqual(self.client.post(cancel).status_code, 302)
        ticket.refresh_from_db()
        self.free.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.CANCELLED)
        self.assertEqual(self.free.sold, 0)
        self.assertFalse(Ticket.objects.filter(user=self.staff, ticket_type=self.free).exists())


    def test_operator_payment_csv_and_scan_progress(self):
        import csv
        from accounts.models import Role

        ticket = self.book_one(self.paid)
        self.staff.role = Role.LEAD
        self.staff.save(update_fields=["role"])
        payment = reverse("registrations:payment_list")
        progress = reverse("registrations:checkin_progress", args=[self.event.pk])
        export = reverse("registrations:participants_csv", args=[self.event.pk])
        for url in (payment, progress, export):
            self.assertIn(self.client.get(url).status_code, (302, 403))
        self.client.force_login(self.staff)
        page = self.client.get(payment, {"q": ticket.booking_ref})
        self.assertEqual(page.context["ticket_count"], 1)
        self.assertEqual(page.context["total_amount"], ticket.price)
        counts = self.client.get(progress).json()
        self.assertEqual((counts["total"], counts["done"]), (1, 0))
        result = self.client.get(export)
        rows = list(csv.reader(result.content.decode("utf-8-sig").splitlines()))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][:2], [ticket.code, ticket.booking_ref])
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.PENDING)

    def test_print_and_transfer_change_ownership(self):
        ticket = self.book_one(self.free)
        original = ticket.code
        page = reverse("registrations:print", args=[ticket.pk])
        transfer = reverse("registrations:transfer", args=[ticket.pk])
        self.assertContains(self.client.get(page), original)
        self.assertTrue(self.client.get(page).context["qr"])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(page).status_code, 404)
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(transfer, {"recipient": self.staff.username}).status_code, 302)
        ticket.refresh_from_db()
        self.assertEqual(ticket.user_id, self.member.pk)  # V8: chờ người nhận đồng ý
        self.client.force_login(self.staff)
        self.client.post(reverse("registrations:transfer_answer", args=[ticket.transfers.get().pk]),
                         {"answer": "accept"})
        self.client.force_login(self.member)
        ticket.refresh_from_db()
        self.assertEqual(ticket.user_id, self.staff.pk)
        self.assertNotEqual(ticket.code, original)
        self.assertEqual(self.client.get(page).status_code, 404)
        self.free.refresh_from_db()
        self.assertEqual(self.free.sold, 1)

    def test_event_time_filters_and_attended_owner(self):
        from django.utils import timezone
        from events.models import EventVisibility

        ticket = self.book_one(self.free)
        now = timezone.now()
        self.event.starts_at = now - timezone.timedelta(minutes=15)
        self.event.save(update_fields=["starts_at"])
        listing = reverse("events:list")
        def included(period):
            return self.event in list(self.client.get(listing, {"when": period}).context["events"])
        self.assertTrue(included("ongoing"))
        self.assertFalse(included("past"))
        self.assertFalse(included("attended"))
        ticket.status = TicketStatus.CHECKED_IN
        ticket.save(update_fields=["status"])
        self.assertTrue(included("attended"))
        self.client.force_login(self.staff)
        self.assertFalse(included("attended"))
        self.event.ends_at = now - timezone.timedelta(minutes=1)
        self.event.save(update_fields=["ends_at"])
        self.assertTrue(included("past"))
        self.event.visibility = EventVisibility.INTERNAL
        self.event.save(update_fields=["visibility"])
        self.client.logout()
        self.assertFalse(included("past"))

    def test_period_boundaries_and_cancelled_booking(self):
        from unittest.mock import patch
        from django.utils import timezone
        from events.models import DEFAULT_EVENT_HOURS, Event

        now = timezone.now()
        hour = timezone.timedelta(hours=1)
        self.client.force_login(self.member)
        with patch("django.utils.timezone.now", return_value=now):
            for status, delta, end, expected in (
                ("OPEN", 1, None, "upcoming"), ("CLOSED", 0, None, "ongoing"),
                ("OPEN", -1, 0, "past"), ("OPEN", -1, 1, "ongoing"),
                ("OPEN", -DEFAULT_EVENT_HOURS, None, "past"),
                ("CANCELLED", 1, None, None), ("CANCELLED", -3, None, None),
                ("DRAFT", 2, None, None), ("DONE", -1, None, "past"),
            ):
                with self.subTest(status=status, delta=delta, end=end):
                    Event.objects.filter(pk=self.event.pk).update(
                        status=status, starts_at=now + delta * hour,
                        ends_at=None if end is None else now + end * hour)
                    self.event.refresh_from_db()
                    qs = Event.objects.filter(pk=self.event.pk)
                    self.assertEqual([period for period in ("upcoming", "ongoing", "past")
                                      if Event.in_period(qs, period, now).exists()],
                                     [expected] if expected else [])
                    self.assertEqual(self.event.is_past, expected == "past")
                    self.assertEqual(self.event.is_happening, expected == "ongoing")
                    if not expected or expected == "past":
                        self.assertFalse(self.event.is_registerable)
                        self.client.post(reverse("registrations:book", args=[self.event.pk]),
                                         {"ticket_type": self.free.pk, "quantity": 1})
                        self.assertFalse(Ticket.objects.filter(event=self.event).exists())
                    if status == "CANCELLED":
                        page = self.client.get(reverse("events:list"), {"when": "upcoming"})
                        self.assertNotIn(self.event, page.context["events"])
                    if status == "DRAFT":
                        self.assertEqual(self.client.get(self.event.get_absolute_url()).status_code, 404)

    def test_cancelled_ticket_is_not_attendance(self):
        ticket = self.book_one(self.free)
        ticket.status = TicketStatus.CANCELLED
        ticket.save(update_fields=["status"])
        page = self.client.get(reverse("events:list"), {"when": "attended"})
        self.assertNotIn(self.event, page.context["events"])
