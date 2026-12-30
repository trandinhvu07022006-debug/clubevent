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
    chuoi_tim = fold(" ".join(texts))
    return all(tu in chuoi_tim for tu in words)


def _functions(user, words, access):
    from .navigation import quick_create, sections

    for khu_vuc in sections(access):
        for lien_ket in khu_vuc.links:
            if _match(words, lien_ket.label, lien_ket.keywords, khu_vuc.label):
                yield Hit(lien_ket.label, lien_ket.url, khu_vuc.label if khu_vuc.label != lien_ket.label else "")
    for lien_ket in quick_create(access):
        if _match(words, "Tạo", lien_ket.label):
            yield Hit(f"Tạo {lien_ket.label.lower()}", lien_ket.url, "Tạo nhanh")


def _events(user, words, access):
    """Tìm sự kiện theo từ khóa, bỏ sự kiện nội bộ với người không được xem."""
    from django.utils import timezone

    from events.models import Event, EventStatus, EventVisibility, can_view_internal_events

    ds_dong_du_lieu = Event.objects.order_by("-starts_at")
    if not can_view_internal_events(user):
        ds_dong_du_lieu = ds_dong_du_lieu.filter(visibility=EventVisibility.PUBLIC)
    if not user.is_staff_btc:
        ds_dong_du_lieu = ds_dong_du_lieu.exclude(status=EventStatus.DRAFT)
    for e in ds_dong_du_lieu[:400]:
        if _match(words, e.name, e.location):
            yield Hit(e.name, reverse("events:detail", args=[e.pk]),
                      f"{timezone.localtime(e.starts_at):%H:%M %d/%m/%Y}, {e.location}")


def _work(user, words, access):
    from operations.worklist import my_work

    if user.is_club_member:
        for muc in my_work(user, include_done=True):
            if _match(words, muc.title, muc.event_name, muc.department_name):
                yield Hit(muc.title, muc.url, muc.status_label)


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
    da_gap = set()
    for m in DepartmentMembership.objects.filter(
            status="ACTIVE", department__is_active=True, user__is_locked=False).select_related("user", "department"):
        if m.user_id not in da_gap and _match(words, m.user.public_name):
            da_gap.add(m.user_id)
            yield Hit(m.user.public_name, reverse("organization:department_detail", args=[m.department.slug]),
                      m.department.name)


def _documents(user, words, access):
    from programs.services import filter_accessible_documents

    if access.club:
        for dong_du_lieu in filter_accessible_documents(user):
            tai_lieu = dong_du_lieu["document"]
            if _match(words, tai_lieu.title):
                yield Hit(tai_lieu.title, reverse("programs:document_detail", args=[tai_lieu.pk]),
                          tai_lieu.department.name if tai_lieu.department else "Toàn CLB")


GROUPS = (("Chức năng", _functions), ("Sự kiện", _events), ("Công việc của tôi", _work), ("Thành viên", _people),
          ("Ban", _departments), ("Tài liệu", _documents))


def search(user, query: str, access) -> list[tuple[str, list[Hit], int]]:
    ds_tu = fold(query).split()
    if len("".join(ds_tu)) < MIN_LENGTH:
        return []
    tim_thay = [(nhan, list(bo_tim(user, ds_tu, access))) for nhan, bo_tim in GROUPS]
    return [(nhan, luot_trung[:LIMIT], len(luot_trung)) for nhan, luot_trung in tim_thay if luot_trung]
