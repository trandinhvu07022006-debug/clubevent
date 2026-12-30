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
    van_ban_thuan = unicodedata.normalize("NFD", (name or "").replace("đ", "d").replace("Đ", "D"))
    ds_tu = "".join(c for c in van_ban_thuan if not unicodedata.combining(c)).casefold().split()
    return " ".join(ds_tu[1:] if ds_tu[:1] == ["ban"] else ds_tu)


def _unused(field: str, value: str, limit: int, joiner: str, *, own=None) -> str:
    """Tên hoặc đường dẫn chưa dòng nào khác trong bảng cũ dùng, vì cả hai cột đều không cho trùng."""
    from organizing.models import Department as Legacy

    nguoi_khac = Legacy.objects.exclude(pk=own.pk) if own else Legacy.objects.all()
    ung_vien, so = value[:limit], 2
    while nguoi_khac.filter(**{field: ung_vien}).exists():
        phan_duoi = f"{joiner}{so}"
        ung_vien, so = value[:limit - len(phan_duoi)] + phan_duoi, so + 1
    return ung_vien


def legacy_department_for(department, *, create: bool = False):
    """Ban cũ tương ứng: theo liên kết, rồi slug, rồi tên; chỉ tạo mới khi được yêu cầu."""
    from organizing.models import Department as Legacy

    da_lien_ket = Legacy.objects.filter(canonical=department).first()
    if da_lien_ket:
        return da_lien_ket
    con_trong = Legacy.objects.filter(canonical__isnull=True)
    ket_qua_khop = con_trong.filter(slug=department.slug).first() or next(
        (d for d in con_trong if _key(d.name) == _key(department.name)), None
    )
    if ket_qua_khop:
        ket_qua_khop.canonical = department
        ket_qua_khop.save(update_fields=["canonical"])
        return ket_qua_khop
    if not create:
        return None
    return Legacy.objects.create(
        name=_unused("name", department.name, 80, " "),
        slug=_unused("slug", department.slug, 80, "-"),
        description=department.short_description,
        icon=department.icon if len(department.icon) <= 40 else "bi-people",
        order=department.display_order,
        canonical=department,
    )


def mirror_department(department):
    """Cập nhật tên và thông tin hiển thị của Ban sang bảng cũ."""
    from organizing.models import Department as Legacy

    du_lieu_cu = legacy_department_for(department, create=True)
    # Ban khác từng mang tên này và đã đổi tên trước khi có đồng bộ: trả dòng đó về tên hiện tại của nó.
    for dong_du_lieu in Legacy.objects.exclude(pk=du_lieu_cu.pk).filter(canonical__isnull=False).select_related("canonical"):
        if _key(dong_du_lieu.name) == _key(department.name) != _key(dong_du_lieu.canonical.name):
            dong_du_lieu.name = _unused("name", dong_du_lieu.canonical.name, 80, " ", own=dong_du_lieu)
            dong_du_lieu.save(update_fields=["name"])
    du_lieu_cu.name = _unused("name", department.name, 80, " ", own=du_lieu_cu)
    du_lieu_cu.order, du_lieu_cu.description = department.display_order, department.short_description
    du_lieu_cu.icon = department.icon if len(department.icon) <= 40 else "bi-people"
    du_lieu_cu.save(update_fields=["name", "order", "description", "icon"])
    return du_lieu_cu


def canonical_department_for(legacy):
    """Ban chính thức tương ứng với một Ban của module cũ, hoặc None nếu chưa khớp."""
    from .models import Department

    if legacy is None:
        return None
    if legacy.canonical_id:
        return legacy.canonical
    ket_qua_khop = Department.objects.filter(slug=legacy.slug, legacy_department=None).first() or next(
        (d for d in Department.objects.filter(legacy_department=None)
         if _key(d.name) == _key(legacy.name)), None
    )
    if ket_qua_khop:
        legacy.canonical = ket_qua_khop
        legacy.save(update_fields=["canonical"])
    return ket_qua_khop


def mirror_membership(user, department) -> None:
    """Phản chiếu tư cách thành viên và chức Trưởng ban của `user` tại một Ban."""
    from .models import ClubMembershipStatus, DepartmentMembership, DeptMembershipStatus, PositionCode
    from .permissions import PermissionEngine

    dang_hoat_dong = DepartmentMembership.objects.filter(
        user=user,
        department=department,
        status=DeptMembershipStatus.ACTIVE,
        user__club_membership__status=ClubMembershipStatus.ACTIVE,
    ).exists()
    du_lieu_cu = legacy_department_for(department, create=dang_hoat_dong)
    if du_lieu_cu is None:
        return
    if dang_hoat_dong:
        du_lieu_cu.members.add(user)
    else:
        du_lieu_cu.members.remove(user)

    ds_phu_trach = dang_hoat_dong and any(
        a.position.code == PositionCode.DEPT_HEAD and a.department_id == department.pk
        for a in PermissionEngine.get_active_appointments(user)
    )
    if ds_phu_trach and du_lieu_cu.lead_id != user.pk:
        du_lieu_cu.lead = user
        du_lieu_cu.save(update_fields=["lead"])
    elif not ds_phu_trach and du_lieu_cu.lead_id == user.pk:
        du_lieu_cu.lead = None
        du_lieu_cu.save(update_fields=["lead"])


def mirror_all_departments(user) -> None:
    """Phản chiếu lại mọi Ban mà người dùng từng tham gia (tạm khoá, khôi phục, rời CLB)."""
    from .models import Department

    for phong_ban in Department.objects.filter(memberships__user=user).distinct():
        mirror_membership(user, phong_ban)
