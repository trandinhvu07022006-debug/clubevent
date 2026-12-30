"""
Tầng SERVICE cho M4 + M5 - nơi chứa toàn bộ quy tắc nghiệp vụ.

Vì sao tách riêng khỏi view:
  - View chỉ nhận request và trả response, không chứa logic.
  - Service test được bằng unit test mà không cần dựng HTTP request.
  - Cùng một logic dùng lại được cho web, API hay lệnh quản trị.

Đây là phần đáng nói nhất khi bảo vệ đồ án.
"""
from __future__ import annotations

import random
import re
import time
from collections import defaultdict
from typing import TYPE_CHECKING

from django.conf import settings
from django.db import OperationalError, transaction
from django.db.models import Count, Q, Sum
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, User as UserModel, canonical_email
from events.models import (EventStatus, EventVisibility, TicketType,
                           can_view_internal_events)
from notifications.models import NotificationKind
from notifications.services import notify_on_commit

from .models import (PaymentRecord, PaymentState, RefundReason, Ticket,
                     TicketStatus, TicketTransfer, TransferStatus, WaitlistEntry,
                     WaitlistStatus, make_booking_ref, make_ticket_code)
from .payments import open_partial_total, open_ticket_refund, record_payment
from .vietqr import payment_info, transfer_content

if TYPE_CHECKING:
    from django.db.models import QuerySet

    from accounts.models import User
    from events.models import Event


class BookingError(Exception):
    """Lỗi nghiệp vụ khi đặt vé. View bắt lỗi này và hiện thông báo cho user."""


class EmailNotVerified(BookingError):
    """F1.7 - Khách chưa xác minh email. View bắt riêng để chuyển sang trang nhập mã."""


_MYSQL_RETRYABLE_ERRNOS = frozenset({1205, 1213})  # Chờ khóa quá lâu hoặc khóa chéo (deadlock)


def _is_retryable_lock_error(exc: OperationalError) -> bool:
    ma_loi = exc.args[0] if exc.args else None
    if ma_loi in _MYSQL_RETRYABLE_ERRNOS:
        return True
    tin = str(exc).lower()
    return "deadlock" in tin or "lock wait timeout" in tin or "database is locked" in tin


def _run_atomic_with_retry(fn, *, max_attempts: int = 4):
    """
    Thực thi block `@transaction.atomic` kèm bounded retry khi xảy ra tranh chấp
    khóa dòng / deadlock thoáng qua (MySQL 1213/1205 hoặc SQLite busy).
    """
    for lan_thu in range(max_attempts):
        try:
            with transaction.atomic():
                return fn()
        except OperationalError as exc:
            if not _is_retryable_lock_error(exc) or lan_thu >= max_attempts - 1:
                raise
            do_tre = min(0.015 * (2 ** lan_thu) + random.uniform(0.0, 0.02), 0.2)
            time.sleep(do_tre)


def _lock_users(*user_ids: int) -> None:
    """Thứ tự khóa toàn cục mức 1: khóa các bản ghi User theo `pk` tăng dần."""
    ma_da_sap_xep = sorted({id_nguoi_dung for id_nguoi_dung in user_ids if id_nguoi_dung})
    if not ma_da_sap_xep:
        return
    list(UserModel.objects.select_for_update().filter(pk__in=ma_da_sap_xep).order_by("pk").only("pk"))


def _lock_ticket_types(*ticket_type_ids: int) -> dict[int, TicketType]:
    """Thứ tự khóa toàn cục mức 2: khóa các TicketType theo `pk` tăng dần."""
    ma_da_sap_xep = sorted({id_loai_ve for id_loai_ve in ticket_type_ids if id_loai_ve})
    if not ma_da_sap_xep:
        return {}
    ban_da_khoa = list(
        TicketType.objects.select_for_update()
        .select_related("event")
        .filter(pk__in=ma_da_sap_xep)
        .order_by("pk")
    )
    return {tt.pk: tt for tt in ban_da_khoa}


def _require_verified(user) -> None:
    """
    F1.7 - Chống gom vé bằng nhiều tài khoản ảo: Khách phải xác minh email
    (OTP) mới được đặt vé hoặc vào danh sách chờ.
    """
    if user.needs_email_verification:
        raise EmailNotVerified("Vui lòng xác minh email bằng mã OTP trước khi đặt vé.")


ACTIVE_STATUSES = (TicketStatus.PENDING, TicketStatus.CONFIRMED,
                   TicketStatus.CHECKED_IN)


def _active_count(user, event) -> int:
    """Số vé còn hiệu lực (đang chiếm chỗ) của user ở một sự kiện."""
    return Ticket.objects.filter(user=user, event=event,
                                 status__in=ACTIVE_STATUSES).count()


def _new_booking_ref() -> str:
    """
    F4.7 - Sinh mã giao dịch. 31^8 tổ hợp nên trùng gần như không thể, nhưng
    vẫn thử lại tối đa 5 lần nếu mã đã có trong các vé đang chờ thanh toán
    (tránh 2 nhóm vé cùng nội dung chuyển khoản).
    """
    ma_tham_chieu = make_booking_ref()
    for _ in range(5):
        if not Ticket.objects.filter(booking_ref=ma_tham_chieu,
                                     status=TicketStatus.PENDING).exists():
            break
        ma_tham_chieu = make_booking_ref()
    return ma_tham_chieu


def _money(value) -> str:
    return f"{int(value):,}".replace(",", ".") + "đ"


def _local(dt, fmt="%H:%M %d/%m/%Y") -> str:
    return timezone.localtime(dt).strftime(fmt)


# ---------------------------------------------------------------------------
# F7.1 - THÔNG BÁO THEO NGHIỆP VỤ (luôn chạy SAU KHI commit)
# ---------------------------------------------------------------------------
def _notify_issued(user, event, tickets, kind, title, lead):
    """
    Báo cho người vừa có vé (đặt vé hoặc được lên từ danh sách chờ).
    Vé có phí thì kèm đủ thông tin chuyển khoản trong email.
    """
    dau_tien = tickets[0]
    dia_chi_ve_cua_toi = reverse("registrations:my_tickets")
    chi_tiet = [
        ("Sự kiện", event.name),
        ("Thời gian", _local(event.starts_at)),
        ("Địa điểm", event.location),
        ("Loại vé", dau_tien.ticket_type.name),
        ("Số vé", str(len(tickets))),
        ("Mã vé", ", ".join(t.code for t in tickets)),
    ]
    ghi_chu = "Mang mã QR trong mục 'Vé của tôi' tới cửa để check-in."
    if dau_tien.status == TicketStatus.PENDING:
        tong = sum(t.price for t in tickets)
        chi_tiet += [
            ("Số tiền", _money(tong)),
            ("Nội dung chuyển khoản", transfer_content(dau_tien.booking_ref)),
            ("Hạn thanh toán", _local(dau_tien.payment_deadline)),
        ]
        ngan_hang = payment_info(dau_tien.booking_ref, tong)
        if ngan_hang:
            chi_tiet += [("Ngân hàng", ngan_hang["bank_name"]),
                         ("Số tài khoản", ngan_hang["account"]),
                         ("Chủ tài khoản", ngan_hang["account_name"])]
        ghi_chu = ("Ghi đúng nội dung chuyển khoản. Chuyển xong, bấm \"Tôi đã chuyển khoản\" "
                   "trong mục Vé của tôi để giữ chỗ trong lúc BTC đối chiếu; quá hạn mà "
                   "chưa báo thì vé tự huỷ.")
    notify_on_commit(
        user, kind, title, lead, url=dia_chi_ve_cua_toi, email_template="notice",
        context={"title": title, "message": lead, "details": chi_tiet,
                 "note": ghi_chu, "cta_url": dia_chi_ve_cua_toi,
                 "cta_label": "Xem vé của tôi"},
    )


def _notify_confirmed(user, event, tickets):
    """Báo cho người mua rằng vé đã có hiệu lực; chỉ gửi sau khi giao dịch cơ sở dữ liệu thành công."""
    tieu_de = f"Vé đã được xác nhận: {event.name}"
    cau_mo_dau = (f"BTC đã xác nhận thanh toán {len(tickets)} vé của bạn. "
                  f"Vé đã có hiệu lực, hãy mang mã QR tới cửa để check-in.")
    dia_chi_ve_cua_toi = reverse("registrations:my_tickets")
    notify_on_commit(
        user, NotificationKind.TICKET_CONFIRMED, tieu_de, cau_mo_dau,
        url=dia_chi_ve_cua_toi, email_template="notice",
        context={"title": tieu_de, "message": cau_mo_dau,
                 "details": [("Sự kiện", event.name),
                             ("Thời gian", _local(event.starts_at)),
                             ("Địa điểm", event.location),
                             ("Mã vé", ", ".join(t.code for t in tickets))],
                 "cta_url": dia_chi_ve_cua_toi, "cta_label": "Xem vé của tôi"},
    )


# ---------------------------------------------------------------------------
# F4.1 - ĐẶT VÉ
# ---------------------------------------------------------------------------
def _issue_tickets(user, ticket_type, quantity, booking_ref,
                   hold_minutes=None) -> list[Ticket]:
    """
    Trừ sold + tạo vé. Dùng chung cho đặt vé và cấp vé từ danh sách chờ.
    GIẢ ĐỊNH ticket_type ĐÃ bị select_for_update ở nơi gọi.
    """
    ticket_type.sold += quantity
    ticket_type.save(update_fields=["sold"])

    # Vé miễn phí xác nhận luôn, vé có phí phải chờ BTC xác nhận thanh toán
    la_mien_phi = ticket_type.is_free
    bay_gio = timezone.now()
    giu_cho = bay_gio + timezone.timedelta(minutes=hold_minutes or ticket_type.event.hold_minutes)
    # Tạo TỪNG vé thay vì bulk_create: trên MySQL bulk_create không trả về id,
    # vé không có id thì không gắn được vào lượt chờ (WaitlistEntry.ticket).
    # Mỗi lần tối đa MAX_TICKETS_PER_USER_PER_EVENT vé nên không đáng kể.
    return [
        Ticket.objects.create(
            event=ticket_type.event,
            ticket_type=ticket_type,
            user=user,
            price=ticket_type.price,
            booking_ref=booking_ref,
            status=TicketStatus.CONFIRMED if la_mien_phi else TicketStatus.PENDING,
            confirmed_at=bay_gio if la_mien_phi else None,
            hold_until=None if la_mien_phi else giu_cho,
        )
        for _ in range(quantity)
    ]


def book_tickets(user: User, ticket_type_id: int, quantity: int,
                 event_id: int | None = None) -> list[Ticket]:
    """
    Đặt `quantity` vé loại `ticket_type_id` cho `user` (thứ tự khóa chuẩn User -> TicketType -> Ticket).
    """
    if quantity < 1:
        raise BookingError("Số lượng vé phải lớn hơn 0.")
    if getattr(user, "is_locked", False):
        raise BookingError("Tài khoản của bạn đang bị khoá.")
    _require_verified(user)

    def _op():
        _lock_users(user.pk)
        loai_ve_da_khoa = _lock_ticket_types(ticket_type_id)
        loai_ve = loai_ve_da_khoa.get(ticket_type_id)
        if loai_ve is None:
            raise BookingError("Loại vé không tồn tại.")

        su_kien = loai_ve.event
        if event_id is not None and loai_ve.event_id != event_id:
            raise BookingError("Loại vé không thuộc sự kiện này.")
        if su_kien.visibility == EventVisibility.INTERNAL and not can_view_internal_events(user):
            raise BookingError("Sự kiện nội bộ chỉ dành cho thành viên CLB.")

        if su_kien.status != EventStatus.OPEN:
            raise BookingError("Sự kiện hiện không mở đăng ký.")
        if timezone.now() > su_kien.register_deadline or su_kien.is_past:
            raise BookingError("Đã quá hạn đăng ký sự kiện này.")

        gioi_han = su_kien.ticket_limit
        dang_so_huu = _active_count(user, su_kien)
        if dang_so_huu + quantity > gioi_han:
            raise BookingError(
                f"Mỗi người chỉ được đăng ký tối đa {gioi_han} vé cho một sự kiện. "
                f"Bạn đang có {dang_so_huu} vé, chỉ có thể đặt thêm {max(gioi_han - dang_so_huu, 0)} vé."
            )

        if loai_ve.sold + quantity > loai_ve.quota:
            so_con_lai = loai_ve.remaining
            if so_con_lai == 0:
                raise BookingError("Loại vé này đã hết chỗ.")
            raise BookingError(f"Chỉ còn {so_con_lai} chỗ cho loại vé này.")

        ds_ve = _issue_tickets(user, loai_ve, quantity, _new_booking_ref())

        if ds_ve[0].status == TicketStatus.CONFIRMED:
            _notify_issued(user, su_kien, ds_ve, NotificationKind.TICKET_CONFIRMED,
                           f"Đăng ký thành công: {su_kien.name}",
                           f"Bạn đã đăng ký {len(ds_ve)} vé cho sự kiện {su_kien.name}.")
        else:
            _notify_issued(user, su_kien, ds_ve, NotificationKind.TICKET_PENDING,
                           f"Giữ chỗ thành công: {su_kien.name}",
                           f"Bạn đã giữ {len(ds_ve)} vé cho sự kiện {su_kien.name}. "
                           f"Vui lòng chuyển khoản trước {_local(ds_ve[0].payment_deadline)}.")
        return ds_ve

    return _run_atomic_with_retry(_op)


# ---------------------------------------------------------------------------
# F4.3 - HUỶ VÉ
# ---------------------------------------------------------------------------
def cancel_ticket(user: User, ticket_id: int) -> Ticket:
    """Huỷ vé và TRẢ LẠI chỗ theo thứ tự khóa User -> TicketType -> Ticket."""
    def _op():
        thong_tin_kem = (
            Ticket.objects.filter(pk=ticket_id, user=user)
            .values("user_id", "ticket_type_id")
            .first()
        )
        if thong_tin_kem is None:
            raise BookingError("Không tìm thấy vé của bạn.")

        _lock_users(thong_tin_kem["user_id"])
        loai_ve_da_khoa = _lock_ticket_types(thong_tin_kem["ticket_type_id"])
        try:
            ve = (
                Ticket.objects.select_for_update()
                .select_related("event", "ticket_type")
                .get(pk=ticket_id, user=user)
            )
        except Ticket.DoesNotExist:
            raise BookingError("Không tìm thấy vé của bạn.")

        if not ve.can_cancel:
            raise BookingError(
                f"Chỉ được huỷ vé trước giờ diễn ra ít nhất "
                f"{settings.CANCEL_BEFORE_HOURS} giờ và khi chưa check-in."
            )

        loai_ve = loai_ve_da_khoa.get(ve.ticket_type_id) or (
            TicketType.objects.select_for_update().select_related("event")
            .get(pk=ve.ticket_type_id)
        )
        da_tra_tien = ve.status == TicketStatus.CONFIRMED and ve.price > 0
        ve.status = TicketStatus.CANCELLED
        ve.save(update_fields=["status"])
        ve.transfers.filter(status=TransferStatus.PENDING).update(
            status=TransferStatus.CANCELLED, responded_at=timezone.now())
        if da_tra_tien:
            open_ticket_refund(ve, RefundReason.BUYER_CANCEL)
        AuditLog.write(user, "Huỷ vé", ve.code,
                       f"{ve.event.name}" + (" - chờ hoàn tiền" if da_tra_tien else ""))
        loai_ve.sold = max(loai_ve.sold - 1, 0)
        loai_ve.save(update_fields=["sold"])
        promote_from_waitlist(loai_ve)
        return ve

    return _run_atomic_with_retry(_op)


# ---------------------------------------------------------------------------
# F4.4 + F4.7 - XÁC NHẬN THANH TOÁN
# ---------------------------------------------------------------------------
EXPIRED_HOLD = ("Đã quá hạn giữ chỗ. Nếu sao kê cho thấy tiền đã về, hãy chọn "
                "\"Nhận dù quá hạn\" để ghi nhận ngoại lệ.")


def claim_payment(user: User, booking_ref: str) -> list[Ticket]:
    """
    Người mua báo đã chuyển khoản: giữ chỗ thêm trong lúc BTC đối soát.

    Chỉ báo được khi còn hạn và chỉ một lần cho mỗi lần đặt, nên không thể dùng để
    giữ vé vô thời hạn.
    """
    def _op():
        _lock_users(user.pk)
        ds_ve = list(Ticket.objects.select_for_update().select_related("event")
                     .filter(user=user, booking_ref=booking_ref, status=TicketStatus.PENDING))
        if not ds_ve:
            raise BookingError("Không có vé nào đang chờ thanh toán với mã giao dịch này.")
        if ds_ve[0].payment_claimed_at:
            raise BookingError("Bạn đã báo chuyển khoản. BTC đang đối soát.")
        if ds_ve[0].is_payment_expired:
            raise BookingError("Đã hết thời gian giữ chỗ. Nếu tiền đã trừ, hãy liên hệ BTC "
                               "kèm mã giao dịch để được cấp lại vé hoặc hoàn tiền.")
        bay_gio = timezone.now()
        for ve in ds_ve:
            ve.payment_claimed_at = bay_gio
            ve.hold_until = bay_gio + timezone.timedelta(hours=settings.PAYMENT_DEADLINE_HOURS)
            ve.save(update_fields=["payment_claimed_at", "hold_until"])
        AuditLog.write(user, "Báo đã chuyển khoản", booking_ref, ds_ve[0].event.name)
        return ds_ve

    return _run_atomic_with_retry(_op)


def confirm_payment(staff: User, ticket_id: int) -> Ticket:
    """
    BTC đánh dấu vé đã thanh toán: Chờ thanh toán -> Đã xác nhận (thứ tự khóa chuẩn).
    """
    def _op():
        thong_tin_kem = (
            Ticket.objects.filter(pk=ticket_id)
            .values("user_id", "ticket_type_id")
            .first()
        )
        if thong_tin_kem is None:
            raise BookingError("Không tìm thấy vé.")

        _lock_users(thong_tin_kem["user_id"])
        _lock_ticket_types(thong_tin_kem["ticket_type_id"])
        try:
            ve = Ticket.objects.select_for_update().get(pk=ticket_id)
        except Ticket.DoesNotExist:
            raise BookingError("Không tìm thấy vé.")

        if ve.status != TicketStatus.PENDING:
            raise BookingError(
                f"Vé đang ở trạng thái '{ve.get_status_display()}', "
                f"không cần xác nhận thanh toán."
            )

        if ve.is_payment_expired:
            raise BookingError(EXPIRED_HOLD)
        ve.status = TicketStatus.CONFIRMED
        ve.confirmed_at = timezone.now()
        ve.save(update_fields=["status", "confirmed_at"])
        record_payment(tickets=[ve], amount=ve.price, expected=ve.price,
                       state=PaymentState.MATCHED, ref=ve.booking_ref, staff=staff)
        AuditLog.write(staff, "Xác nhận thanh toán", ve.code,
                       f"{ve.user} - {ve.event.name}")
        _notify_confirmed(ve.user, ve.event, [ve])
        return ve

    return _run_atomic_with_retry(_op)


def confirm_booking(staff: User | None, booking_ref: str, *, accept_late: bool = False,
                    paid_at=None) -> list[Ticket]:
    """
    F4.7 - Xác nhận cả nhóm vé cùng mã giao dịch theo thứ tự User -> TicketType -> Ticket.

    Hạn giữ chỗ được kiểm tra ngay lúc xác nhận, không phụ thuộc chu trình dọn vé đã chạy
    hay chưa. `paid_at` là giờ ngân hàng ghi nhận; `accept_late` là ngoại lệ do BTC chọn.
    """
    booking_ref = (booking_ref or "").strip().upper()

    def _op():
        dong_thong_tin = list(
            Ticket.objects.filter(booking_ref=booking_ref, status=TicketStatus.PENDING)
            .values("pk", "user_id", "ticket_type_id")
        )
        if not dong_thong_tin:
            raise BookingError("Không có vé nào đang chờ thanh toán với mã giao dịch này.")
        _lock_users(*(r["user_id"] for r in dong_thong_tin))
        _lock_ticket_types(*(r["ticket_type_id"] for r in dong_thong_tin))
        ds_ve = list(
            Ticket.objects.select_for_update()
            .select_related("user", "event")
            .filter(pk__in=sorted(r["pk"] for r in dong_thong_tin), status=TicketStatus.PENDING)
            .order_by("pk")
        )
        if not ds_ve:
            raise BookingError("Không có vé nào đang chờ thanh toán với mã giao dịch này.")
        bay_gio = timezone.now()
        tre = (paid_at or bay_gio) > ds_ve[0].payment_deadline
        if tre and not accept_late:
            raise BookingError(EXPIRED_HOLD)
        for t in ds_ve:
            t.status = TicketStatus.CONFIRMED
            t.confirmed_at = bay_gio
        Ticket.objects.bulk_update(ds_ve, ["status", "confirmed_at"])
        dau_tien = ds_ve[0]
        if staff is not None:
            tong = sum(t.price for t in ds_ve)
            # Đủ tiền rồi thì các khoản chuyển thiếu trước đó của mã này coi như đã gộp.
            PaymentRecord.objects.filter(
                booking_ref=booking_ref, state=PaymentState.UNDERPAID
            ).update(state=PaymentState.RESOLVED, resolved_by=staff, resolved_at=bay_gio,
                     note="Gộp vào lần BTC xác nhận đủ tiền")
            record_payment(tickets=ds_ve, amount=tong, expected=tong,
                           state=PaymentState.MATCHED, ref=booking_ref, staff=staff,
                           note="BTC nhận dù quá hạn" if tre else "BTC đối chiếu sao kê")
        AuditLog.write(staff, "Xác nhận thanh toán", booking_ref,
                       f"{len(ds_ve)} vé - {dau_tien.user} - {dau_tien.event.name}"
                       + (" - nhận dù quá hạn" if tre else ""))
        _notify_confirmed(dau_tien.user, dau_tien.event, ds_ve)
        return ds_ve

    return _run_atomic_with_retry(_op)


# Nội dung CK bị ngân hàng chèn thêm tiền tố/hậu tố, có khi bỏ dấu cách:
# "MBVCB.123.KMG 3DUNG4TD.CT tu ..." hoặc "KMG3DUNG4TD". Bảng chữ khớp
# BOOKING_REF_ALPHABET (không có 0, 1, I, L, O).
TRANSFER_REF_RE = re.compile(r"KMG\s*([2-9A-HJKMNP-Z]{8})")


def auto_confirm_transfer(content: str, amount: int, account: str = "",
                          external_id: str = "", paid_at=None,
                          staff: User | None = None) -> tuple[bool, str]:
    """
    Ghi nhận tiền vào từ webhook hoặc sao kê ngân hàng và tự xác nhận khi khớp hoàn toàn.

    Khoản thiếu, thừa, trùng, muộn hoặc sai nội dung được lưu lại để BTC quyết định.
    Webhook gọi lại nhiều lần an toàn nhờ `external_id` duy nhất.
    """
    if settings.BANK_ACCOUNT and (account or "").strip() != settings.BANK_ACCOUNT:
        return False, "Không phải tài khoản nhận tiền của CLB."
    if amount <= 0:
        return False, "Số tiền không hợp lệ."
    external_id = (external_id or "").strip()[:64]
    ket_qua_khop = TRANSFER_REF_RE.search((content or "").upper())
    ma_tham_chieu = ket_qua_khop.group(1) if ket_qua_khop else ""

    def _op():
        ds_dong_du_lieu = list(Ticket.objects.filter(booking_ref=ma_tham_chieu).values(
            "pk", "user_id", "ticket_type_id")) if ma_tham_chieu else []
        _lock_users(*(r["user_id"] for r in ds_dong_du_lieu))
        _lock_ticket_types(*(r["ticket_type_id"] for r in ds_dong_du_lieu))
        if external_id:
            da_gap = PaymentRecord.objects.filter(external_id=external_id).first()
            if da_gap:
                return False, "Giao dịch này đã được ghi nhận trước đó."
        ds_ve = list(Ticket.objects.select_for_update().select_related("event", "user")
                     .filter(pk__in=[r["pk"] for r in ds_dong_du_lieu]).order_by("pk"))
        dang_cho = [t for t in ds_ve if t.status == TicketStatus.PENDING]

        def save(state, expected=0):
            record_payment(tickets=dang_cho or ds_ve, amount=amount, expected=expected,
                           state=state, ref=ma_tham_chieu, content=content or "",
                           external_id=external_id, received_at=paid_at, staff=staff)
            if state != PaymentState.MATCHED:
                AuditLog.write(staff, f"Tiền vé cần đối soát: {state.label}", ma_tham_chieu or "không có mã",
                               f"Nhận {_money(amount)} / cần {_money(expected)}")

        if not ds_ve:
            save(PaymentState.UNMATCHED)
            return False, "Nội dung không khớp vé nào. BTC sẽ đối soát."
        if not dang_cho:
            con_ve_hieu_luc = any(t.is_active for t in ds_ve)
            save(PaymentState.DUPLICATE if con_ve_hieu_luc else PaymentState.LATE)
            if con_ve_hieu_luc:
                return False, f"Mã {ma_tham_chieu} đã được thanh toán trước đó."
            return False, f"Mã {ma_tham_chieu} đã hết hạn giữ chỗ."

        tong = sum(t.price for t in dang_cho)
        da_nhan_duoc = open_partial_total(ma_tham_chieu) + amount
        if da_nhan_duoc < tong:
            save(PaymentState.UNDERPAID, tong)
            notify_on_commit(
                dang_cho[0].user, NotificationKind.TICKET_PENDING,
                f"Chuyển khoản còn thiếu: {dang_cho[0].event.name}",
                f"BTC đã nhận {_money(da_nhan_duoc)}, còn thiếu {_money(tong - da_nhan_duoc)}. "
                f"Hãy chuyển thêm với cùng nội dung KMG {ma_tham_chieu}.",
                url=reverse("registrations:my_tickets"))
            return False, f"Mã {ma_tham_chieu} chuyển thiếu tiền."
        try:
            da_xac_nhan = confirm_booking(None, ma_tham_chieu, paid_at=paid_at)
        except BookingError:
            save(PaymentState.LATE, tong)
            return False, f"Mã {ma_tham_chieu} đã hết hạn giữ chỗ."
        PaymentRecord.objects.filter(booking_ref=ma_tham_chieu, state=PaymentState.UNDERPAID).update(
            state=PaymentState.RESOLVED, resolved_at=timezone.now(), note="Đã chuyển bù đủ")
        # Phần còn phải thu của lần chuyển này sau khi trừ các khoản đã chuyển thiếu trước đó
        so_tien_con_thieu = tong - (da_nhan_duoc - amount)
        save(PaymentState.OVERPAID if amount > so_tien_con_thieu else PaymentState.MATCHED, so_tien_con_thieu)
        return True, f"Đã xác nhận {len(da_xac_nhan)} vé mã {ma_tham_chieu}."

    return _run_atomic_with_retry(_op)


def pending_bookings(keyword: str = "", events=None) -> list[dict]:
    """
    F4.7 - Vé chờ thanh toán gom theo mã giao dịch, cho trang Xác nhận TT.
    Tìm được theo mã giao dịch (có hoặc không có tiền tố "KMG"), mã vé,
    tên hoặc MSSV người đặt.
    """
    qs = (Ticket.objects.filter(status=TicketStatus.PENDING)
          .select_related("event", "ticket_type", "user")
          .order_by("created_at", "id"))
    if events is not None:
        qs = qs.filter(event__in=events)
    keyword = (keyword or "").strip()
    if keyword:
        ma_tham_chieu = keyword.upper().removeprefix("KMG").strip()
        ds_ma_tham_chieu = (Ticket.objects.filter(status=TicketStatus.PENDING)
                            .filter(Q(booking_ref=ma_tham_chieu)
                                    | Q(code__icontains=keyword)
                                    | Q(user__full_name__icontains=keyword)
                                    | Q(user__mssv__icontains=keyword))
                            .values_list("booking_ref", flat=True))
        qs = qs.filter(booking_ref__in=list(ds_ma_tham_chieu))

    ds_nhom = {}
    for t in qs:
        g = ds_nhom.setdefault(t.booking_ref, {
            "ref": t.booking_ref, "user": t.user, "event": t.event,
            "ticket_type": t.ticket_type, "tickets": [], "total": 0,
            "created_at": t.created_at,
        })
        g["tickets"].append(t)
        g["total"] += t.price
    for g in ds_nhom.values():
        dau_tien = g["tickets"][0]
        g["deadline"] = dau_tien.payment_deadline
        g["is_expired"] = dau_tien.is_payment_expired
        g["claimed_at"] = dau_tien.payment_claimed_at
        g["content"] = transfer_content(g["ref"])
    return list(ds_nhom.values())


# ---------------------------------------------------------------------------
# F5.1 - Soát vé vào cửa
# ---------------------------------------------------------------------------
# Ba kết quả có thể xảy ra, đúng như đặc tả use case UC10
CHECKIN_OK = "OK"
CHECKIN_USED = "USED"
CHECKIN_INVALID = "INVALID"
# F5.5 - Vé hợp lệ nhưng sự kiện yêu cầu đối chiếu giấy tờ: CHƯA cho vào,
# chờ BTC xem thẻ SV / CCCD rồi bấm xác nhận (gọi lại với id_confirmed=True)
CHECKIN_VERIFY = "VERIFY"


@transaction.atomic
def check_in(staff: User, code: str, event: Event | None = None,
             id_confirmed: bool = False) -> tuple[str, Ticket | None, str]:
    """
    Quét hoặc nhập mã vé để check-in.

    Trả về tuple (kết quả, vé, thông báo):
      - CHECKIN_OK      : vé hợp lệ, đã chuyển sang Đã check-in
      - CHECKIN_USED    : vé này đã check-in trước đó rồi
      - CHECKIN_INVALID : sai mã, chưa thanh toán, vé đã huỷ, hoặc vé của
                          sự kiện khác
      - CHECKIN_VERIFY  : sự kiện bật vé ghi danh, vé hợp lệ nhưng BTC phải
                          đối chiếu giấy tờ rồi gọi lại với id_confirmed=True

    `select_for_update` ở đây chặn trường hợp 2 máy cùng quét 1 mã trong
    cùng thời điểm, nếu không thì cả hai đều báo hợp lệ.
    """
    code = (code or "").strip().upper()
    if not code:
        return CHECKIN_INVALID, None, "Chưa nhập mã vé."

    try:
        ve = (Ticket.objects
              .select_for_update()
              .select_related("event", "ticket_type", "user")
              .get(code=code))
    except Ticket.DoesNotExist:
        # F4.10 - mã cũ của vé đã chuyển nhượng: báo rõ để BTC biết đây có
        # thể là vé mua lại qua ảnh QR
        if TicketTransfer.objects.filter(old_code=code, status=TransferStatus.ACCEPTED).exists():
            return (CHECKIN_INVALID, None,
                    f"Mã {code} đã hết hiệu lực vì vé đã được chuyển nhượng "
                    f"cho người khác. Người giữ vé mới có mã khác.")
        return CHECKIN_INVALID, None, f"Mã vé {code} không tồn tại."

    # Vé của sự kiện khác - lỗi hay gặp khi BTC mở sai trang check-in
    if event is not None and ve.event_id != event.id:
        return (CHECKIN_INVALID, ve,
                f"Vé này thuộc sự kiện '{ve.event.name}', không phải sự kiện đang check-in.")

    if ve.status == TicketStatus.CHECKED_IN:
        return (CHECKIN_USED, ve,
                f"Vé đã được check-in lúc {timezone.localtime(ve.checked_in_at):%H:%M %d/%m}.")

    if ve.status == TicketStatus.CANCELLED:
        return CHECKIN_INVALID, ve, "Vé đã bị huỷ."

    if ve.status == TicketStatus.PENDING:
        return CHECKIN_INVALID, ve, "Vé chưa được xác nhận thanh toán."

    # F5.5 - vé ghi danh: dừng lại cho BTC đối chiếu giấy tờ trước
    if ve.event.require_id_check and not id_confirmed:
        return (CHECKIN_VERIFY, ve,
                "Đối chiếu thẻ sinh viên / CCCD với tên trên vé trước khi cho vào.")

    # Tới đây vé đang ở Đã xác nhận -> cho vào
    ve.status = TicketStatus.CHECKED_IN
    ve.checked_in_at = timezone.now()
    ve.checked_in_by = staff
    ve.save(update_fields=["status", "checked_in_at", "checked_in_by"])
    AuditLog.write(staff, "Check-in", ve.code,
                   f"{ve.user} - {ve.event.name}"
                   + (" - đã đối chiếu giấy tờ" if id_confirmed else ""))
    return CHECKIN_OK, ve, f"Hợp lệ. Mời {ve.user.full_name} vào."


def reject_id_check(staff: User, code: str, event: Event) -> tuple[str, str]:
    """
    F5.5 - Giấy tờ không khớp tên trên vé: không cho vào, ghi nhật ký để
    truy vết (vé có thể bị mua lại / tài khoản ảo). Vé giữ nguyên trạng thái,
    chủ vé thật vẫn vào được nếu tới sau với đúng giấy tờ.
    """
    ve = (Ticket.objects.select_related("user")
          .filter(code=(code or "").strip().upper(), event=event).first())
    if ve is None:
        return CHECKIN_INVALID, "Không tìm thấy vé."
    AuditLog.write(staff, "Từ chối check-in", ve.code,
                   f"Giấy tờ không khớp {ve.user} - {event.name}")
    ten = ve.user.full_name or ve.user.username
    return CHECKIN_INVALID, f"Đã từ chối: giấy tờ không khớp tên {ten}."


def checkin_progress_data(event: Event) -> dict:
    """
    F5.4 - Tiến độ check-in, dùng chung cho trang check-in và API polling.
    Một truy vấn aggregate nhóm theo loại vé + 10 lượt check-in gần nhất.
    """
    ds_dong_du_lieu = (event.tickets.exclude(status=TicketStatus.CANCELLED)
                       .values("ticket_type__name")
                       .annotate(total=Count("id"),
                                 done=Count("id", filter=Q(status=TicketStatus.CHECKED_IN)))
                       .order_by("ticket_type__name"))
    theo_loai = [{"name": r["ticket_type__name"], "done": r["done"],
                  "total": r["total"]} for r in ds_dong_du_lieu]
    tong = sum(r["total"] for r in theo_loai)
    da_xong = sum(r["done"] for r in theo_loai)
    gan_day = (event.tickets.filter(status=TicketStatus.CHECKED_IN)
               .select_related("user").order_by("-checked_in_at")[:10])
    return {
        "total": tong,
        "done": da_xong,
        "percent": round(da_xong * 100 / tong) if tong else 0,
        "by_type": theo_loai,
        "recent": [{"name": t.user.full_name or t.user.username,
                    "at": _local(t.checked_in_at, "%H:%M")} for t in gan_day],
    }


# ---------------------------------------------------------------------------
# F4.10 - CHUYỂN NHƯỢNG VÉ
# ---------------------------------------------------------------------------
def transfer_block_reason(ticket: Ticket) -> str:
    """Lý do vé KHÔNG chuyển được ("" = chuyển được). Dùng cả cho giao diện."""
    if ticket.user.needs_email_verification:
        return "Bạn cần xác minh email trước khi chuyển nhượng vé."
    if ticket.status != TicketStatus.CONFIRMED:
        return "Chỉ chuyển được vé đã xác nhận và chưa check-in."
    gioi_han = ticket.event.starts_at - timezone.timedelta(
        hours=settings.TRANSFER_BEFORE_HOURS)
    if timezone.now() >= gioi_han:
        return (f"Chỉ chuyển được vé trước giờ diễn ra ít nhất "
                f"{settings.TRANSFER_BEFORE_HOURS} giờ.")
    if (ticket.transfers.filter(status=TransferStatus.ACCEPTED).count()
            >= settings.MAX_TRANSFERS_PER_TICKET):
        return "Vé này đã được chuyển nhượng, không chuyển tiếp được nữa."
    return ""


def pending_offer(ticket: Ticket) -> TicketTransfer | None:
    loi_moi = ticket.transfers.filter(status=TransferStatus.PENDING).select_related("to_user").first()
    return loi_moi if loi_moi and loi_moi.is_open else None


def _find_recipient(identifier: str):
    """Người nhận theo tên đăng nhập hoặc email (so theo dạng chuẩn)."""
    identifier = (identifier or "").strip()
    if not identifier:
        return None
    if "@" in identifier:
        tim_thay = UserModel.objects.filter(
            email_canonical=canonical_email(identifier)).first()
        if tim_thay:
            return tim_thay
    return UserModel.objects.filter(username__iexact=identifier).first()


def _recipient_block_reason(to_user, event) -> str:
    if to_user.is_locked:
        return "Tài khoản người nhận đang bị khoá."
    if to_user.needs_email_verification:
        return ("Người nhận chưa xác minh email. Nhờ họ đăng nhập và "
                "xác minh email trước rồi chuyển lại.")
    if event.visibility == EventVisibility.INTERNAL and not can_view_internal_events(to_user):
        return "Sự kiện nội bộ chỉ dành cho thành viên CLB."
    if _active_count(to_user, event) + 1 > event.ticket_limit:
        return f"Người nhận đã có đủ {event.ticket_limit} vé cho sự kiện này."
    return ""


def _own_ticket_for_update(user, ticket_id, *others):
    """Khoá theo thứ tự chuẩn User (pk tăng dần) -> TicketType -> Ticket."""
    thong_tin_kem = Ticket.objects.filter(pk=ticket_id, user=user).values("ticket_type_id").first()
    if thong_tin_kem is None:
        raise BookingError("Không tìm thấy vé của bạn.")
    _lock_users(user.pk, *others)
    _lock_ticket_types(thong_tin_kem["ticket_type_id"])
    ve = (Ticket.objects.select_for_update().select_related("event", "ticket_type", "user")
          .filter(pk=ticket_id, user=user).first())
    if ve is None:
        raise BookingError("Không tìm thấy vé của bạn.")
    return ve


def transfer_ticket(user: User, ticket_id: int, recipient: str) -> TicketTransfer:
    """
    Gửi lời mời nhận vé. Vé chỉ đổi chủ khi người nhận đồng ý (`accept_transfer`).
    """
    def _op():
        toi_nguoi = _find_recipient(recipient)
        if toi_nguoi is None:
            raise BookingError("Không tìm thấy tài khoản người nhận. Kiểm tra lại "
                               "tên đăng nhập hoặc email.")
        if toi_nguoi.pk == user.pk:
            raise BookingError("Không thể chuyển vé cho chính mình.")
        ve = _own_ticket_for_update(user, ticket_id, toi_nguoi.pk)
        su_kien = ve.event
        ly_do = transfer_block_reason(ve) or _recipient_block_reason(toi_nguoi, su_kien)
        if ly_do:
            raise BookingError(ly_do)
        if pending_offer(ve):
            raise BookingError("Vé này đang chờ một người khác trả lời. Hãy rút lại lời mời trước.")
        bay_gio = timezone.now()
        moi_nhat = su_kien.starts_at - timezone.timedelta(hours=settings.TRANSFER_BEFORE_HOURS)
        loi_moi = TicketTransfer.objects.create(
            ticket=ve, from_user=user, to_user=toi_nguoi, old_code=ve.code,
            status=TransferStatus.PENDING,
            expires_at=min(bay_gio + timezone.timedelta(hours=settings.TRANSFER_OFFER_HOURS), moi_nhat))
        AuditLog.write(user, "Mời nhận vé", ve.code, f"{user} -> {toi_nguoi} - {su_kien.name}")
        url = reverse("registrations:my_tickets")
        nguoi_trao = user.full_name or user.username
        tieu_de = f"{nguoi_trao} muốn chuyển cho bạn 1 vé"
        cau_mo_dau = f"Vé sự kiện {su_kien.name}. Hãy đồng ý hoặc từ chối trước {_local(loi_moi.expires_at)}."
        notify_on_commit(
            toi_nguoi, NotificationKind.TICKET_TRANSFER, tieu_de, cau_mo_dau, url=url,
            email_template="notice",
            context={"title": tieu_de, "message": cau_mo_dau,
                     "details": [("Sự kiện", su_kien.name),
                                 ("Thời gian", _local(su_kien.starts_at)),
                                 ("Địa điểm", su_kien.location),
                                 ("Loại vé", ve.ticket_type.name)],
                     "note": ("Sự kiện có đối chiếu giấy tờ: mang thẻ sinh viên hoặc "
                              "CCCD đúng tên tài khoản của bạn.")
                             if su_kien.require_id_check else "",
                     "cta_url": url, "cta_label": "Xem lời mời"})
        return loi_moi

    return _run_atomic_with_retry(_op)


def _offer_for_update(offer_id: int, **who) -> tuple[TicketTransfer, Ticket]:
    loi_moi = TicketTransfer.objects.filter(pk=offer_id, **who).select_related("from_user").first()
    if loi_moi is None:
        raise BookingError("Không tìm thấy lời mời nhận vé.")
    ve = _own_ticket_for_update(loi_moi.from_user, loi_moi.ticket_id, loi_moi.to_user_id)
    loi_moi = TicketTransfer.objects.select_for_update().get(pk=loi_moi.pk)
    if not loi_moi.is_open:
        raise BookingError("Lời mời này đã được trả lời hoặc đã hết hạn.")
    return loi_moi, ve


def _answer(offer, status):
    offer.status, offer.responded_at = status, timezone.now()
    offer.save(update_fields=["status", "responded_at"])


def accept_transfer(user: User, offer_id: int) -> Ticket:
    """Người nhận đồng ý: kiểm tra lại mọi điều kiện rồi đổi chủ và cấp mã vé mới."""
    def _op():
        loi_moi, ve = _offer_for_update(offer_id, to_user=user)
        su_kien, nguoi_trao = ve.event, ve.user
        ly_do = transfer_block_reason(ve) or _recipient_block_reason(user, su_kien)
        if ly_do:
            raise BookingError(ly_do)
        ma_cu = ve.code
        ve.user = user
        ve.code = make_ticket_code()
        ve.save(update_fields=["user", "code"])
        loi_moi.old_code = ma_cu
        loi_moi.save(update_fields=["old_code"])
        _answer(loi_moi, TransferStatus.ACCEPTED)
        AuditLog.write(user, "Chuyển nhượng vé", ma_cu,
                       f"{nguoi_trao} -> {user} - {su_kien.name} - mã mới {ve.code}")
        luot_xep_hang = (WaitlistEntry.objects.select_for_update()
                         .filter(ticket_type__event=su_kien, user=user,
                                 status=WaitlistStatus.WAITING)
                         .order_by("created_at", "id").first())
        if luot_xep_hang:
            luot_xep_hang.status = WaitlistStatus.CANCELLED
            luot_xep_hang.resolved_at = timezone.now()
            luot_xep_hang.save(update_fields=["status", "resolved_at"])
        nguoi_lay = user.full_name or user.username
        notify_on_commit(
            nguoi_trao, NotificationKind.TICKET_TRANSFER, f"Đã chuyển vé: {su_kien.name}",
            f"{nguoi_lay} đã nhận vé {ma_cu}. Mã vé cũ không còn hiệu lực.",
            url=reverse("registrations:my_tickets"))
        return ve

    return _run_atomic_with_retry(_op)


def decline_transfer(user: User, offer_id: int) -> None:
    """Người nhận từ chối, hoặc người gửi rút lại. Vé giữ nguyên chủ và mã."""
    def _op():
        cua_toi = TicketTransfer.objects.filter(pk=offer_id, from_user=user).exists()
        loi_moi, ve = _offer_for_update(
            offer_id, **({"from_user": user} if cua_toi else {"to_user": user}))
        _answer(loi_moi, TransferStatus.CANCELLED if cua_toi else TransferStatus.DECLINED)
        if not cua_toi:
            notify_on_commit(
                ve.user, NotificationKind.TICKET_TRANSFER,
                f"Vé chưa được nhận: {ve.event.name}",
                f"{user.full_name or user.username} đã từ chối. Vé vẫn thuộc về bạn.",
                url=reverse("registrations:my_tickets"))

    _run_atomic_with_retry(_op)


def expire_transfer_offers() -> int:
    """Đóng lời mời quá hạn trả lời."""
    bay_gio = timezone.now()
    return TicketTransfer.objects.filter(
        status=TransferStatus.PENDING, expires_at__lte=bay_gio
    ).update(status=TransferStatus.EXPIRED, responded_at=bay_gio)


# ---------------------------------------------------------------------------
# F4.5 - TỰ HUỶ VÉ QUÁ HẠN THANH TOÁN
# ---------------------------------------------------------------------------
def release_expired_tickets() -> int:
    """
    Huỷ các vé Chờ thanh toán quá hạn theo thứ tự khóa chuẩn User -> TicketType -> Ticket.
    """
    def _op():
        bay_gio = timezone.now()
        han_thoi_gian = bay_gio - timezone.timedelta(hours=settings.PAYMENT_DEADLINE_HOURS)
        dong_thong_tin = list(
            Ticket.objects.filter(status=TicketStatus.PENDING)
            .filter(Q(hold_until__lt=bay_gio) | Q(event__starts_at__lt=bay_gio)
                    | Q(hold_until__isnull=True, created_at__lt=han_thoi_gian))
            .values("pk", "user_id", "ticket_type_id")
        )
        if not dong_thong_tin:
            return 0
        _lock_users(*(r["user_id"] for r in dong_thong_tin))
        loai_ve_da_khoa = _lock_ticket_types(*(r["ticket_type_id"] for r in dong_thong_tin))
        da_het_han = list(
            Ticket.objects.select_for_update()
            .select_related("user", "event")
            .filter(pk__in=sorted(r["pk"] for r in dong_thong_tin), status=TicketStatus.PENDING)
            .order_by("pk")
        )

        so_luong = 0
        theo_nguoi = defaultdict(list)
        loai_ve_duoc_tra = set()
        for ve in da_het_han:
            # Người mua có thể vừa báo đã chuyển khoản trong lúc chờ khoá
            if not ve.is_payment_expired:
                continue
            loai_ve = loai_ve_da_khoa.get(ve.ticket_type_id) or (
                TicketType.objects.select_for_update().select_related("event")
                .get(pk=ve.ticket_type_id)
            )
            ve.status = TicketStatus.CANCELLED
            ve.save(update_fields=["status"])
            loai_ve.sold = max(loai_ve.sold - 1, 0)
            loai_ve.save(update_fields=["sold"])
            theo_nguoi[(ve.user, ve.event)].append(ve)
            loai_ve_duoc_tra.add(ve.ticket_type_id)
            so_luong += 1

        for so_loai_ve in sorted(loai_ve_duoc_tra):
            tt = loai_ve_da_khoa.get(so_loai_ve) or (
                TicketType.objects.select_for_update().select_related("event").get(pk=so_loai_ve)
            )
            promote_from_waitlist(tt)

        for (nguoi_dung, su_kien), ds_ve in theo_nguoi.items():
            tieu_de = f"Vé đã tự huỷ: {su_kien.name}"
            cau_mo_dau = (f"{len(ds_ve)} vé của bạn cho sự kiện {su_kien.name} đã bị huỷ "
                          f"vì quá hạn thanh toán. Chỗ đã được nhường cho người khác.")
            notify_on_commit(
                nguoi_dung, NotificationKind.TICKET_EXPIRED, tieu_de, cau_mo_dau,
                url=su_kien.get_absolute_url(), email_template="notice",
                context={"title": tieu_de, "message": cau_mo_dau,
                         "details": [("Mã vé", ", ".join(t.code for t in ds_ve))],
                         "cta_url": su_kien.get_absolute_url(),
                         "cta_label": "Xem sự kiện"},
            )
        return so_luong

    return _run_atomic_with_retry(_op)


# ---------------------------------------------------------------------------
# F4.8 - DANH SÁCH CHỜ
# ---------------------------------------------------------------------------
def _waiting_count(user, event) -> int:
    return WaitlistEntry.objects.filter(
        user=user, ticket_type__event=event,
        status=WaitlistStatus.WAITING).count()


def join_waitlist(user: User, ticket_type_id: int) -> WaitlistEntry:
    """
    Vào danh sách chờ theo thứ tự khóa chuẩn User -> TicketType -> WaitlistEntry.
    """
    if getattr(user, "is_locked", False):
        raise BookingError("Tài khoản của bạn đang bị khoá.")
    _require_verified(user)

    def _op():
        _lock_users(user.pk)
        loai_ve_da_khoa = _lock_ticket_types(ticket_type_id)
        tt = loai_ve_da_khoa.get(ticket_type_id)
        if tt is None:
            raise BookingError("Loại vé không tồn tại.")
        ev = tt.event
        if ev.visibility == EventVisibility.INTERNAL and not can_view_internal_events(user):
            raise BookingError("Sự kiện nội bộ chỉ dành cho thành viên CLB.")
        if not ev.is_registerable:
            raise BookingError("Sự kiện không còn nhận đăng ký.")
        if tt.remaining > 0:
            raise BookingError("Loại vé này vẫn còn chỗ, bạn có thể đặt vé ngay.")
        if WaitlistEntry.objects.filter(ticket_type=tt, user=user,
                                        status=WaitlistStatus.WAITING).exists():
            raise BookingError("Bạn đã ở trong danh sách chờ của loại vé này.")
        dang_so_huu = _active_count(user, ev)
        so_dang_xep_hang = _waiting_count(user, ev)
        if dang_so_huu + so_dang_xep_hang + 1 > ev.ticket_limit:
            raise BookingError(
                "Bạn đã đạt giới hạn vé cho sự kiện này (tính cả lượt chờ).")
        return WaitlistEntry.objects.create(ticket_type=tt, user=user)

    return _run_atomic_with_retry(_op)


def leave_waitlist(user: User, entry_id: int) -> WaitlistEntry:
    """Rời danh sách chờ. Chỉ chủ lượt chờ, chỉ khi đang chờ."""
    da_cap_nhat = WaitlistEntry.objects.filter(
        pk=entry_id, user=user, status=WaitlistStatus.WAITING,
    ).update(status=WaitlistStatus.CANCELLED, resolved_at=timezone.now())
    if not da_cap_nhat:
        raise BookingError("Không tìm thấy lượt chờ của bạn.")
    return WaitlistEntry.objects.select_related("ticket_type__event").get(pk=entry_id)


def _resolve(entry, status, note=""):
    entry.status = status
    entry.note = note[:255]
    entry.resolved_at = timezone.now()
    entry.save(update_fields=["status", "note", "resolved_at", "ticket"])


def promote_from_waitlist(ticket_type: TicketType) -> list[WaitlistEntry]:
    """
    GỌI BÊN TRONG transaction, KHI ticket_type ĐÃ bị select_for_update.
    Lặp: còn chỗ và còn người chờ -> cấp vé cho người đầu hàng.

    Tự động cấp, KHÔNG có bước "mời rồi chờ đồng ý": vé có phí được cấp ở
    trạng thái Chờ thanh toán và đi qua đúng luồng thanh toán + tự huỷ quá
    hạn. Không trả tiền thì vé hết hạn -> chỗ lại chuyển cho người kế tiếp.

    Hai người cùng huỷ vé đồng thời không gây cấp trùng: cả hai giao dịch
    đều phải khoá dòng TicketType trước, giao dịch sau đọc được kết quả
    của giao dịch trước.

    """
    ev = ticket_type.event
    if not ev.is_registerable:
        return []                                   # hết hạn đăng ký: không cấp nữa
    ds_duoc_cap_ve = []
    while ticket_type.remaining > 0:
        muc_ghi = (WaitlistEntry.objects.select_for_update()
                   .filter(ticket_type=ticket_type, status=WaitlistStatus.WAITING)
                   .select_related("user").order_by("created_at", "id").first())
        if muc_ghi is None:
            break
        u = muc_ghi.user
        if u.is_locked:
            _resolve(muc_ghi, WaitlistStatus.SKIPPED, "Tài khoản bị khoá")
            continue
        if _active_count(u, ev) + 1 > ev.ticket_limit:
            _resolve(muc_ghi, WaitlistStatus.SKIPPED, "Đã đủ số vé tối đa")
            continue
        [ve] = _issue_tickets(u, ticket_type, 1, _new_booking_ref(),
                              settings.WAITLIST_HOLD_MINUTES)
        muc_ghi.ticket = ve
        _resolve(muc_ghi, WaitlistStatus.PROMOTED)
        ds_duoc_cap_ve.append(muc_ghi)
        cau_mo_dau = (f"Đã có chỗ trống cho sự kiện {ev.name} và bạn là người tiếp "
                      f"theo trong danh sách chờ. Hệ thống đã cấp 1 vé cho bạn.")
        if ve.status == TicketStatus.PENDING:
            cau_mo_dau += " Vui lòng chuyển khoản trước hạn để giữ vé."
        _notify_issued(u, ev, [ve], NotificationKind.WAITLIST_PROMOTED,
                       f"Bạn đã có vé: {ev.name}", cau_mo_dau)
    return ds_duoc_cap_ve


@transaction.atomic
def expire_waitlists() -> int:
    """
    Dọn lượt chờ không còn cơ hội: sự kiện đã xong/huỷ/đóng hoặc quá hạn
    đăng ký. Báo "rất tiếc" cho mỗi người một lần mỗi sự kiện.
    """
    bay_gio = timezone.now()
    cac_muc_ghi = list(WaitlistEntry.objects.select_for_update()
                       .select_related("user", "ticket_type__event")
                       .filter(status=WaitlistStatus.WAITING)
                       .filter(Q(ticket_type__event__status__in=[
                               EventStatus.DONE, EventStatus.CANCELLED,
                               EventStatus.CLOSED])
                               | Q(ticket_type__event__register_deadline__lt=bay_gio)))
    da_bao = set()
    for e in cac_muc_ghi:
        e.status = WaitlistStatus.EXPIRED
        e.resolved_at = bay_gio
        ev = e.ticket_type.event
        if (e.user_id, ev.pk) not in da_bao:
            da_bao.add((e.user_id, ev.pk))
            notify_on_commit(
                e.user, NotificationKind.WAITLIST_EXPIRED,
                f"Danh sách chờ đã đóng: {ev.name}",
                f"Rất tiếc, đã không có chỗ trống cho bạn ở sự kiện {ev.name}.",
                url=ev.get_absolute_url())
    WaitlistEntry.objects.bulk_update(cac_muc_ghi, ["status", "resolved_at"])
    return len(cac_muc_ghi)


def event_waitlist(event: Event) -> QuerySet[WaitlistEntry]:
    """Danh sách chờ của sự kiện cho trang BTC."""
    return (WaitlistEntry.objects.filter(ticket_type__event=event)
            .select_related("user", "ticket_type", "ticket")
            .order_by("created_at", "id"))


# ---------------------------------------------------------------------------
# F8.1 - LỊCH SỬ THAM GIA
# ---------------------------------------------------------------------------
def attended_events(user: User):
    """Các sự kiện user đã check-in, mới nhất trước, mỗi sự kiện 1 dòng."""
    from events.models import Event as EventModel
    return (EventModel.objects
            .filter(tickets__user=user, tickets__status=TicketStatus.CHECKED_IN)
            .distinct().order_by("-starts_at"))


def user_stats(user: User) -> dict:
    """Số liệu nhỏ cho trang hồ sơ."""
    tong_hop_so_lieu = Ticket.objects.filter(user=user).aggregate(
        ever=Count("id"),
        booked=Count("id", filter=Q(status__in=ACTIVE_STATUSES)),
        attended=Count("event", filter=Q(status=TicketStatus.CHECKED_IN),
                       distinct=True),
        spent=Sum("price", filter=Q(status__in=[TicketStatus.CONFIRMED,
                                               TicketStatus.CHECKED_IN])),
    )
    tong_hop_so_lieu["spent"] = tong_hop_so_lieu["spent"] or 0
    return tong_hop_so_lieu


# ---------------------------------------------------------------------------
# F4.6 - DANH SÁCH NGƯỜI THAM GIA
# ---------------------------------------------------------------------------
def participants(event: Event, status: str | None = None,
                 keyword: str = "") -> QuerySet[Ticket]:
    """Danh sách vé của một sự kiện, có lọc theo trạng thái và tìm theo tên/MSSV."""
    qs = (Ticket.objects
          .filter(event=event)
          .select_related("user", "ticket_type")
          .order_by("ticket_type__name", "user__full_name"))
    if status:
        qs = qs.filter(status=status)
    if keyword:
        qs = qs.filter(Q(user__full_name__icontains=keyword)
                       | Q(user__mssv__icontains=keyword)
                       | Q(code__icontains=keyword))
    return qs
