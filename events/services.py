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
    reason = event.status_block_reason(new_status)
    if not reason and new_status == EventStatus.OPEN and needs_approval(user, event):
        reason = "Hãy gửi Ban Chủ nhiệm duyệt sự kiện trước khi mở đăng ký."
    if reason:
        raise EventError(reason)
    if new_status == EventStatus.CANCELLED:
        cancel_event(user, event)
        return event
    old = event.get_status_display()
    event.status = new_status
    event.save(update_fields=["status"])
    AuditLog.write(user, "Đổi trạng thái sự kiện", event.name,
                   f"{old} -> {event.get_status_display()}")
    return event


@transaction.atomic
def save_ticket_type(actor, pk: int, *, name: str, price: int, quota: int) -> int:
    """Lưu loại vé rồi cấp chỗ mới cho người đang chờ. Trả về số người được cấp vé."""
    from registrations.services import promote_from_waitlist

    ticket_type = (TicketType.objects.select_for_update(of=("self",))
                   .select_related("event").get(pk=pk))
    if quota < ticket_type.sold:
        raise EventError(f"Đã có {ticket_type.sold} vé được giữ, số lượng không được nhỏ hơn.")
    old = f"{ticket_type.price}đ x {ticket_type.quota}"
    ticket_type.name, ticket_type.price, ticket_type.quota = name, price, quota
    ticket_type.save(update_fields=["name", "price", "quota"])
    AuditLog.write(actor, "Sửa loại vé", f"{ticket_type.event.name} - {name}",
                   f"{old} -> {price}đ x {quota}")
    return len(promote_from_waitlist(ticket_type))


def assign_event_staff(actor, event: Event, user, duty: str) -> EventStaff:
    row, created = EventStaff.objects.get_or_create(
        event=event, user=user, duty=duty, defaults={"assigned_by": actor})
    if created:
        AuditLog.write(actor, "Phân công sự kiện", event.name,
                       f"{user} - {row.get_duty_display()}")
        notify_on_commit(
            user, NotificationKind.TASK_ASSIGNED, f"Bạn được phân công: {event.name}",
            f"Nhiệm vụ: {row.get_duty_display()}.", url=event.get_absolute_url())
    return row


def remove_event_staff(actor, row: EventStaff) -> None:
    AuditLog.write(actor, "Thu hồi phân công sự kiện", row.event.name,
                   f"{row.user} - {row.get_duty_display()}")
    row.delete()


def advance_event_statuses() -> int:
    """Tự đóng đăng ký khi quá hạn và đánh dấu đã diễn ra khi sự kiện kết thúc."""
    now = timezone.now()
    changed = 0
    for event in Event.objects.filter(
            status__in=[EventStatus.OPEN, EventStatus.CLOSED]).filter(
            Q(register_deadline__lte=now) | Q(starts_at__lte=now)):
        if event.effective_ends_at <= now:
            target = EventStatus.DONE
        elif event.status == EventStatus.OPEN and event.register_deadline <= now:
            target = EventStatus.CLOSED
        else:
            continue
        try:
            change_event_status(None, event, target)
            changed += 1
        except EventError:
            continue
    return changed


# ---------------------------------------------------------------------------
# B1 - HUỶ SỰ KIỆN
# ---------------------------------------------------------------------------
@transaction.atomic
def cancel_event(user: User, event: Event):
    """Huỷ sự kiện, huỷ vé, huỷ danh sách chờ và báo cho người bị ảnh hưởng."""
    # 1. LẤY DANH SÁCH NGƯỜI BỊ ẢNH HƯỞNG TRƯỚC - sau .update() là mất thông tin
    active = event.tickets.exclude(status=TicketStatus.CANCELLED)
    affected_user_ids = set(active.values_list("user_id", flat=True))
    # Người có vé có phí đã xác nhận -> nhắc chuyện hoàn tiền
    refund_user_ids = set(active.filter(
        price__gt=0, status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN],
    ).values_list("user_id", flat=True))
    waiting = WaitlistEntry.objects.filter(ticket_type__event=event,
                                           status=WaitlistStatus.WAITING)
    waiting_user_ids = set(waiting.values_list("user_id", flat=True))

    # 2. Khoá loại vé trước rồi mới đổi trạng thái, để không ai đặt chen vào lúc đang huỷ
    list(event.ticket_types.select_for_update().order_by("pk"))
    event.status = EventStatus.CANCELLED
    event.save(update_fields=["status"])
    # 3. Mỗi vé đã thu tiền để lại một yêu cầu hoàn, rồi huỷ vé hàng loạt
    from registrations.payments import open_ticket_refund
    for ticket in active.select_related("event", "user").filter(
            price__gt=0, status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN]):
        open_ticket_refund(ticket, RefundReason.EVENT_CANCEL)
    active.update(status=TicketStatus.CANCELLED)
    TicketTransfer.objects.filter(ticket__event=event, status=TransferStatus.PENDING).update(
        status=TransferStatus.CANCELLED, responded_at=timezone.now())
    # 4. Trả sold về 0 cho mọi loại vé của sự kiện (sự kiện đã huỷ, cho số liệu nhất quán)
    event.ticket_types.update(sold=0)
    # 5. Huỷ mọi lượt chờ còn hiệu lực
    waiting.update(status=WaitlistStatus.CANCELLED, resolved_at=timezone.now())
    # 6. AuditLog
    AuditLog.write(user, "Huỷ sự kiện", event.name,
                   f"{len(affected_user_ids)} người giữ vé, "
                   f"{len(refund_user_ids)} người chờ hoàn tiền")

    # 7. Báo MỖI NGƯỜI MỘT LẦN dù họ giữ 4 vé - chạy sau khi commit
    title = f"Sự kiện bị huỷ: {event.name}"
    base = f"Sự kiện {event.name} đã bị huỷ. Thành thật xin lỗi bạn."
    url = event.get_absolute_url()
    groups = [
        (refund_user_ids, base + " Yêu cầu hoàn tiền vé đã được tạo; theo dõi "
                                 "tiến độ trong mục Vé của tôi."),
        (affected_user_ids - refund_user_ids, base),
        (waiting_user_ids - affected_user_ids,
         base + " Lượt chờ của bạn cũng đã được huỷ."),
    ]

    def send():
        for ids, message in groups:
            users = list(User.objects.filter(id__in=ids))
            notify_many(users, kind=NotificationKind.EVENT_CANCELLED,
                        title=title, message=message, url=url,
                        email_template="notice",
                        context={"title": title, "message": message,
                                 "cta_url": url, "cta_label": "Xem sự kiện"})

    transaction.on_commit(send)
    return sorted(affected_user_ids)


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
    now = timezone.now()
    candidates = Event.objects.filter(
        status__in=[EventStatus.OPEN, EventStatus.CLOSED],
        starts_at__gt=now, starts_at__lte=now + timezone.timedelta(hours=24),
        reminder_sent_at__isnull=True,
    ).values_list("pk", flat=True)

    sent = 0
    for pk in list(candidates):
        with transaction.atomic():
            ev = Event.objects.select_for_update().get(pk=pk)
            if ev.reminder_sent_at:
                continue                               # tiến trình khác đã gửi
            ev.reminder_sent_at = now
            ev.save(update_fields=["reminder_sent_at"])
            users = list(User.objects.filter(
                tickets__event=ev, tickets__status=TicketStatus.CONFIRMED,
            ).distinct())
            title = f"Nhắc lịch: {ev.name}"
            when = timezone.localtime(ev.starts_at).strftime("%H:%M %d/%m/%Y")
            message = (f"Sự kiện {ev.name} sẽ diễn ra lúc {when} tại {ev.location}. "
                       f"Nhớ mang mã QR vé để check-in nhé!")
            url = reverse("registrations:my_tickets")
            ctx = {"title": title, "message": message,
                   "details": [("Sự kiện", ev.name), ("Thời gian", when),
                               ("Địa điểm", ev.location)],
                   "cta_url": url, "cta_label": "Mở vé của tôi"}
            transaction.on_commit(
                lambda users=users, title=title, message=message, url=url, ctx=ctx:
                notify_many(users, NotificationKind.EVENT_REMINDER, title, message,
                            url=url, email_template="notice", context=ctx))
            sent += 1
    return sent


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
    out, current, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        # Dòng tiếp theo bắt đầu bằng 1 dấu cách nên chỉ còn 74 byte
        limit = 75 if not out else 74
        if size + n > limit:
            out.append(current)
            current, size = "", 0
        current += ch
        size += n
    out.append(current)
    return "\r\n ".join(out)


def _ics_time(dt) -> str:
    return dt.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def event_ics(event: Event) -> str:
    detail_url = settings.SITE_URL + event.get_absolute_url()
    description = (event.description or "")[:500]
    description = (description + "\n\n" if description else "") + f"Chi tiết: {detail_url}"
    lines = [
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
        f"DESCRIPTION:{_ics_escape(description)}",
        f"URL:{detail_url}",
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
    return "\r\n".join(_ics_fold(line) for line in lines) + "\r\n"


# ---------------------------------------------------------------------------
# F8.2 - GIẤY CHỨNG NHẬN THAM GIA (SEC-07: Khoá ký CERT_SIGNING_KEY độc lập)
# ---------------------------------------------------------------------------
def _cert_signer() -> signing.Signer:
    key = getattr(settings, "CERT_SIGNING_KEY", "") or settings.SECRET_KEY
    return signing.Signer(key=key, salt="kmg-certificate")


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
    ticket = (Ticket.objects.select_related("user", "event")
              .filter(code=code, status=TicketStatus.CHECKED_IN,
                      event__status=EventStatus.DONE).first())
    return ticket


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

    tickets = event.tickets.aggregate(
        paid=Sum("price", filter=Q(status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN]),
                 default=0),
        kept=Sum("price", filter=Q(status=TicketStatus.CANCELLED,
                                   refund__status=RefundStatus.REJECTED), default=0),
        pending=Sum("price", filter=Q(status=TicketStatus.PENDING), default=0),
    )
    refund_pending = event.refunds.exclude(
        status__in=[RefundStatus.DONE, RefundStatus.REJECTED]).aggregate(
        v=Sum("amount", default=0))["v"]

    ledger = FinancialTransaction.objects.filter(
        club_event__event=event, status=TransactionStatus.CONFIRMED)
    credit = Q(tx_type=TransactionType.INCOME) | Q(
        tx_type=TransactionType.ADJUSTMENT, adjustment_direction=AdjustmentDirection.CREDIT)
    skip = (Q(category__code="THU-VE-CLB") | Q(adjusted_from__category__code="THU-VE-CLB")
            | Q(legacy_expense__isnull=False))
    book = ledger.exclude(pk__in=ledger.filter(skip).values("pk")).aggregate(
        income=Sum("amount", filter=credit, default=0),
        spent=Sum("amount", filter=~credit, default=0))

    rows = (event.expenses.values("category")
            .annotate(total=Sum("amount"), count=Count("id")).order_by("-total"))
    labels = dict(ExpenseCategory.choices)
    by_category = [{"label": labels.get(r["category"], r["category"]),
                    "total": r["total"], "count": r["count"]} for r in rows]
    if book["spent"]:
        by_category.append({"label": "Phiếu chi sổ quỹ", "total": book["spent"],
                            "count": ledger.exclude(pk__in=ledger.filter(skip | credit).values("pk")).count()})
        by_category.sort(key=lambda r: -r["total"])
    ticket_income = tickets["paid"] + tickets["kept"]
    income = ticket_income + book["income"]
    spent = sum(r["total"] for r in by_category)
    return {
        "income": income,
        "ticket_income": ticket_income,
        "other_income": book["income"],
        "pending_income": tickets["pending"],
        "refund_pending": refund_pending,
        "spent": spent,
        "balance": income - spent,
        "balance_abs": abs(income - spent),
        "budget": event.budget,
        "budget_left": event.budget - spent if event.budget else None,
        # Làm tròn xuống: 99,5% không được hiện thành "100%" khi chưa tiêu hết
        "budget_percent": spent * 100 // event.budget if event.budget else None,
        "by_category": by_category,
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
    start = datetime(year, month, 1, tzinfo=tz)
    end = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=tz)
    qs = Event.objects.filter(starts_at__gte=start, starts_at__lt=end)
    if not can_view_internal_events(user):
        qs = qs.filter(visibility=EventVisibility.PUBLIC)
    if not (user.is_authenticated and user.is_staff_btc):
        qs = qs.exclude(status=EventStatus.DRAFT)
    return qs.order_by("starts_at")


def upcoming_for_user(user, limit=3, *, internal=None):
    """Sự kiện sắp tới mà user đang giữ vé còn hiệu lực - cho khối 'Sắp tới'."""
    if not user.is_authenticated:
        return []
    events = Event.objects.all()
    if not (can_view_internal_events(user) if internal is None else internal):
        events = events.filter(visibility=EventVisibility.PUBLIC)
    return list(Event.in_period(events, "upcoming", timezone.now()).filter(
        tickets__user=user,
        tickets__status__in=[TicketStatus.CONFIRMED, TicketStatus.PENDING],
    ).annotate(
        my_count=Count("tickets", filter=Q(tickets__user=user))
    ).distinct().order_by("starts_at")[:limit])
