"""Service cho M6 - Phản hồi & thống kê."""
from __future__ import annotations

from typing import TYPE_CHECKING

from django.conf import settings
from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from operations.worklist import event_progress
from registrations.models import Ticket, TicketStatus

from .models import Feedback

if TYPE_CHECKING:
    from accounts.models import User
    from events.models import Event


class FeedbackError(Exception):
    """Lỗi nghiệp vụ khi gửi phản hồi."""


def can_submit_feedback(user: User, event: Event) -> tuple[bool, str]:
    """
    F6.1 - Điều kiện gửi đánh giá:
      1. Đã check-in sự kiện này (không dự thì không đánh giá).
      2. Trong vòng 7 ngày sau sự kiện.
      3. Chưa từng gửi.

    Trả về (được_gửi: bool, lý_do_nếu_không: str).
    """
    if not user.is_authenticated:
        return False, "Bạn cần đăng nhập."

    checked_in = Ticket.objects.filter(
        user=user, event=event, status=TicketStatus.CHECKED_IN).exists()
    if not checked_in:
        return False, "Chỉ người đã check-in sự kiện mới được gửi đánh giá."

    days = settings.FEEDBACK_WINDOW_DAYS
    now = timezone.now()
    if now < event.effective_ends_at and event.status != "DONE":
        return False, "Sự kiện chưa kết thúc. Bạn gửi đánh giá sau khi chương trình kết thúc nhé."
    if now > event.effective_ends_at + timezone.timedelta(days=days):
        return False, f"Đã quá thời hạn gửi đánh giá ({days} ngày sau sự kiện)."

    if Feedback.objects.filter(user=user, event=event).exists():
        return False, "Bạn đã gửi đánh giá cho sự kiện này."

    return True, ""


def submit_feedback(user: User, event: Event, rating: int,
                    content: str) -> Feedback:
    """Lưu đánh giá sau khi kiểm tra đủ điều kiện."""
    ok, reason = can_submit_feedback(user, event)
    if not ok:
        raise FeedbackError(reason)
    return Feedback.objects.create(event=event, user=user,
                                   rating=rating, content=content)


def _rate(part, whole) -> int:
    return round(part * 100 / whole) if whole else 0


def event_statistics(event: Event) -> dict:
    """
    F6.3 - Thống kê một sự kiện.

    Dùng aggregate của CSDL thay vì đếm bằng Python để không phải tải hết
    dữ liệu lên bộ nhớ (vấn đề N+1 query).
    """
    tickets = Ticket.objects.filter(event=event)
    active = tickets.exclude(status=TicketStatus.CANCELLED)

    # Mọi con số về vé lấy bằng MỘT truy vấn aggregate (trước đây 5 truy vấn)
    t = tickets.aggregate(
        sold=Count("id", filter=~Q(status=TicketStatus.CANCELLED)),
        checked_in=Count("id", filter=Q(status=TicketStatus.CHECKED_IN)),
        pending=Count("id", filter=Q(status=TicketStatus.PENDING)),
        cancelled=Count("id", filter=Q(status=TicketStatus.CANCELLED)),
        revenue=Sum("price", filter=Q(status__in=[TicketStatus.CONFIRMED,
                                                  TicketStatus.CHECKED_IN]), default=0),
    )
    sold, checked_in, revenue = t["sold"], t["checked_in"], t["revenue"]

    # Số vé theo từng loại
    by_type = (active.values("ticket_type__name")
               .annotate(count=Count("id"))
               .order_by("ticket_type__name"))

    fb = Feedback.objects.filter(event=event).aggregate(
        avg=Avg("rating"), n=Count("id"))

    # Phân bố số sao 1..5, dùng cho biểu đồ. Đếm bằng 1 query rồi đổ vào list
    # 5 phần tử, thay vì chạy 5 query riêng.
    counts = dict(Feedback.objects.filter(event=event)
                  .values_list("rating")
                  .annotate(n=Count("id")))
    rating_distribution = [counts.get(star, 0) for star in range(1, 6)]

    work = event_progress([event.pk])[event.pk]

    return {
        "sold": sold,
        "checked_in": checked_in,
        "checkin_rate": round(checked_in * 100 / sold) if sold else 0,
        "pending": t["pending"],
        "cancelled": t["cancelled"],
        "revenue": revenue,
        "by_type": list(by_type),
        "rating_avg": round(fb["avg"], 1) if fb["avg"] else None,
        "rating_count": fb["n"],
        "rating_distribution": rating_distribution,
        "task_total": work["total"],
        "task_done": work["done"],
        "task_on_time_rate": _rate(work["on_time"], work["timed"]),
    }


def semester_overview(events=None) -> list[dict]:
    """
    F6.4 - So sánh các sự kiện: số người tham gia và điểm đánh giá.

    Không gọi event_statistics() cho từng sự kiện (N+1 query). Mỗi bảng (vé,
    phản hồi, công việc) được gom nhóm theo sự kiện bằng MỘT truy vấn riêng:
    số truy vấn cố định dù có bao nhiêu sự kiện.

    KHÔNG gộp cả 3 bảng vào một annotate(): JOIN nhiều bảng một-nhiều cùng lúc
    sẽ nhân dòng, ví dụ 30 vé × 8 phản hồi × 6 công việc làm Count("tickets")
    ra 1440 và doanh thu bị nhân 48 lần.
    """
    from events.models import Event, EventStatus

    events = list((Event.objects.all() if events is None else events).exclude(status=EventStatus.DRAFT).order_by("starts_at"))
    ids = [e.pk for e in events]

    paid = [TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN]
    ticket_stats = {r["event_id"]: r for r in (
        Ticket.objects.filter(event_id__in=ids).values("event_id").annotate(
            sold=Count("id", filter=~Q(status=TicketStatus.CANCELLED)),
            checked_in=Count("id", filter=Q(status=TicketStatus.CHECKED_IN)),
            pending=Count("id", filter=Q(status=TicketStatus.PENDING)),
            cancelled=Count("id", filter=Q(status=TicketStatus.CANCELLED)),
            revenue=Sum("price", filter=Q(status__in=paid), default=0),
        ).order_by())}
    rating_stats = {r["event_id"]: r for r in (
        Feedback.objects.filter(event_id__in=ids).values("event_id").annotate(
            avg=Avg("rating"), n=Count("id")).order_by())}

    task_stats = event_progress(ids)

    rows = []
    for event in events:
        tk = ticket_stats.get(event.pk, {})
        fb = rating_stats.get(event.pk, {})
        ts = task_stats[event.pk]
        sold, checked_in = tk.get("sold", 0), tk.get("checked_in", 0)
        rows.append({
            "event": event,
            "sold": sold,
            "checked_in": checked_in,
            "checkin_rate": round(checked_in * 100 / sold) if sold else 0,
            "pending": tk.get("pending", 0),
            "cancelled": tk.get("cancelled", 0),
            "revenue": tk.get("revenue", 0),
            "by_type": [],  # không cần chi tiết loại vé ở trang so sánh tổng
            "rating_avg": round(fb["avg"], 1) if fb.get("avg") else None,
            "rating_count": fb.get("n", 0),
            "rating_distribution": [],
            "task_total": ts["total"],
            "task_done": ts["done"],
            "task_on_time_rate": _rate(ts["on_time"], ts["timed"]),
        })
    return rows


# Chủ đề hay gặp trong góp ý sau đêm nhạc: tên, từ khoá, việc nên làm.
THEMES = (
    ("Âm thanh", ("âm thanh", "loa", "micro", "mic ", "rè", "vọng"), "Thử loa và micro sớm hơn, giữ một buổi tổng duyệt đủ thiết bị."),
    ("Tiết mục", ("tiết mục", "bài hát", "biểu diễn", "ca sĩ", "ban nhạc", "tiết tấu"), "Rà lại thứ tự và thời lượng tiết mục."),
    ("Thời gian", ("muộn", "trễ", "đúng giờ", "thời gian", "kéo dài", "bắt đầu"), "Mở cửa sớm và giữ đúng giờ bắt đầu."),
    ("Chỗ ngồi", ("chỗ", "ghế", "đông", "chật", "nóng", "hội trường"), "Tính lại số ghế và lối đi theo số vé bán."),
    ("Đón tiếp, vào cửa", ("check-in", "vào cửa", "xếp hàng", "đón", "thân thiện", "nhiệt tình"), "Thêm người soát vé vào giờ cao điểm."),
    ("Ánh sáng, sân khấu", ("ánh sáng", "đèn", "sân khấu", "trang trí"), "Chạy thử ánh sáng cùng tiết mục trước giờ diễn."),
)


def digest_feedback(event) -> dict | None:
    """Tổng hợp phản hồi theo số sao và chủ đề, dùng khi không có dịch vụ AI. Không nêu tên người gửi."""
    rows = list(Feedback.objects.filter(event=event).order_by("-created_at").values_list("rating", "content")[:200])
    if not rows:
        return None

    def told(chosen):
        """Mỗi chủ đề một dòng: số người nhắc tới và một câu trích."""
        texts = [text.strip() for rating, text in rows if chosen(rating) and text.strip()]
        lines = []
        for name, words, _ in THEMES:
            hits = [text for text in texts if any(word in text.casefold() for word in words)]
            if hits:
                lines.append((len(hits), name, f"{name} ({len(hits)}): “{hits[0][:120]}”"))
        if not lines and texts:
            lines = [(1, "", f"“{text[:120]}”") for text in texts[:3]]
        return sorted(lines, key=lambda line: -line[0])

    praised, criticised = told(lambda rating: rating >= 4), told(lambda rating: rating <= 3)
    advice = {name: step for name, _, step in THEMES}
    steps = [advice[name] for _, name, _ in criticised if name in advice]
    return {
        "positive": "\n".join(line for *_, line in praised), "negative": "\n".join(line for *_, line in criticised),
        "suggestion": "\n".join(steps), "feedback_count": len(rows), "generated_at": timezone.now(), "by_rule": True,
    }
