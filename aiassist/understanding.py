"""Đọc câu hỏi thành dữ kiện: khoảng thời gian, Ban và sự kiện được nhắc tới.

Chỉ nhận biết điều người dùng nói. Quyền xem dữ liệu do từng hàm trả lời kiểm tra lại.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from django.utils import timezone

from .router import prepare_query

EVENT_WORDS = r"(?:su kien|show|dem nhac|dem dien|buoi dien|buoi nhac|chuong trinh|concert|event|gig)"
_NUMBERS = {"mot": 1, "hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8,
            "chin": 9, "muoi": 10}
_WEEKDAYS = {"hai": 0, "ba": 1, "tu": 2, "nam": 3, "sau": 4, "bay": 5}
_COUNT = r"(\d{1,2}|" + "|".join(_NUMBERS) + r")"


@dataclass(frozen=True)
class Period:
    start: datetime
    end: datetime
    label: str

    @property
    def is_past(self) -> bool:
        return self.end <= timezone.now()


def _at(day: date, hour: int = 0) -> datetime:
    return timezone.make_aware(datetime.combine(day, time(hour)))


def _days(start: date, count: int, label: str) -> Period:
    return Period(_at(start), _at(start + timedelta(days=count)), label)


def _month(first: date, label: str) -> Period:
    return Period(_at(first), _at((first + timedelta(days=32)).replace(day=1)), label)


def _semester(today: date) -> Period:
    if today.month >= 8:
        start, end = date(today.year, 8, 1), date(today.year + 1, 2, 1)
    elif today.month == 1:
        start, end = date(today.year - 1, 8, 1), date(today.year, 2, 1)
    else:
        start, end = date(today.year, 2, 1), date(today.year, 8, 1)
    return Period(_at(start), _at(end), "học kỳ này")


def parse_period(question: str, text: str | None = None, today: date | None = None) -> Period | None:
    """Hiểu cách nói thời gian trong câu hỏi (hôm nay, tuần sau, tháng 9, học kỳ này) thành khoảng ngày cụ thể."""
    text = prepare_query(question) if text is None else text
    today = today or timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    first = today.replace(day=1)

    def has(pattern):
        return re.search(rf"\b(?:{pattern})\b", text)

    if match := re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?!/?\d)", question or ""):
        day, month, year = match.groups()
        try:
            value = date(int(year or today.year), int(month), int(day))
        except ValueError:
            value = None
        if value:
            if not year and (today - value).days > 180:
                value = value.replace(year=today.year + 1)
            return _days(value, 1, f"ngày {value:%d/%m/%Y}")
    if match := has(rf"{_COUNT} (ngay|tuan) (?:toi|nua|sap toi|tiep theo)"):
        count = _NUMBERS.get(match[1]) or int(match[1])
        length = count * (7 if match[2] == "tuan" else 1)
        now = timezone.now()
        unit = "tuần" if match[2] == "tuan" else "ngày"
        return Period(now, now + timedelta(days=length), f"{count} {unit} tới")
    if match := has(rf"{_COUNT} (ngay|tuan) (?:qua|vua qua|truoc|gan day)"):
        count = _NUMBERS.get(match[1]) or int(match[1])
        length = count * (7 if match[2] == "tuan" else 1)
        now = timezone.now()
        unit = "tuần" if match[2] == "tuan" else "ngày"
        return Period(now - timedelta(days=length), now, f"{count} {unit} qua")

    for words, start, end, label in (
        ("sang nay", 0, 12, "sáng nay"), ("trua nay", 10, 14, "trưa nay"),
        ("chieu nay", 12, 18, "chiều nay"), ("toi nay|dem nay", 18, 24, "tối nay"),
    ):
        if has(words):
            return Period(_at(today, start), _at(today) + timedelta(hours=end), label)
    if has("hom nay|trong ngay"):
        return _days(today, 1, "hôm nay")
    if has("ngay kia|mot nay"):
        return _days(today + timedelta(days=2), 1, "ngày kia")
    if has("hom qua|toi qua"):
        return _days(today - timedelta(days=1), 1, "hôm qua")
    # "mai" không dấu cũng là "mãi": chỉ hiểu là ngày mai khi đứng ở vị trí chỉ thời gian.
    written = unicodedata.normalize("NFC", (question or "").lower())
    if has("ngay mai|sang mai|chieu mai|toi mai") or (
            "mãi" not in written and re.search(r"^mai (?!khong )|\bmai$", text)):
        for words, start, end, label in (
            ("sang mai", 0, 12, "sáng mai"), ("chieu mai", 12, 18, "chiều mai"), ("toi mai", 18, 24, "tối mai"),
        ):
            if has(words):
                day = _at(today + timedelta(days=1))
                return Period(day + timedelta(hours=start), day + timedelta(hours=end), label)
        return _days(today + timedelta(days=1), 1, "ngày mai")
    if has("cuoi tuan sau|cuoi tuan toi"):
        return _days(monday + timedelta(days=12), 2, "cuối tuần sau")
    if has("cuoi tuan"):
        return _days(monday + timedelta(days=5), 2, "cuối tuần này")
    if has("tuan sau|tuan toi"):
        return _days(monday + timedelta(days=7), 7, "tuần sau")
    if has("tuan truoc|tuan roi|tuan vua roi|tuan qua"):
        return _days(monday - timedelta(days=7), 7, "tuần trước")
    if has("tuan nay|trong tuan"):
        return _days(monday, 7, "tuần này")
    if has("thang truoc|thang vua roi|thang qua|thang roi"):
        return _month((first - timedelta(days=1)).replace(day=1), "tháng trước")
    if has("thang sau|thang toi"):
        return _month((first + timedelta(days=32)).replace(day=1), "tháng sau")
    if has("thang nay|trong thang"):
        return _month(first, "tháng này")
    if has("hoc ky nay|ky nay|hoc ky|trong ky"):
        return _semester(today)
    if has("nam nay|dau nam"):
        return Period(_at(date(today.year, 1, 1)), _at(date(today.year + 1, 1, 1)), "năm nay")
    if has("chu nhat"):
        return _days(monday + timedelta(days=6), 1, "Chủ nhật")
    if match := has(r"thu (hai|ba|tu|nam|sau|bay|[2-7])"):
        index = _WEEKDAYS[match[1]] if match[1] in _WEEKDAYS else int(match[1]) - 2
        day = monday + timedelta(days=index)
        day += timedelta(days=7) if day < today else timedelta()
        return _days(day, 1, f"{('Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy')[index]} {day:%d/%m}")
    return None


def _department_names(department) -> list[str]:
    name = re.sub(r"^ban\s+", "", prepare_query(department.name))
    parts = re.split(r"\s*(?:[·&,/+\-–]|\bvà\b)\s*", re.sub(r"(?i)^ban\s+", "", department.name))
    short = " ".join(name.split()[:2]) if len(name.split()) > 2 else ""  # "Ban Truyền thông sự kiện" -> "Ban Truyền thông"
    return [name, *([short] if short else []), *(prepare_query(p) for p in parts if len(p.split()) >= 2)]


def find_department(text: str):
    """Ban chính thức được gọi tên trong câu ("Ban Kỹ thuật"), không đoán khi nhiều Ban khớp."""
    from organization.models import Department

    if not re.search(r"\bban\b", text):
        return None
    found = [d for d in Department.objects.filter(is_active=True, is_demo=False)
             if any(re.search(rf"\bban {re.escape(n)}\b", text) for n in _department_names(d) if n)]
    return found[0] if len(found) == 1 else None


def visible_events(user):
    from events.models import Event, EventStatus, EventVisibility, can_view_internal_events

    events = Event.objects.exclude(status__in=(EventStatus.DRAFT, EventStatus.CANCELLED))
    return events if can_view_internal_events(user) else events.filter(visibility=EventVisibility.PUBLIC)


def find_event(text: str, user, queryset=None, *, by_name=False):
    """Sự kiện được gọi bằng tên, hoặc "vừa rồi" / "sắp tới". Chỉ tìm trong phạm vi được xem."""
    events = visible_events(user) if queryset is None else queryset
    words = set(text.split())
    best, score = None, 0
    for event in events.order_by("-starts_at")[:200]:
        name = prepare_query(event.name)
        if len(name.split()) >= 2 and re.search(rf"\b{re.escape(name)}\b", text):
            return event
        tokens = {t for t in name.split() if len(t) > 2 and t not in _COMMON_EVENT_TOKENS}
        hits = len(tokens & words)
        if hits >= 2 and hits * 3 >= len(tokens) * 2 and hits > score:
            best, score = event, hits
    if best or by_name:
        return best
    now = timezone.now()
    if re.search(r"\b(?:vua roi|vua qua|gan nhat|gan day|hom truoc|vua xong)\b", text):
        return events.filter(starts_at__lt=now).order_by("-starts_at").first()
    if re.search(r"\b(?:sap toi|toi nay|sap dien ra|ke tiep|tiep theo|nay)\b", text) or re.search(
            rf"\b{EVENT_WORDS} toi\b", text):
        return events.filter(starts_at__gte=now - timedelta(hours=8)).order_by("starts_at").first()
    return None


_COMMON_EVENT_TOKENS = frozenset(
    "kmg clb dem nhac show su kien chuong trinh buoi workshop acoustic guitar cho cua ban moi".split())


@dataclass(frozen=True)
class Query:
    raw: str
    text: str
    period: Period | None = None
    topic: str = ""

    @property
    def overdue(self) -> bool:
        return bool(re.search(r"\b(?:qua han|tre han|bi tre|dang tre|viec tre|tre bao nhieu|tre nhung|cham han)\b", self.text))


def understand(question: str) -> Query:
    text = prepare_query(question)
    return Query(question or "", text, parse_period(question, text))
