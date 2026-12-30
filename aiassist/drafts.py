"""Bản nháp theo khuôn, điền sẵn dữ kiện có thật. Người dùng kiểm tra rồi mới dùng."""
from __future__ import annotations

import re

from django.urls import reverse
from django.utils import timezone

from .understanding import EVENT_WORDS, Query, find_event, visible_events

_KINDS = (
    ("marketing", r"quang ba|truyen thong cho|bai dang|bai viet|caption|gioi thieu su kien"),
    ("mc", r"kich ban|dan chuong trinh|\bmc\b"),
    ("invite", r"thu moi|email moi|moi khach"),
    ("handover", r"ban giao|nhiem ky"),
    ("finance", r"bao cao (?:thu chi|tai chinh|quy)"),
    ("training", r"dao tao|lo trinh|giao an"),
    ("notice", r"thong bao"),
    ("report", r"bao cao|tong ket"),
    ("checklist", r"checklist|chuan bi|viec can lam"),
    ("plan", r"ke hoach"),
)
_STEPS = {
    "mc": ("Mở đầu: chào khán giả, giới thiệu KMG và chủ đề", "Mỗi tiết mục: tên bài, người biểu diễn, một câu dẫn",
           "Câu dự phòng khi đổi nhạc cụ hoặc có sự cố", "Kết: cảm ơn, nhắc gửi đánh giá, thông báo sự kiện sau"),
    "invite": ("Người nhận và lý do mời", "Tên chương trình, ngày giờ, địa điểm", "Phần việc đề nghị và thời lượng",
               "Hỗ trợ từ CLB và hạn phản hồi", "Người liên hệ"),
    "handover": ("Chức vụ, thời gian giữ nhiệm vụ", "Việc đã xong và việc đang mở", "Tài liệu, tài khoản, thiết bị bàn giao",
                 "Quỹ và phiếu chưa duyệt", "Rủi ro và đề nghị cho người nhận"),
    "finance": ("Kỳ báo cáo và số dư đầu kỳ", "Tổng thu, tổng chi theo danh mục", "Khoản chờ duyệt và chờ hoàn",
                "Chênh lệch so với dự toán, lý do", "Số dư cuối kỳ, chứng từ kèm theo"),
    "training": ("Tuần 1: kiểm tra đầu vào, làm quen nhịp và tư thế", "Tuần 2: kỹ năng nền, bài tập 15 phút mỗi ngày",
                 "Tuần 3: ghép nhóm nhỏ, nhận góp ý", "Tuần 4: trình bày một bài và đánh giá theo tiêu chí"),
    "notice": ("Nội dung chính trong một câu", "Đối tượng, thời gian, địa điểm", "Việc người nhận cần làm và hạn",
               "Người liên hệ"),
    "report": ("Mục tiêu đầu kỳ", "Kết quả kèm số liệu", "Việc chưa đạt và nguyên nhân", "Bài học, việc tiếp theo và người phụ trách"),
}
_COUNTDOWN = (
    (14, "chốt mục tiêu, ngân sách, địa điểm và trưởng ban tổ chức"),
    (10, "mở vé, đăng bài, chốt danh sách tiết mục"),
    (7, "kiểm tra âm thanh, ánh sáng và thiết bị dự phòng"),
    (5, "phân công check-in, hậu đài, MC, hỗ trợ khách"),
    (3, "tổng duyệt, chốt thứ tự tiết mục"),
    (1, "nhắc khách, sạc thiết bị quét vé, in danh sách dự phòng"),
    (0, "soundcheck, mở check-in, ghi nhận sự cố"),
)
_TITLES = {"mc": "Khung kịch bản MC", "invite": "Khung thư mời", "handover": "Khung báo cáo bàn giao",
           "finance": "Khung báo cáo thu chi", "training": "Khung lộ trình bốn tuần", "notice": "Khung thông báo",
           "report": "Khung báo cáo tổng kết"}


def _marketing(event):
    start = timezone.localtime(event.starts_at)
    prices = sorted({t.price for t in event.ticket_types.all()})
    price = "" if not prices else (" Vào cửa miễn phí." if prices == [0] else
                                   f" Vé từ {prices[0]:,}đ.".replace(",", "."))
    return (f"Bản nháp bài đăng\n{event.name}\n"
            f"{start:%H:%M} ngày {start:%d/%m/%Y} tại {event.location}.{price}\n"
            f"[Thêm một câu về điểm đáng chờ nhất của chương trình]\n"
            "Đặt vé trên trang Sự kiện của KMG.")


def draft_reply(query: Query, user) -> dict:
    """Soạn sẵn khung kế hoạch, danh sách việc hoặc bài truyền thông bằng luật có sẵn, để người dùng sửa trước khi gửi."""
    kind = next((name for name, pattern in _KINDS if re.search(pattern, query.text)), "plan")
    links = []
    event = find_event(query.text, user) or (
        visible_events(user).filter(starts_at__gte=timezone.now()).order_by("starts_at").first()
        if kind == "marketing" or re.search(rf"\b{EVENT_WORDS}\b", query.text) else None)
    if event:
        links = [{"label": event.name, "url": reverse("events:detail", args=[event.pk])}]
    if kind == "marketing" and event:
        text = _marketing(event)
    elif kind in {"checklist", "plan", "marketing"}:
        limit = re.search(r"\b(\d{1,2}) ngay\b", query.text)
        limit = int(limit[1]) if limit else 14
        guests = re.search(r"\b(\d{2,4}) (?:nguoi|khach)\b", query.text)
        text = "Bản nháp kế hoạch" + (f" cho khoảng {guests[1]} khách" if guests else "") + "\n" + "\n".join(
            f"• {'Ngày diễn' if not day else f'Trước {day} ngày'}: {work}" for day, work in _COUNTDOWN if day <= limit)
        if limit < 14:
            text += "\nThời gian gấp nên cần chốt ngay địa điểm, ngân sách và người chịu trách nhiệm chính."
    else:
        text = f"{_TITLES[kind]}\n" + "\n".join(f"{i}. {step}" for i, step in enumerate(_STEPS[kind], 1))
    return {"intent": "draft", "source": "rules", "links": links, "meta": {"classification": "INTERNAL"},
            "text": text + "\nĐây là khung để bạn điền và kiểm tra trước khi gửi."}
