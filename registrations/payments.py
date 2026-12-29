"""Đối soát tiền vé và quy trình hoàn tiền. Hệ thống không tự chuyển tiền."""
from __future__ import annotations

from django.db import transaction
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog
from events.access import can_do, events_for_duty, has_club_wide_duty
from events.models import EventDuty, EventStatus
from notifications.models import NotificationKind
from notifications.services import notify_on_commit

from .models import (
    PaymentRecord,
    PaymentState,
    RefundReason,
    RefundRequest,
    RefundStatus,
    Ticket,
    TicketStatus,
)


class PaymentError(Exception):
    """Lỗi nghiệp vụ khi đối soát hoặc hoàn tiền."""


def _money(value) -> str:
    return f"{int(value):,}".replace(",", ".") + "đ"


def _tell(user, title, message):
    if user is not None:
        notify_on_commit(user, NotificationKind.FINANCE_TX, title, message,
                         url=reverse("registrations:my_tickets"))


# --- Ghi nhận tiền vào ------------------------------------------------------
def record_payment(*, tickets, amount, expected, state, ref="", content="",
                   external_id=None, staff=None, received_at=None, note="") -> PaymentRecord:
    first = tickets[0] if tickets else None
    return PaymentRecord.objects.create(
        booking_ref=ref[:8],
        event=first.event if first else None,
        user=first.user if first else None,
        external_id=external_id or None,
        amount=amount,
        expected=expected,
        content=content[:160],
        state=state,
        recorded_by=staff,
        received_at=received_at or timezone.now(),
        note=note[:255],
    )


def open_partial_total(ref: str) -> int:
    """Tổng các khoản chuyển thiếu trước đó của cùng mã, để người mua chuyển bù."""
    return PaymentRecord.objects.filter(
        booking_ref=ref, state=PaymentState.UNDERPAID
    ).aggregate(s=Sum("amount"))["s"] or 0


def payments_for(user):
    qs = PaymentRecord.objects.select_related("event", "user", "refund", "recorded_by")
    if has_club_wide_duty(user, EventDuty.PAYMENT):
        return qs
    return qs.filter(event__in=events_for_duty(user, EventDuty.PAYMENT))


def _payment_for_update(staff, payment_id) -> PaymentRecord:
    record = (PaymentRecord.objects.select_for_update().select_related("event", "user")
              .filter(pk=payment_id).first())
    allowed = record is not None and (
        can_do(staff, record.event, EventDuty.PAYMENT) if record.event_id
        else has_club_wide_duty(staff, EventDuty.PAYMENT)
    )
    if not allowed:
        raise PaymentError("Bạn không được phân công đối soát khoản tiền này.")
    return record


def resolve_payment(staff, payment_id: int, note: str) -> PaymentRecord:
    """Đóng một khoản đã xử lý ngoài hệ thống; bắt buộc ghi cách xử lý."""
    if not (note or "").strip():
        raise PaymentError("Hãy ghi cách đã xử lý khoản tiền này.")
    with transaction.atomic():
        record = _payment_for_update(staff, payment_id)
        if not record.needs_action:
            raise PaymentError("Khoản tiền này không cần xử lý.")
        _close(record, staff, note.strip())
    return record


def _close(record, staff, note):
    old = record.get_state_display()
    record.state = PaymentState.RESOLVED
    record.resolved_by = staff
    record.resolved_at = timezone.now()
    record.note = note[:255]
    record.save(update_fields=["state", "resolved_by", "resolved_at", "note"])
    AuditLog.write(staff, "Xử lý khoản tiền vé", record.booking_ref or f"#{record.pk}",
                   f"{old}: {note}")


def refund_payment(staff, payment_id: int) -> RefundRequest:
    """Tạo yêu cầu hoàn phần tiền thừa, trùng, muộn hoặc không rõ nội dung."""
    with transaction.atomic():
        record = _payment_for_update(staff, payment_id)
        if not record.needs_action or RefundRequest.objects.filter(payment=record).exists():
            raise PaymentError("Khoản tiền này không cần hoàn hoặc đã có yêu cầu hoàn.")
        amount = record.amount
        if record.state == PaymentState.OVERPAID:
            amount = record.amount - record.expected
        refund = RefundRequest.objects.create(
            payment=record, event=record.event, user=record.user,
            amount=amount, reason=RefundReason.EXCESS,
        )
        _close(record, staff, f"Tạo yêu cầu hoàn {_money(amount)}")
        _tell(record.user, "Đã tạo yêu cầu hoàn tiền",
              f"Khoản {_money(amount)} đang chờ kiểm tra và duyệt.")
    return refund


def reissue_late_payment(staff, payment_id: int) -> list[Ticket]:
    """Tiền tới sau khi vé đã nhả: cấp lại đúng số vé nếu còn chỗ."""
    from .services import _lock_ticket_types, _lock_users, _notify_confirmed, _run_atomic_with_retry

    def _op():
        record = PaymentRecord.objects.filter(pk=payment_id).first()
        rows = list(Ticket.objects.filter(
            booking_ref=record.booking_ref if record else "", status=TicketStatus.CANCELLED,
            refund__isnull=True,  # vé đã từng thu tiền rồi huỷ thì đi đường hoàn tiền
        ).values("pk", "user_id", "ticket_type_id"))
        _lock_users(*(r["user_id"] for r in rows))
        types = _lock_ticket_types(*(r["ticket_type_id"] for r in rows))
        record = _payment_for_update(staff, payment_id)
        if record.state != PaymentState.LATE or not rows:
            raise PaymentError("Chỉ cấp lại vé cho khoản tiền tới muộn.")
        tickets = list(Ticket.objects.select_for_update().select_related("event", "user")
                       .filter(pk__in=[r["pk"] for r in rows], status=TicketStatus.CANCELLED))
        event = tickets[0].event
        if event.status == EventStatus.CANCELLED or event.is_past:
            raise PaymentError("Sự kiện đã huỷ hoặc đã diễn ra. Hãy tạo yêu cầu hoàn tiền.")
        if record.amount < sum(t.price for t in tickets):
            raise PaymentError("Số tiền nhận chưa đủ cho các vé này.")
        for type_id, tt in types.items():
            need = sum(1 for t in tickets if t.ticket_type_id == type_id)
            if tt.remaining < need:
                raise PaymentError(f"Loại vé '{tt.name}' không còn đủ chỗ. Hãy tạo yêu cầu hoàn tiền.")
            tt.sold += need
            tt.save(update_fields=["sold"])
        now = timezone.now()
        for ticket in tickets:
            ticket.status, ticket.confirmed_at = TicketStatus.CONFIRMED, now
            ticket.save(update_fields=["status", "confirmed_at"])
        _close(record, staff, f"Cấp lại {len(tickets)} vé")
        _notify_confirmed(tickets[0].user, event, tickets)
        return tickets

    return _run_atomic_with_retry(_op)


# --- Hoàn tiền --------------------------------------------------------------
def open_ticket_refund(ticket: Ticket, reason: str) -> RefundRequest | None:
    """Vé có phí đã thu tiền bị huỷ thì luôn để lại một yêu cầu hoàn để theo dõi."""
    if ticket.price <= 0:
        return None
    refund, _ = RefundRequest.objects.get_or_create(
        ticket=ticket,
        defaults={"event": ticket.event, "user": ticket.user, "amount": ticket.price,
                  "reason": reason},
    )
    return refund


def can_approve_refunds(user) -> bool:
    from organization.permissions import PermissionEngine

    return PermissionEngine.authorize(user, "club.finance.approve_transaction")


def can_execute_refunds(user) -> bool:
    from organization.permissions import PermissionEngine

    return any(PermissionEngine.authorize(user, code)
               for code in ("club.finance.reconcile", "club.finance.create_transaction"))


def refunds_for(user):
    qs = RefundRequest.objects.select_related(
        "event", "user", "ticket", "payment", "checked_by", "approved_by", "executed_by")
    if (has_club_wide_duty(user, EventDuty.PAYMENT) or can_approve_refunds(user)
            or can_execute_refunds(user)):
        return qs
    return qs.filter(event__in=events_for_duty(user, EventDuty.PAYMENT))


def refund_actions(user, refund: RefundRequest) -> set[str]:
    """Bước mà người này được làm. Mỗi bước một người khác nhau, không ai xử lý tiền của mình."""
    if refund.user_id == user.pk:
        return set()
    if refund.status == RefundStatus.REQUESTED:
        allowed = (can_do(user, refund.event, EventDuty.PAYMENT) if refund.event_id
                   else has_club_wide_duty(user, EventDuty.PAYMENT))
        return {"check", "reject"} if allowed else set()
    if refund.status == RefundStatus.CHECKED:
        ok = can_approve_refunds(user) and refund.checked_by_id != user.pk
        return {"approve", "reject"} if ok else set()
    if refund.status == RefundStatus.APPROVED:
        ok = can_execute_refunds(user) and refund.approved_by_id != user.pk
        return {"execute"} if ok else set()
    return set()


@transaction.atomic
def advance_refund(actor, refund_id: int, action: str, *, note: str = "",
                   reference: str = "") -> RefundRequest:
    refund = (RefundRequest.objects.select_for_update(of=("self",))
              .select_related("user", "event").filter(pk=refund_id).first())
    if refund is None:
        raise PaymentError("Không tìm thấy yêu cầu hoàn tiền.")
    if action not in refund_actions(actor, refund):
        raise PaymentError("Bước này cần một người khác có thẩm quyền thực hiện.")
    note, reference = (note or "").strip(), (reference or "").strip()
    amount = _money(refund.amount)
    if action == "check":
        refund.status, refund.checked_by = RefundStatus.CHECKED, actor
    elif action == "approve":
        refund.status, refund.approved_by = RefundStatus.APPROVED, actor
        _tell(refund.user, "Yêu cầu hoàn tiền đã được duyệt",
              f"Khoản {amount} sẽ được chuyển lại tài khoản bạn đã thanh toán.")
    elif action == "reject":
        if not note:
            raise PaymentError("Hãy ghi lý do không hoàn tiền.")
        refund.status = RefundStatus.REJECTED
        _tell(refund.user, "Yêu cầu hoàn tiền không được duyệt", f"Lý do: {note}")
    else:
        if not reference:
            raise PaymentError("Hãy nhập mã giao dịch ngân hàng của lần chuyển hoàn.")
        refund.status, refund.executed_by = RefundStatus.DONE, actor
        refund.transfer_reference, refund.executed_at = reference[:64], timezone.now()
        _tell(refund.user, "Đã hoàn tiền vé", f"BTC đã chuyển lại {amount}.")
    if note:
        refund.note = note[:255]
    refund.save()
    AuditLog.write(actor, f"Hoàn tiền: {refund.get_status_display()}",
                   f"#{refund.pk} {amount}", note or refund.get_reason_display())
    return refund
