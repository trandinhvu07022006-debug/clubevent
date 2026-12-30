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

    da_vao_cua = Ticket.objects.filter(
        user=user, event=event, status=TicketStatus.CHECKED_IN).exists()
    if not da_vao_cua:
        return False, "Chỉ người đã check-in sự kiện mới được gửi đánh giá."

    so_ngay = settings.FEEDBACK_WINDOW_DAYS
    bay_gio = timezone.now()
    if bay_gio < event.effective_ends_at and event.status != "DONE":
        return False, "Sự kiện chưa kết thúc. Bạn gửi đánh giá sau khi chương trình kết thúc nhé."
    if bay_gio > event.effective_ends_at + timezone.timedelta(days=so_ngay):
        return False, f"Đã quá thời hạn gửi đánh giá ({so_ngay} ngày sau sự kiện)."

    if Feedback.objects.filter(user=user, event=event).exists():
        return False, "Bạn đã gửi đánh giá cho sự kiện này."

    return True, ""


def submit_feedback(user: User, event: Event, rating: int,
                    content: str) -> Feedback:
    """Lưu đánh giá sau khi kiểm tra đủ điều kiện."""
    ok, ly_do = can_submit_feedback(user, event)
    if not ok:
        raise FeedbackError(ly_do)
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
    ds_ve = Ticket.objects.filter(event=event)
    dang_hoat_dong = ds_ve.exclude(status=TicketStatus.CANCELLED)

    # Mọi con số về vé lấy bằng MỘT truy vấn aggregate (trước đây 5 truy vấn)
    t = ds_ve.aggregate(
        sold=Count("id", filter=~Q(status=TicketStatus.CANCELLED)),
        checked_in=Count("id", filter=Q(status=TicketStatus.CHECKED_IN)),
        pending=Count("id", filter=Q(status=TicketStatus.PENDING)),
        cancelled=Count("id", filter=Q(status=TicketStatus.CANCELLED)),
        revenue=Sum("price", filter=Q(status__in=[TicketStatus.CONFIRMED,
                                                  TicketStatus.CHECKED_IN]), default=0),
    )
    da_ban, da_vao_cua, doanh_thu = t["sold"], t["checked_in"], t["revenue"]

    # Số vé theo từng loại
    theo_loai = (dang_hoat_dong.values("ticket_type__name")
                 .annotate(count=Count("id"))
                 .order_by("ticket_type__name"))

    fb = Feedback.objects.filter(event=event).aggregate(
        avg=Avg("rating"), n=Count("id"))

    # Phân bố số sao 1..5, dùng cho biểu đồ. Đếm bằng 1 query rồi đổ vào list
    # 5 phần tử, thay vì chạy 5 query riêng.
    cac_so_luong = dict(Feedback.objects.filter(event=event)
                        .values_list("rating")
                        .annotate(n=Count("id")))
    phan_bo_diem_sao = [cac_so_luong.get(ngoi_sao, 0) for ngoi_sao in range(1, 6)]

    cong_viec = event_progress([event.pk])[event.pk]

    return {
        "sold": da_ban,
        "checked_in": da_vao_cua,
        "checkin_rate": round(da_vao_cua * 100 / da_ban) if da_ban else 0,
        "pending": t["pending"],
        "cancelled": t["cancelled"],
        "revenue": doanh_thu,
        "by_type": list(theo_loai),
        "rating_avg": round(fb["avg"], 1) if fb["avg"] else None,
        "rating_count": fb["n"],
        "rating_distribution": phan_bo_diem_sao,
        "task_total": cong_viec["total"],
        "task_done": cong_viec["done"],
        "task_on_time_rate": _rate(cong_viec["on_time"], cong_viec["timed"]),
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
    ds_id = [e.pk for e in events]

    ve_da_xac_nhan = [TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN]
    thong_ke_ve = {r["event_id"]: r for r in (
        Ticket.objects.filter(event_id__in=ds_id).values("event_id").annotate(
            sold=Count("id", filter=~Q(status=TicketStatus.CANCELLED)),
            checked_in=Count("id", filter=Q(status=TicketStatus.CHECKED_IN)),
            pending=Count("id", filter=Q(status=TicketStatus.PENDING)),
            cancelled=Count("id", filter=Q(status=TicketStatus.CANCELLED)),
            revenue=Sum("price", filter=Q(status__in=ve_da_xac_nhan), default=0),
        ).order_by())}
    thong_ke_diem_sao = {r["event_id"]: r for r in (
        Feedback.objects.filter(event_id__in=ds_id).values("event_id").annotate(
            avg=Avg("rating"), n=Count("id")).order_by())}

    thong_ke_viec = event_progress(ds_id)

    ds_dong_du_lieu = []
    for su_kien in events:
        tk = thong_ke_ve.get(su_kien.pk, {})
        fb = thong_ke_diem_sao.get(su_kien.pk, {})
        ts = thong_ke_viec[su_kien.pk]
        da_ban, da_vao_cua = tk.get("sold", 0), tk.get("checked_in", 0)
        ds_dong_du_lieu.append({
            "event": su_kien,
            "sold": da_ban,
            "checked_in": da_vao_cua,
            "checkin_rate": round(da_vao_cua * 100 / da_ban) if da_ban else 0,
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
    return ds_dong_du_lieu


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
    ds_dong_du_lieu = list(Feedback.objects.filter(event=event).order_by("-created_at").values_list("rating", "content")[:200])
    if not ds_dong_du_lieu:
        return None

    def told(chosen):
        """Mỗi chủ đề một dòng: số người nhắc tới và một câu trích."""
        ds_doan_chu = [van_ban_thuan.strip() for diem_sao, van_ban_thuan in ds_dong_du_lieu if chosen(diem_sao) and van_ban_thuan.strip()]
        ds_dong = []
        for ten, ds_tu, _ in THEMES:
            luot_trung = [van_ban_thuan for van_ban_thuan in ds_doan_chu if any(tu in van_ban_thuan.casefold() for tu in ds_tu)]
            if luot_trung:
                ds_dong.append((len(luot_trung), ten, f"{ten} ({len(luot_trung)}): “{luot_trung[0][:120]}”"))
        if not ds_dong and ds_doan_chu:
            ds_dong = [(1, "", f"“{van_ban_thuan[:120]}”") for van_ban_thuan in ds_doan_chu[:3]]
        return sorted(ds_dong, key=lambda line: -line[0])

    duoc_khen, bi_phe_binh = told(lambda rating: rating >= 4), told(lambda rating: rating <= 3)
    loi_khuyen = {ten: loi_goi_y for ten, _, loi_goi_y in THEMES}
    ds_buoc = [loi_khuyen[ten] for _, ten, _ in bi_phe_binh if ten in loi_khuyen]
    return {
        "positive": "\n".join(dong for *_, dong in duoc_khen), "negative": "\n".join(dong for *_, dong in bi_phe_binh),
        "suggestion": "\n".join(ds_buoc), "feedback_count": len(ds_dong_du_lieu), "generated_at": timezone.now(), "by_rule": True,
    }
