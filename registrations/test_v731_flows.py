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
