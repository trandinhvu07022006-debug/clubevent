"""Tìm kiếm toàn hệ thống. Mỗi nhóm chỉ đọc dữ liệu mà người tìm đã được phép mở."""
import unicodedata
from dataclasses import dataclass

from django.urls import reverse

LIMIT = 8
MIN_LENGTH = 2


def fold(text: str) -> str:
    """Bỏ dấu và chữ hoa để gõ "ban nhac" vẫn ra "Ban nhạc", giống nhau trên MySQL và SQLite."""
    text = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


@dataclass(frozen=True)
class Hit:
    title: str
    url: str
    meta: str = ""


def _match(words, *texts):
    hay = fold(" ".join(texts))
    return all(word in hay for word in words)


def _functions(user, words, access):
    from .navigation import quick_create, sections

    for section in sections(access):
        for link in section.links:
            if _match(words, link.label, link.keywords, section.label):
                yield Hit(link.label, link.url, section.label if section.label != link.label else "")
    for link in quick_create(access):
        if _match(words, "Tạo", link.label):
            yield Hit(f"Tạo {link.label.lower()}", link.url, "Tạo nhanh")


def _events(user, words, access):
    from django.utils import timezone

    from events.models import Event, EventStatus, EventVisibility, can_view_internal_events

    rows = Event.objects.order_by("-starts_at")
    if not can_view_internal_events(user):
        rows = rows.filter(visibility=EventVisibility.PUBLIC)
    if not user.is_staff_btc:
        rows = rows.exclude(status=EventStatus.DRAFT)
    for e in rows[:400]:
        if _match(words, e.name, e.location):
            yield Hit(e.name, reverse("events:detail", args=[e.pk]),
                      f"{timezone.localtime(e.starts_at):%H:%M %d/%m/%Y}, {e.location}")


def _work(user, words, access):
    from operations.worklist import my_work

    if user.is_club_member:
        for item in my_work(user, include_done=True):
            if _match(words, item.title, item.event_name, item.department_name):
                yield Hit(item.title, item.url, item.status_label)


def _departments(user, words, access):
    from organization.models import Department

    if access.club:
        for d in Department.objects.filter(is_active=True):
            if _match(words, d.name, d.short_description):
                yield Hit(d.name, reverse("organization:department_detail", args=[d.slug]), d.short_description)


def _people(user, words, access):
    """Chỉ tên và Ban, không email, MSSV hay số điện thoại."""
    from organization.models import DepartmentMembership

    if not access.club:
        return
    seen = set()
    for m in DepartmentMembership.objects.filter(
            status="ACTIVE", department__is_active=True, user__is_locked=False).select_related("user", "department"):
        if m.user_id not in seen and _match(words, m.user.public_name):
            seen.add(m.user_id)
            yield Hit(m.user.public_name, reverse("organization:department_detail", args=[m.department.slug]),
                      m.department.name)


def _documents(user, words, access):
    from programs.services import filter_accessible_documents

    if access.club:
        for row in filter_accessible_documents(user):
            doc = row["document"]
            if _match(words, doc.title):
                yield Hit(doc.title, reverse("programs:document_detail", args=[doc.pk]),
                          doc.department.name if doc.department else "Toàn CLB")


GROUPS = (("Chức năng", _functions), ("Sự kiện", _events), ("Công việc của tôi", _work), ("Thành viên", _people),
          ("Ban", _departments), ("Tài liệu", _documents))


def search(user, query: str, access) -> list[tuple[str, list[Hit], int]]:
    words = fold(query).split()
    if len("".join(words)) < MIN_LENGTH:
        return []
    found = [(label, list(finder(user, words, access))) for label, finder in GROUPS]
    return [(label, hits[:LIMIT], len(hits)) for label, hits in found if hits]
