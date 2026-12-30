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
    """Ghi một lần tiền về, kể cả khi sai số tiền hoặc không khớp đơn vé nào, để sau này còn đối soát."""
    dau_tien = tickets[0] if tickets else None
    return PaymentRecord.objects.create(
        booking_ref=ref[:8],
        event=dau_tien.event if dau_tien else None,
        user=dau_tien.user if dau_tien else None,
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
    ban_ghi = (PaymentRecord.objects.select_for_update().select_related("event", "user")
               .filter(pk=payment_id).first())
    duoc_phep = ban_ghi is not None and (
        can_do(staff, ban_ghi.event, EventDuty.PAYMENT) if ban_ghi.event_id
        else has_club_wide_duty(staff, EventDuty.PAYMENT)
    )
    if not duoc_phep:
        raise PaymentError("Bạn không được phân công đối soát khoản tiền này.")
    return ban_ghi


def resolve_payment(staff, payment_id: int, note: str) -> PaymentRecord:
    """Đóng một khoản đã xử lý ngoài hệ thống; bắt buộc ghi cách xử lý."""
    if not (note or "").strip():
        raise PaymentError("Hãy ghi cách đã xử lý khoản tiền này.")
    with transaction.atomic():
        ban_ghi = _payment_for_update(staff, payment_id)
        if not ban_ghi.needs_action:
            raise PaymentError("Khoản tiền này không cần xử lý.")
        _close(ban_ghi, staff, note.strip())
    return ban_ghi


def _close(record, staff, note):
    cu = record.get_state_display()
    record.state = PaymentState.RESOLVED
    record.resolved_by = staff
    record.resolved_at = timezone.now()
    record.note = note[:255]
    record.save(update_fields=["state", "resolved_by", "resolved_at", "note"])
    AuditLog.write(staff, "Xử lý khoản tiền vé", record.booking_ref or f"#{record.pk}",
                   f"{cu}: {note}")


def refund_payment(staff, payment_id: int) -> RefundRequest:
    """Tạo yêu cầu hoàn phần tiền thừa, trùng, muộn hoặc không rõ nội dung."""
    with transaction.atomic():
        ban_ghi = _payment_for_update(staff, payment_id)
        if not ban_ghi.needs_action or RefundRequest.objects.filter(payment=ban_ghi).exists():
            raise PaymentError("Khoản tiền này không cần hoàn hoặc đã có yêu cầu hoàn.")
        so_tien = ban_ghi.amount
        if ban_ghi.state == PaymentState.OVERPAID:
            so_tien = ban_ghi.amount - ban_ghi.expected
        hoan_tien = RefundRequest.objects.create(
            payment=ban_ghi, event=ban_ghi.event, user=ban_ghi.user,
            amount=so_tien, reason=RefundReason.EXCESS,
        )
        _close(ban_ghi, staff, f"Tạo yêu cầu hoàn {_money(so_tien)}")
        _tell(ban_ghi.user, "Đã tạo yêu cầu hoàn tiền",
              f"Khoản {_money(so_tien)} đang chờ kiểm tra và duyệt.")
    return hoan_tien


def reissue_late_payment(staff, payment_id: int) -> list[Ticket]:
    """Tiền tới sau khi vé đã nhả: cấp lại đúng số vé nếu còn chỗ."""
    from .services import _lock_ticket_types, _lock_users, _notify_confirmed, _run_atomic_with_retry

    def _op():
        ban_ghi = PaymentRecord.objects.filter(pk=payment_id).first()
        ds_dong_du_lieu = list(Ticket.objects.filter(
            booking_ref=ban_ghi.booking_ref if ban_ghi else "", status=TicketStatus.CANCELLED,
            refund__isnull=True,  # vé đã từng thu tiền rồi huỷ thì đi đường hoàn tiền
        ).values("pk", "user_id", "ticket_type_id"))
        _lock_users(*(r["user_id"] for r in ds_dong_du_lieu))
        ds_loai = _lock_ticket_types(*(r["ticket_type_id"] for r in ds_dong_du_lieu))
        ban_ghi = _payment_for_update(staff, payment_id)
        if ban_ghi.state != PaymentState.LATE or not ds_dong_du_lieu:
            raise PaymentError("Chỉ cấp lại vé cho khoản tiền tới muộn.")
        ds_ve = list(Ticket.objects.select_for_update().select_related("event", "user")
                     .filter(pk__in=[r["pk"] for r in ds_dong_du_lieu], status=TicketStatus.CANCELLED))
        su_kien = ds_ve[0].event
        if su_kien.status == EventStatus.CANCELLED or su_kien.is_past:
            raise PaymentError("Sự kiện đã huỷ hoặc đã diễn ra. Hãy tạo yêu cầu hoàn tiền.")
        if ban_ghi.amount < sum(t.price for t in ds_ve):
            raise PaymentError("Số tiền nhận chưa đủ cho các vé này.")
        for ma_loai, tt in ds_loai.items():
            can = sum(1 for t in ds_ve if t.ticket_type_id == ma_loai)
            if tt.remaining < can:
                raise PaymentError(f"Loại vé '{tt.name}' không còn đủ chỗ. Hãy tạo yêu cầu hoàn tiền.")
            tt.sold += can
            tt.save(update_fields=["sold"])
        bay_gio = timezone.now()
        for ve in ds_ve:
            ve.status, ve.confirmed_at = TicketStatus.CONFIRMED, bay_gio
            ve.save(update_fields=["status", "confirmed_at"])
        _close(ban_ghi, staff, f"Cấp lại {len(ds_ve)} vé")
        _notify_confirmed(ds_ve[0].user, su_kien, ds_ve)
        return ds_ve

    return _run_atomic_with_retry(_op)


# --- Hoàn tiền --------------------------------------------------------------
def open_ticket_refund(ticket: Ticket, reason: str) -> RefundRequest | None:
    """Vé có phí đã thu tiền bị huỷ thì luôn để lại một yêu cầu hoàn để theo dõi."""
    if ticket.price <= 0:
        return None
    hoan_tien, _ = RefundRequest.objects.get_or_create(
        ticket=ticket,
        defaults={"event": ticket.event, "user": ticket.user, "amount": ticket.price,
                  "reason": reason},
    )
    return hoan_tien


def can_approve_refunds(user) -> bool:
    from organization.permissions import PermissionEngine

    return PermissionEngine.authorize(user, "club.finance.approve_transaction")


def can_execute_refunds(user) -> bool:
    from organization.permissions import PermissionEngine

    return any(PermissionEngine.authorize(user, ma)
               for ma in ("club.finance.reconcile", "club.finance.create_transaction"))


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
        duoc_phep = (can_do(user, refund.event, EventDuty.PAYMENT) if refund.event_id
                     else has_club_wide_duty(user, EventDuty.PAYMENT))
        return {"check", "reject"} if duoc_phep else set()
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
    """Đưa yêu cầu hoàn tiền qua một bước: kiểm tra, duyệt, từ chối hoặc xác nhận đã chuyển.
    Mỗi bước phải do người có quyền ở bước đó làm; từ chối phải có lý do, hoàn xong phải có mã giao dịch ngân hàng.
    Hệ thống chỉ ghi nhận, không tự chuyển tiền.
    """
    hoan_tien = (RefundRequest.objects.select_for_update(of=("self",))
                 .select_related("user", "event").filter(pk=refund_id).first())
    if hoan_tien is None:
        raise PaymentError("Không tìm thấy yêu cầu hoàn tiền.")
    if action not in refund_actions(actor, hoan_tien):
        raise PaymentError("Bước này cần một người khác có thẩm quyền thực hiện.")
    note, reference = (note or "").strip(), (reference or "").strip()
    so_tien = _money(hoan_tien.amount)
    if action == "check":
        hoan_tien.status, hoan_tien.checked_by = RefundStatus.CHECKED, actor
    elif action == "approve":
        hoan_tien.status, hoan_tien.approved_by = RefundStatus.APPROVED, actor
        _tell(hoan_tien.user, "Yêu cầu hoàn tiền đã được duyệt",
              f"Khoản {so_tien} sẽ được chuyển lại tài khoản bạn đã thanh toán.")
    elif action == "reject":
        if not note:
            raise PaymentError("Hãy ghi lý do không hoàn tiền.")
        hoan_tien.status = RefundStatus.REJECTED
        _tell(hoan_tien.user, "Yêu cầu hoàn tiền không được duyệt", f"Lý do: {note}")
    else:
        if not reference:
            raise PaymentError("Hãy nhập mã giao dịch ngân hàng của lần chuyển hoàn.")
        hoan_tien.status, hoan_tien.executed_by = RefundStatus.DONE, actor
        hoan_tien.transfer_reference, hoan_tien.executed_at = reference[:64], timezone.now()
        _tell(hoan_tien.user, "Đã hoàn tiền vé", f"BTC đã chuyển lại {so_tien}.")
    if note:
        hoan_tien.note = note[:255]
    hoan_tien.save()
    AuditLog.write(actor, f"Hoàn tiền: {hoan_tien.get_status_display()}",
                   f"#{hoan_tien.pk} {so_tien}", note or hoan_tien.get_reason_display())
    return hoan_tien
