"""V8 - Giữ chỗ, báo chuyển khoản, đối soát, hoàn tiền và chuyển vé có đồng ý."""
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from events.models import Event, EventDuty, EventStaff, EventStatus, TicketType
from events.services import EventError, cancel_event, save_ticket_type
from organization.models import GrantBundleCode, PositionCode
from organization.services import (appoint_officer, bootstrap_organization_catalog,
                                   grant_delegated_permissions)

from .models import (PaymentRecord, PaymentState, RefundRequest, RefundStatus, Ticket,
                     TicketStatus, TransferStatus, WaitlistStatus)
from .payments import PaymentError, advance_refund, refund_payment, reissue_late_payment
from .services import (BookingError, accept_transfer, auto_confirm_transfer, book_tickets,
                       cancel_ticket, claim_payment, confirm_booking, confirm_payment,
                       decline_transfer, expire_transfer_offers, join_waitlist,
                       release_expired_tickets, transfer_ticket)

MINUTE = timezone.timedelta(minutes=1)


class MoneyBase(TestCase):
    def setUp(self):
        now = self.now = timezone.now()

        def mk(name, role=Role.GUEST):
            return User.objects.create_user(username=name, password="x", role=role,
                                            email=f"{name}@x.vn", email_verified_at=now)

        self.buyer, self.other = mk("buyer"), mk("other")
        self.staff = mk("btc", Role.STAFF)
        self.event = Event.objects.create(
            name="KMG Acoustic", location="A", capacity=20, status=EventStatus.OPEN,
            starts_at=now + timezone.timedelta(days=5),
            register_deadline=now + timezone.timedelta(days=4))
        self.vip = TicketType.objects.create(event=self.event, name="VIP", price=100000, quota=4)
        self.mk = mk

    def book(self, user=None, n=1):
        return book_tickets(user or self.buyer, self.vip.pk, n)

    def expire(self, tickets):
        Ticket.objects.filter(pk__in=[t.pk for t in tickets]).update(
            hold_until=timezone.now() - MINUTE)

    def pay(self, ref, amount, ext, **kw):
        return auto_confirm_transfer(f"CK KMG {ref}", amount, settings.BANK_ACCOUNT, ext, **kw)

    def state(self, ext):
        return PaymentRecord.objects.get(external_id=ext).state


class HoldTests(MoneyBase):
    def test_hold_uses_event_setting_then_club_default(self):
        hold = self.book()[0].hold_until - timezone.now()
        self.assertAlmostEqual(hold.total_seconds() / 60, settings.PAYMENT_HOLD_MINUTES, delta=1)
        self.event.payment_hold_minutes = 45
        self.event.save()
        hold = self.book(self.other)[0].hold_until - timezone.now()
        self.assertAlmostEqual(hold.total_seconds() / 60, 45, delta=1)

    def test_expired_hold_is_refused_even_before_cleanup_runs(self):
        tickets = self.book()
        self.expire(tickets)
        with self.assertRaisesMessage(BookingError, "quá hạn giữ chỗ"):
            confirm_booking(self.staff, tickets[0].booking_ref)
        with self.assertRaisesMessage(BookingError, "quá hạn giữ chỗ"):
            confirm_payment(self.staff, tickets[0].pk)
        confirm_booking(self.staff, tickets[0].booking_ref, accept_late=True)
        self.assertEqual(Ticket.objects.get().status, TicketStatus.CONFIRMED)

    def test_claim_extends_once_and_blocks_release(self):
        ref = self.book()[0].booking_ref
        claim_payment(self.buyer, ref)
        self.assertGreater(Ticket.objects.get().hold_until, timezone.now() + timezone.timedelta(hours=20))
        with self.assertRaises(BookingError):
            claim_payment(self.buyer, ref)
        with self.assertRaises(BookingError):
            claim_payment(self.other, ref)
        self.assertEqual(release_expired_tickets(), 0)

    def test_claim_after_expiry_is_refused(self):
        tickets = self.book()
        self.expire(tickets)
        with self.assertRaises(BookingError):
            claim_payment(self.buyer, tickets[0].booking_ref)

    def test_event_ticket_limit_overrides_default(self):
        self.event.max_tickets_per_user = 1
        self.event.save()
        with self.assertRaisesMessage(BookingError, "tối đa 1 vé"):
            self.book(n=2)
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("events:detail", args=[self.event.pk]))
        self.assertEqual(response.context["max_tickets"], 1)

    def test_quota_increase_serves_waitlist(self):
        self.book(n=4)
        entry = join_waitlist(self.other, self.vip.pk)
        with self.assertRaises(EventError):
            save_ticket_type(self.staff, self.vip.pk, name="VIP", price=100000, quota=3)
        self.assertEqual(save_ticket_type(self.staff, self.vip.pk, name="VIP", price=100000, quota=5), 1)
        entry.refresh_from_db()
        self.assertEqual(entry.status, WaitlistStatus.PROMOTED)


class ReconcileTests(MoneyBase):
    def test_underpaid_then_topped_up(self):
        ref = self.book()[0].booking_ref
        self.assertFalse(self.pay(ref, 60000, "t1")[0])
        self.assertEqual(self.state("t1"), PaymentState.UNDERPAID)
        self.assertEqual(Ticket.objects.get().status, TicketStatus.PENDING)
        self.assertTrue(self.pay(ref, 40000, "t2")[0])
        self.assertEqual((self.state("t1"), self.state("t2")),
                         (PaymentState.RESOLVED, PaymentState.MATCHED))

    def test_overpaid_duplicate_unmatched_and_replay(self):
        ref = self.book()[0].booking_ref
        self.assertTrue(self.pay(ref, 150000, "a")[0])
        self.assertFalse(self.pay(ref, 150000, "a")[0])  # ngân hàng gửi lại cùng giao dịch
        self.assertFalse(self.pay(ref, 100000, "b")[0])
        self.assertFalse(auto_confirm_transfer("tien ve", 100000, settings.BANK_ACCOUNT, "c")[0])
        self.assertEqual([self.state(x) for x in "abc"],
                         [PaymentState.OVERPAID, PaymentState.DUPLICATE, PaymentState.UNMATCHED])
        self.assertEqual(PaymentRecord.objects.count(), 3)
        refund = refund_payment(self.staff, PaymentRecord.objects.get(external_id="a").pk)
        self.assertEqual((refund.amount, refund.user), (50000, self.buyer))

    def test_bank_time_decides_lateness(self):
        on_time = self.book()
        late = self.book(self.other)
        self.expire(on_time + late)
        before = timezone.now() - 10 * MINUTE
        self.assertTrue(self.pay(on_time[0].booking_ref, 100000, "ok", paid_at=before)[0])
        self.assertFalse(self.pay(late[0].booking_ref, 100000, "late", paid_at=timezone.now())[0])
        self.assertEqual(self.state("late"), PaymentState.LATE)

    def test_late_money_can_reissue_only_when_seats_remain(self):
        tickets = self.book()
        self.expire(tickets)
        release_expired_tickets()
        self.pay(tickets[0].booking_ref, 100000, "late")
        record = PaymentRecord.objects.get(external_id="late")
        self.book(self.other, 4)
        with self.assertRaisesMessage(PaymentError, "không còn đủ chỗ"):
            reissue_late_payment(self.staff, record.pk)
        save_ticket_type(self.staff, self.vip.pk, name="VIP", price=100000, quota=5)
        reissue_late_payment(self.staff, record.pk)
        tickets[0].refresh_from_db()
        self.vip.refresh_from_db()
        self.assertEqual((tickets[0].status, self.vip.sold), (TicketStatus.CONFIRMED, 5))

    @override_settings(BANK_ACCOUNT="0001")
    def test_statement_entry_uses_the_same_rules(self):
        ref = self.book()[0].booking_ref
        url = reverse("registrations:payment_record")
        data = {"content": f"KMG {ref}", "amount": "100000", "external_id": "FT1",
                "paid_at": timezone.localtime().strftime("%Y-%m-%dT%H:%M")}
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.post(url, data).status_code, 403)
        self.client.force_login(self.staff)
        self.client.post(url, {**data, "external_id": ""})
        self.assertEqual(PaymentRecord.objects.count(), 0)
        self.client.post(url, data)
        record = PaymentRecord.objects.get()
        self.assertEqual((record.state, record.recorded_by), (PaymentState.MATCHED, self.staff))


class RefundTests(MoneyBase):
    def setUp(self):
        super().setUp()
        positions = bootstrap_organization_catalog()["positions"]
        admin = self.mk("root", Role.ADMIN)
        chair, treasurer = self.mk("chair"), self.mk("treasurer")
        appoint_officer(admin, chair, positions[PositionCode.CHAIRMAN])
        self.chair = User.objects.get(pk=chair.pk)
        term = appoint_officer(self.chair, treasurer, positions[PositionCode.VICE_CHAIRMAN])
        grant_delegated_permissions(self.chair, term, GrantBundleCode.FINANCE_RECONCILE, "Thủ quỹ")
        self.treasurer = User.objects.get(pk=treasurer.pk)

    def paid_ticket(self):
        ticket = self.book()[0]
        confirm_booking(self.staff, ticket.booking_ref)
        return ticket

    def test_cancelling_a_paid_ticket_opens_one_refund(self):
        ticket = self.paid_ticket()
        cancel_ticket(self.buyer, ticket.pk)
        self.assertEqual(RefundRequest.objects.get().status, RefundStatus.REQUESTED)
        free = TicketType.objects.create(event=self.event, name="Free", price=0, quota=5)
        cancel_ticket(self.buyer, book_tickets(self.buyer, free.pk, 1)[0].pk)
        cancel_ticket(self.other, self.book(self.other)[0].pk)  # chưa trả tiền
        self.assertEqual(RefundRequest.objects.count(), 1)

    def test_event_cancel_opens_refund_for_paid_tickets_only(self):
        self.paid_ticket()
        self.book(self.other)
        cancel_event(self.staff, self.event)
        self.assertEqual(RefundRequest.objects.get().user, self.buyer)

    def test_each_step_needs_a_different_person(self):
        cancel_ticket(self.buyer, self.paid_ticket().pk)
        refund = RefundRequest.objects.get()
        chair = self.chair
        for actor, action in ((self.buyer, "check"), (self.staff, "approve"), (chair, "execute")):
            with self.assertRaises(PaymentError):
                advance_refund(actor, refund.pk, action, reference="X")
        advance_refund(chair, refund.pk, "check")
        with self.assertRaises(PaymentError):
            advance_refund(chair, refund.pk, "approve")
        refund.refresh_from_db()
        self.assertEqual((refund.status, refund.checked_by), (RefundStatus.CHECKED, chair))

    def test_execution_needs_bank_reference_and_other_person(self):
        cancel_ticket(self.buyer, self.paid_ticket().pk)
        refund = RefundRequest.objects.get()
        chair, treasurer = self.chair, self.treasurer
        advance_refund(self.staff, refund.pk, "check")
        advance_refund(chair, refund.pk, "approve")
        with self.assertRaises(PaymentError):
            advance_refund(chair, refund.pk, "execute", reference="FT9")
        with self.assertRaisesMessage(PaymentError, "mã giao dịch"):
            advance_refund(treasurer, refund.pk, "execute")
        done = advance_refund(treasurer, refund.pk, "execute", reference="FT9")
        self.assertEqual((done.status, done.transfer_reference), (RefundStatus.DONE, "FT9"))

    def test_rejection_needs_a_reason_and_buyer_sees_it(self):
        cancel_ticket(self.buyer, self.paid_ticket().pk)
        refund = RefundRequest.objects.get()
        with self.assertRaises(PaymentError):
            advance_refund(self.staff, refund.pk, "reject")
        advance_refund(self.staff, refund.pk, "reject", note="Đã đối chiếu, vé tặng")
        self.client.force_login(self.buyer)
        self.assertContains(self.client.get(reverse("registrations:my_tickets")), "vé tặng")

    def test_pages_are_closed_to_buyers(self):
        self.client.force_login(self.buyer)
        for name in ("refund_list", "payment_list"):
            self.assertEqual(self.client.get(reverse(f"registrations:{name}")).status_code, 403)
        cancel_ticket(self.buyer, self.paid_ticket().pk)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse("registrations:refund_list")), "Đã kiểm tra")


class OfferTests(MoneyBase):
    def setUp(self):
        super().setUp()
        self.ticket = self.book()[0]
        confirm_booking(self.staff, self.ticket.booking_ref)

    def test_offer_keeps_owner_until_accepted(self):
        offer = transfer_ticket(self.buyer, self.ticket.pk, "other")
        code = self.ticket.code
        self.ticket.refresh_from_db()
        self.assertEqual((self.ticket.user, self.ticket.code), (self.buyer, code))
        with self.assertRaises(BookingError):
            accept_transfer(self.staff, offer.pk)
        with self.assertRaisesMessage(BookingError, "đang chờ"):
            transfer_ticket(self.buyer, self.ticket.pk, "btc")
        ticket = accept_transfer(self.other, offer.pk)
        self.assertEqual(ticket.user, self.other)
        self.assertNotEqual(ticket.code, code)
        with self.assertRaises(BookingError):
            accept_transfer(self.other, offer.pk)

    def test_decline_and_withdraw_do_not_use_up_the_transfer(self):
        first = transfer_ticket(self.buyer, self.ticket.pk, "other")
        decline_transfer(self.other, first.pk)
        second = transfer_ticket(self.buyer, self.ticket.pk, "other")
        decline_transfer(self.buyer, second.pk)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual((first.status, second.status),
                         (TransferStatus.DECLINED, TransferStatus.CANCELLED))
        third = transfer_ticket(self.buyer, self.ticket.pk, "other")
        self.assertEqual(accept_transfer(self.other, third.pk).user, self.other)

    def test_expired_offer_and_cancelled_ticket(self):
        offer = transfer_ticket(self.buyer, self.ticket.pk, "other")
        type(offer).objects.filter(pk=offer.pk).update(expires_at=timezone.now() - MINUTE)
        with self.assertRaises(BookingError):
            accept_transfer(self.other, offer.pk)
        self.assertEqual(expire_transfer_offers(), 1)
        offer = transfer_ticket(self.buyer, self.ticket.pk, "other")
        cancel_ticket(self.buyer, self.ticket.pk)
        with self.assertRaises(BookingError):
            accept_transfer(self.other, offer.pk)


class PaymentScopeTests(MoneyBase):
    def test_event_reconciler_sees_only_assigned_event(self):
        far = Event.objects.create(
            name="Sự kiện khác", location="B", capacity=5, status=EventStatus.OPEN,
            starts_at=self.event.starts_at, register_deadline=self.event.register_deadline)
        tier = TicketType.objects.create(event=far, name="T", price=5000, quota=5)
        mine = self.book()[0]
        foreign = book_tickets(self.other, tier.pk, 1)[0]
        helper = self.mk("helper", Role.MEMBER)
        EventStaff.objects.create(event=self.event, user=helper, duty=EventDuty.PAYMENT)
        self.client.force_login(helper)
        page = self.client.get(reverse("registrations:payment_list"))
        self.assertEqual([g["ref"] for g in page.context["groups"]], [mine.booking_ref])
        url = "registrations:payment_confirm_booking"
        self.assertEqual(self.client.post(reverse(url, args=[foreign.booking_ref])).status_code, 403)
        self.assertEqual(
            self.client.post(reverse("registrations:payment_confirm", args=[foreign.pk])).status_code, 403)
        self.client.post(reverse(url, args=[mine.booking_ref]))
        mine.refresh_from_db()
        foreign.refresh_from_db()
        self.assertEqual((mine.status, foreign.status), (TicketStatus.CONFIRMED, TicketStatus.PENDING))
        checkin = reverse("registrations:checkin", args=[self.event.pk])
        self.assertEqual(self.client.get(checkin).status_code, 403)
