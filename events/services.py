"""
Tầng SERVICE cho M2 - Sự kiện, cùng các chức năng bám theo sự kiện:
huỷ sự kiện (B1), nhắc lịch (F7.2), file lịch .ics (F7.4), giấy chứng nhận
(F8.2) và ngân sách.
"""
from __future__ import annotations

from datetime import datetime
from datetime import timezone as dt_timezone

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, User
from events.access import needs_approval
from events.models import (Event, EventStaff, EventStatus, EventVisibility,
                           TicketType, can_view_internal_events)
from notifications.models import NotificationKind
from notifications.services import notify_many, notify_on_commit
from registrations.models import (RefundReason, Ticket, TicketStatus,
                                  TicketTransfer, TransferStatus, WaitlistEntry,
                                  WaitlistStatus)


class EventError(Exception):
    """Lỗi nghiệp vụ sự kiện, view hiện thông điệp này cho người dùng."""


@transaction.atomic
def change_event_status(user: User, event: Event, new_status: str) -> Event:
    """Cửa duy nhất để đổi trạng thái sự kiện: kiểm tra điều kiện, ghi nhật ký."""
    event = Event.objects.select_for_update().get(pk=event.pk)
    ly_do = event.status_block_reason(new_status)
    if not ly_do and new_status == EventStatus.OPEN and needs_approval(user, event):
        ly_do = "Hãy gửi Ban Chủ nhiệm duyệt sự kiện trước khi mở đăng ký."
    if ly_do:
        raise EventError(ly_do)
    if new_status == EventStatus.CANCELLED:
        cancel_event(user, event)
        return event
    cu = event.get_status_display()
    event.status = new_status
    event.save(update_fields=["status"])
    AuditLog.write(user, "Đổi trạng thái sự kiện", event.name,
                   f"{cu} -> {event.get_status_display()}")
    return event


@transaction.atomic
def save_ticket_type(actor, pk: int, *, name: str, price: int, quota: int) -> int:
    """Lưu loại vé rồi cấp chỗ mới cho người đang chờ. Trả về số người được cấp vé."""
    from registrations.services import promote_from_waitlist

    loai_ve = (TicketType.objects.select_for_update(of=("self",))
               .select_related("event").get(pk=pk))
    if quota < loai_ve.sold:
        raise EventError(f"Đã có {loai_ve.sold} vé được giữ, số lượng không được nhỏ hơn.")
    cu = f"{loai_ve.price}đ x {loai_ve.quota}"
    loai_ve.name, loai_ve.price, loai_ve.quota = name, price, quota
    loai_ve.save(update_fields=["name", "price", "quota"])
    AuditLog.write(actor, "Sửa loại vé", f"{loai_ve.event.name} - {name}",
                   f"{cu} -> {price}đ x {quota}")
    return len(promote_from_waitlist(loai_ve))


def assign_event_staff(actor, event: Event, user, duty: str) -> EventStaff:
    dong_du_lieu, moi_tao = EventStaff.objects.get_or_create(
        event=event, user=user, duty=duty, defaults={"assigned_by": actor})
    if moi_tao:
        AuditLog.write(actor, "Phân công sự kiện", event.name,
                       f"{user} - {dong_du_lieu.get_duty_display()}")
        notify_on_commit(
            user, NotificationKind.TASK_ASSIGNED, f"Bạn được phân công: {event.name}",
            f"Nhiệm vụ: {dong_du_lieu.get_duty_display()}.", url=event.get_absolute_url())
    return dong_du_lieu


def remove_event_staff(actor, row: EventStaff) -> None:
    AuditLog.write(actor, "Thu hồi phân công sự kiện", row.event.name,
                   f"{row.user} - {row.get_duty_display()}")
    row.delete()


def advance_event_statuses() -> int:
    """Tự đóng đăng ký khi quá hạn và đánh dấu đã diễn ra khi sự kiện kết thúc."""
    bay_gio = timezone.now()
    da_doi = 0
    for su_kien in Event.objects.filter(
            status__in=[EventStatus.OPEN, EventStatus.CLOSED]).filter(
            Q(register_deadline__lte=bay_gio) | Q(starts_at__lte=bay_gio)):
        if su_kien.effective_ends_at <= bay_gio:
            trang_thai_dich = EventStatus.DONE
        elif su_kien.status == EventStatus.OPEN and su_kien.register_deadline <= bay_gio:
            trang_thai_dich = EventStatus.CLOSED
        else:
            continue
        try:
            change_event_status(None, su_kien, trang_thai_dich)
            da_doi += 1
        except EventError:
            continue
    return da_doi


# ---------------------------------------------------------------------------
# B1 - HUỶ SỰ KIỆN
# ---------------------------------------------------------------------------
@transaction.atomic
def cancel_event(user: User, event: Event):
    """Huỷ sự kiện, huỷ vé, huỷ danh sách chờ và báo cho người bị ảnh hưởng."""
    # 1. LẤY DANH SÁCH NGƯỜI BỊ ẢNH HƯỞNG TRƯỚC - sau .update() là mất thông tin
    dang_hoat_dong = event.tickets.exclude(status=TicketStatus.CANCELLED)
    ma_nguoi_bi_anh_huong = set(dang_hoat_dong.values_list("user_id", flat=True))
    # Người có vé có phí đã xác nhận -> nhắc chuyện hoàn tiền
    ma_nguoi_hoan_tien = set(dang_hoat_dong.filter(
        price__gt=0, status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN],
    ).values_list("user_id", flat=True))
    nguoi_dang_xep_hang = WaitlistEntry.objects.filter(ticket_type__event=event,
                                                       status=WaitlistStatus.WAITING)
    ma_nguoi_xep_hang = set(nguoi_dang_xep_hang.values_list("user_id", flat=True))

    # 2. Khoá loại vé trước rồi mới đổi trạng thái, để không ai đặt chen vào lúc đang huỷ
    list(event.ticket_types.select_for_update().order_by("pk"))
    event.status = EventStatus.CANCELLED
    event.save(update_fields=["status"])
    # 3. Mỗi vé đã thu tiền để lại một yêu cầu hoàn, rồi huỷ vé hàng loạt
    from registrations.payments import open_ticket_refund
    for ve in dang_hoat_dong.select_related("event", "user").filter(
            price__gt=0, status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN]):
        open_ticket_refund(ve, RefundReason.EVENT_CANCEL)
    dang_hoat_dong.update(status=TicketStatus.CANCELLED)
    TicketTransfer.objects.filter(ticket__event=event, status=TransferStatus.PENDING).update(
        status=TransferStatus.CANCELLED, responded_at=timezone.now())
    # 4. Trả sold về 0 cho mọi loại vé của sự kiện (sự kiện đã huỷ, cho số liệu nhất quán)
    event.ticket_types.update(sold=0)
    # 5. Huỷ mọi lượt chờ còn hiệu lực
    nguoi_dang_xep_hang.update(status=WaitlistStatus.CANCELLED, resolved_at=timezone.now())
    # 6. Nhật ký thao tác
    AuditLog.write(user, "Huỷ sự kiện", event.name,
                   f"{len(ma_nguoi_bi_anh_huong)} người giữ vé, "
                   f"{len(ma_nguoi_hoan_tien)} người chờ hoàn tiền")

    # 7. Báo MỖI NGƯỜI MỘT LẦN dù họ giữ 4 vé - chạy sau khi commit
    tieu_de = f"Sự kiện bị huỷ: {event.name}"
    goc = f"Sự kiện {event.name} đã bị huỷ. Thành thật xin lỗi bạn."
    url = event.get_absolute_url()
    ds_nhom = [
        (ma_nguoi_hoan_tien, goc + " Yêu cầu hoàn tiền vé đã được tạo; theo dõi "
                                 "tiến độ trong mục Vé của tôi."),
        (ma_nguoi_bi_anh_huong - ma_nguoi_hoan_tien, goc),
        (ma_nguoi_xep_hang - ma_nguoi_bi_anh_huong,
         goc + " Lượt chờ của bạn cũng đã được huỷ."),
    ]

    def send():
        for ds_id, tin_nhan in ds_nhom:
            ds_nguoi_dung = list(User.objects.filter(id__in=ds_id))
            notify_many(ds_nguoi_dung, kind=NotificationKind.EVENT_CANCELLED,
                        title=tieu_de, message=tin_nhan, url=url,
                        email_template="notice",
                        context={"title": tieu_de, "message": tin_nhan,
                                 "cta_url": url, "cta_label": "Xem sự kiện"})

    transaction.on_commit(send)
    return sorted(ma_nguoi_bi_anh_huong)


# ---------------------------------------------------------------------------
# F7.2 - NHẮC LỊCH TRƯỚC 24H
# ---------------------------------------------------------------------------
def send_event_reminders() -> int:
    """
    Nhắc lịch cho sự kiện diễn ra trong 24 giờ tới. Trả về số sự kiện đã nhắc.

    - Cửa sổ "trong 24h tới" thay vì "đúng 24h": lịch chạy trễ vẫn không bỏ sót,
      sự kiện tạo khi chỉ còn 10 giờ vẫn được nhắc 1 lần.
    - Đánh dấu reminder_sent_at TRƯỚC khi gửi, trong cùng transaction có khoá
      dòng: lệnh chạy 2 lần (hoặc 2 máy song song) cũng không gửi trùng.
    - Chỉ nhắc người có vé ĐÃ XÁC NHẬN, không nhắc vé chờ thanh toán.
    """
    bay_gio = timezone.now()
    ds_ung_vien = Event.objects.filter(
        status__in=[EventStatus.OPEN, EventStatus.CLOSED],
        starts_at__gt=bay_gio, starts_at__lte=bay_gio + timezone.timedelta(hours=24),
        reminder_sent_at__isnull=True,
    ).values_list("pk", flat=True)

    da_gui = 0
    for pk in list(ds_ung_vien):
        with transaction.atomic():
            ev = Event.objects.select_for_update().get(pk=pk)
            if ev.reminder_sent_at:
                continue                               # tiến trình khác đã gửi
            ev.reminder_sent_at = bay_gio
            ev.save(update_fields=["reminder_sent_at"])
            ds_nguoi_dung = list(User.objects.filter(
                tickets__event=ev, tickets__status=TicketStatus.CONFIRMED,
            ).distinct())
            tieu_de = f"Nhắc lịch: {ev.name}"
            khi_nao = timezone.localtime(ev.starts_at).strftime("%H:%M %d/%m/%Y")
            tin_nhan = (f"Sự kiện {ev.name} sẽ diễn ra lúc {khi_nao} tại {ev.location}. "
                        f"Nhớ mang mã QR vé để check-in nhé!")
            url = reverse("registrations:my_tickets")
            boi_canh = {"title": tieu_de, "message": tin_nhan,
                        "details": [("Sự kiện", ev.name), ("Thời gian", khi_nao),
                                    ("Địa điểm", ev.location)],
                        "cta_url": url, "cta_label": "Mở vé của tôi"}
            transaction.on_commit(
                lambda users=ds_nguoi_dung, title=tieu_de, message=tin_nhan, url=url, ctx=boi_canh:
                notify_many(users, NotificationKind.EVENT_REMINDER, title, message,
                            url=url, email_template="notice", context=ctx))
            da_gui += 1
    return da_gui


# ---------------------------------------------------------------------------
# F7.4 - FILE LỊCH .ICS (RFC 5545), tự sinh không cần thư viện
# ---------------------------------------------------------------------------
def _ics_escape(text: str) -> str:
    return (str(text).replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n"))


def _ics_fold(line: str) -> str:
    """
    Gập dòng dài hơn 75 BYTE (không phải ký tự: tiếng Việt có dấu chiếm 2-3
    byte UTF-8). Chèn CRLF + 1 dấu cách, không cắt giữa một ký tự nhiều byte.
    """
    ket_xuat, hien_tai, kich_thuoc = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        # Dòng tiếp theo bắt đầu bằng 1 dấu cách nên chỉ còn 74 byte
        gioi_han = 75 if not ket_xuat else 74
        if kich_thuoc + n > gioi_han:
            ket_xuat.append(hien_tai)
            hien_tai, kich_thuoc = "", 0
        hien_tai += ch
        kich_thuoc += n
    ket_xuat.append(hien_tai)
    return "\r\n ".join(ket_xuat)


def _ics_time(dt) -> str:
    return dt.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def event_ics(event: Event) -> str:
    """Xuất sự kiện thành nội dung tệp .ics để thêm vào lịch điện thoại, kèm lời nhắc trước giờ bắt đầu."""
    dia_chi_chi_tiet = settings.SITE_URL + event.get_absolute_url()
    mo_ta = (event.description or "")[:500]
    mo_ta = (mo_ta + "\n\n" if mo_ta else "") + f"Chi tiết: {dia_chi_chi_tiet}"
    ds_dong = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//KMG Club//Su kien//VI",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:event-{event.pk}@kmgclub",
        f"DTSTAMP:{_ics_time(timezone.now())}",
        f"DTSTART:{_ics_time(event.starts_at)}",
        f"DTEND:{_ics_time(event.effective_ends_at)}",
        f"SUMMARY:{_ics_escape(event.name)}",
        f"LOCATION:{_ics_escape(event.location)}",
        f"DESCRIPTION:{_ics_escape(mo_ta)}",
        f"URL:{dia_chi_chi_tiet}",
        "STATUS:" + ("CANCELLED" if event.status == EventStatus.CANCELLED
                     else "CONFIRMED"),
        "BEGIN:VALARM",
        "TRIGGER:-PT1H",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{_ics_escape('Sắp tới giờ sự kiện')}",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(_ics_fold(dong) for dong in ds_dong) + "\r\n"


# ---------------------------------------------------------------------------
# F8.2 - GIẤY CHỨNG NHẬN THAM GIA (SEC-07: Khoá ký CERT_SIGNING_KEY độc lập)
# ---------------------------------------------------------------------------
def _cert_signer() -> signing.Signer:
    khoa = getattr(settings, "CERT_SIGNING_KEY", "") or settings.SECRET_KEY
    return signing.Signer(key=khoa, salt="kmg-certificate")


def cert_token(ticket: Ticket) -> str:
    return _cert_signer().sign(ticket.code).split(":", 1)[1]   # chỉ lấy phần chữ ký


def verify_cert_token(code: str, token: str) -> bool:
    try:
        _cert_signer().unsign(f"{code}:{token}")
        return True
    except signing.BadSignature:
        return False


def certificate_ticket(user: User, event: Event) -> Ticket | None:
    """
    Điều kiện cấp: sự kiện đã DONE và user có ít nhất 1 vé CHECKED_IN.
    Dùng vé check-in SỚM NHẤT để mã chứng nhận luôn cố định.
    """
    if event.status != EventStatus.DONE:
        return None
    return (Ticket.objects.filter(user=user, event=event,
                                  status=TicketStatus.CHECKED_IN)
            .order_by("checked_in_at", "id").first())


def verify_certificate(code: str, token: str) -> Ticket | None:
    """Trả vé nếu chứng nhận hợp lệ, ngược lại None (không phân biệt lý do)."""
    code = (code or "").upper()
    if not verify_cert_token(code, token):
        return None
    ve = (Ticket.objects.select_related("user", "event")
          .filter(code=code, status=TicketStatus.CHECKED_IN,
                  event__status=EventStatus.DONE).first())
    return ve


def mask_mssv(mssv: str) -> str:
    """Trang xác thực công khai: giữ 4 ký tự đầu và 2 cuối, giữa là '*'."""
    if not mssv:
        return ""
    if len(mssv) <= 6:
        return mssv[:2] + "*" * (len(mssv) - 2)
    return mssv[:4] + "*" * (len(mssv) - 6) + mssv[-2:]


# ---------------------------------------------------------------------------
# NGÂN SÁCH SỰ KIỆN
# ---------------------------------------------------------------------------
def budget_summary(event: Event) -> dict:
    """
    Thu chi của một sự kiện từ vé, khoản chi BTC và sổ quỹ, mỗi khoản tính đúng một lần.

    - Thu vé: vé đã thu tiền; vé đã huỷ chỉ còn tính khi yêu cầu hoàn bị từ chối.
    - Sổ quỹ: chỉ phiếu đã duyệt. Bỏ phiếu kết chuyển doanh thu vé (đã tính ở vé) và phiếu
      chi kết chuyển từ khoản chi BTC (đã tính ở khoản chi).
    """
    from finance.models import (AdjustmentDirection, FinancialTransaction,
                                TransactionStatus, TransactionType)
    from organizing.models import ExpenseCategory
    from registrations.models import RefundStatus

    tien_ve = event.tickets.aggregate(
        paid=Sum("price", filter=Q(status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN]),
                 default=0),
        kept=Sum("price", filter=Q(status=TicketStatus.CANCELLED,
                                   refund__status=RefundStatus.REJECTED), default=0),
        pending=Sum("price", filter=Q(status=TicketStatus.PENDING), default=0),
    )
    hoan_tien_cho = event.refunds.exclude(
        status__in=[RefundStatus.DONE, RefundStatus.REJECTED]).aggregate(
        v=Sum("amount", default=0))["v"]

    so_cai = FinancialTransaction.objects.filter(
        club_event__event=event, status=TransactionStatus.CONFIRMED)
    ghi_cong = Q(tx_type=TransactionType.INCOME) | Q(
        tx_type=TransactionType.ADJUSTMENT, adjustment_direction=AdjustmentDirection.CREDIT)
    bo_qua = (Q(category__code="THU-VE-CLB") | Q(adjusted_from__category__code="THU-VE-CLB")
              | Q(legacy_expense__isnull=False))
    tong_so_cai = so_cai.exclude(pk__in=so_cai.filter(bo_qua).values("pk")).aggregate(
        income=Sum("amount", filter=ghi_cong, default=0),
        spent=Sum("amount", filter=~ghi_cong, default=0))

    ds_dong_du_lieu = (event.expenses.values("category")
                       .annotate(total=Sum("amount"), count=Count("id")).order_by("-total"))
    ds_nhan = dict(ExpenseCategory.choices)
    theo_hang_muc = [{"label": ds_nhan.get(r["category"], r["category"]),
                      "total": r["total"], "count": r["count"]} for r in ds_dong_du_lieu]
    if tong_so_cai["spent"]:
        theo_hang_muc.append({"label": "Phiếu chi sổ quỹ", "total": tong_so_cai["spent"],
                              "count": so_cai.exclude(pk__in=so_cai.filter(bo_qua | ghi_cong).values("pk")).count()})
        theo_hang_muc.sort(key=lambda r: -r["total"])
    thu_tu_ve = tien_ve["paid"] + tien_ve["kept"]
    khoan_thu = thu_tu_ve + tong_so_cai["income"]
    da_chi = sum(r["total"] for r in theo_hang_muc)
    return {
        "income": khoan_thu,
        "ticket_income": thu_tu_ve,
        "other_income": tong_so_cai["income"],
        "pending_income": tien_ve["pending"],
        "refund_pending": hoan_tien_cho,
        "spent": da_chi,
        "balance": khoan_thu - da_chi,
        "balance_abs": abs(khoan_thu - da_chi),
        "budget": event.budget,
        "budget_left": event.budget - da_chi if event.budget else None,
        # Làm tròn xuống: 99,5% không được hiện thành "100%" khi chưa tiêu hết
        "budget_percent": da_chi * 100 // event.budget if event.budget else None,
        "by_category": theo_hang_muc,
    }


# ---------------------------------------------------------------------------
# LỊCH SỰ KIỆN THEO THÁNG
# ---------------------------------------------------------------------------
def events_for_calendar(user, year: int, month: int):
    """Sự kiện có ngày diễn ra trong tháng, ẩn bản nháp với người thường."""
    # Lọc theo KHOẢNG thời gian tính sẵn, không dùng starts_at__year/__month:
    # trên MySQL, lookup theo ngày khi USE_TZ=True cần bảng múi giờ của MySQL
    # (mysql_tzinfo_to_sql); máy chưa nạp thì truy vấn trả rỗng, lịch trống trơn.
    tz = timezone.get_current_timezone()
    bat_dau = datetime(year, month, 1, tzinfo=tz)
    ket_thuc = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=tz)
    qs = Event.objects.filter(starts_at__gte=bat_dau, starts_at__lt=ket_thuc)
    if not can_view_internal_events(user):
        qs = qs.filter(visibility=EventVisibility.PUBLIC)
    if not (user.is_authenticated and user.is_staff_btc):
        qs = qs.exclude(status=EventStatus.DRAFT)
    return qs.order_by("starts_at")


def upcoming_for_user(user, limit=3, *, internal=None):
    """Sự kiện sắp tới mà user đang giữ vé còn hiệu lực - cho khối 'Sắp tới'."""
    if not user.is_authenticated:
        return []
    ds_su_kien = Event.objects.all()
    if not (can_view_internal_events(user) if internal is None else internal):
        ds_su_kien = ds_su_kien.filter(visibility=EventVisibility.PUBLIC)
    return list(Event.in_period(ds_su_kien, "upcoming", timezone.now()).filter(
        tickets__user=user,
        tickets__status__in=[TicketStatus.CONFIRMED, TicketStatus.PENDING],
    ).annotate(
        my_count=Count("tickets", filter=Q(tickets__user=user))
    ).distinct().order_by("starts_at")[:limit])
