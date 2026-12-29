"""Đồng bộ một chiều từ cơ cấu tổ chức chính thức sang các module cũ.

`organization.*` là nguồn chính thức về tư cách thành viên, Ban và chức vụ. Bảng
`organizing.Department` vẫn phục vụ đợt tuyển và bảng công việc cũ, nên mỗi thay đổi
nhân sự được phản chiếu sang đó thay vì nhập tay hai lần.
"""
from __future__ import annotations

import logging
import unicodedata

from django.db import transaction

logger = logging.getLogger(__name__)


def best_effort(label: str, func, *args, **kwargs):
    """
    Chạy tác vụ phụ (thêm vào nhóm chat, gắn cờ công việc) trong savepoint riêng.

    Lỗi được ghi log kèm traceback và không làm hỏng quyết định nhân sự. Không dùng hàm này
    cho việc THU HỒI quyền: thu hồi thất bại phải làm hỏng cả giao dịch.
    """
    try:
        with transaction.atomic():
            return func(*args, **kwargs)
    except Exception:
        logger.exception("organization: tác vụ phụ '%s' thất bại", label)
        return None


def _key(name: str) -> str:
    text = unicodedata.normalize("NFD", (name or "").replace("đ", "d").replace("Đ", "D"))
    words = "".join(c for c in text if not unicodedata.combining(c)).casefold().split()
    return " ".join(words[1:] if words[:1] == ["ban"] else words)


def legacy_department_for(department, *, create: bool = False):
    """Ban cũ tương ứng: theo liên kết, rồi slug, rồi tên; chỉ tạo mới khi được yêu cầu."""
    from organizing.models import Department as Legacy

    linked = Legacy.objects.filter(canonical=department).first()
    if linked:
        return linked
    free = Legacy.objects.filter(canonical__isnull=True)
    match = free.filter(slug=department.slug).first() or next(
        (d for d in free if _key(d.name) == _key(department.name)), None
    )
    if match:
        match.canonical = department
        match.save(update_fields=["canonical"])
        return match
    if not create:
        return None
    return Legacy.objects.create(
        name=department.name[:80],
        slug=department.slug,
        description=department.short_description,
        icon=department.icon if len(department.icon) <= 40 else "bi-people",
        order=department.display_order,
        canonical=department,
    )


def canonical_department_for(legacy):
    """Ban chính thức tương ứng với một Ban của module cũ, hoặc None nếu chưa khớp."""
    from .models import Department

    if legacy is None:
        return None
    if legacy.canonical_id:
        return legacy.canonical
    match = Department.objects.filter(slug=legacy.slug, legacy_department=None).first() or next(
        (d for d in Department.objects.filter(legacy_department=None)
         if _key(d.name) == _key(legacy.name)), None
    )
    if match:
        legacy.canonical = match
        legacy.save(update_fields=["canonical"])
    return match


def mirror_membership(user, department) -> None:
    """Phản chiếu tư cách thành viên và chức Trưởng ban của `user` tại một Ban."""
    from .models import ClubMembershipStatus, DepartmentMembership, DeptMembershipStatus, PositionCode
    from .permissions import PermissionEngine

    active = DepartmentMembership.objects.filter(
        user=user,
        department=department,
        status=DeptMembershipStatus.ACTIVE,
        user__club_membership__status=ClubMembershipStatus.ACTIVE,
    ).exists()
    legacy = legacy_department_for(department, create=active)
    if legacy is None:
        return
    if active:
        legacy.members.add(user)
    else:
        legacy.members.remove(user)

    leads = active and any(
        a.position.code == PositionCode.DEPT_HEAD and a.department_id == department.pk
        for a in PermissionEngine.get_active_appointments(user)
    )
    if leads and legacy.lead_id != user.pk:
        legacy.lead = user
        legacy.save(update_fields=["lead"])
    elif not leads and legacy.lead_id == user.pk:
        legacy.lead = None
        legacy.save(update_fields=["lead"])


def mirror_all_departments(user) -> None:
    """Phản chiếu lại mọi Ban mà người dùng từng tham gia (tạm khoá, khôi phục, rời CLB)."""
    from .models import Department

    for department in Department.objects.filter(memberships__user=user).distinct():
        mirror_membership(user, department)
