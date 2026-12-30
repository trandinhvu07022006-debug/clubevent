"""Cơ cấu Ban: thành lập, đổi tên, hợp nhất, ngừng hoạt động và mở lại.

`organization.Department` là nơi duy nhất quyết định CLB có Ban nào. Bảng `organizing.Department`
của đợt tuyển và bảng việc sự kiện được phản chiếu theo. Không thao tác nào ở đây xoá dữ liệu:
Ban ngừng hoạt động chỉ rời khỏi các danh sách, hồ sơ cũ vẫn gắn với tên Ban đã làm ra nó.
"""
from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import AuditLog
from notifications.models import NotificationKind
from notifications.services import notify_on_commit

from .models import (
    ApplicationStatus,
    Appointment,
    ClubMembership,
    Department,
    DepartmentMembership,
    DepartmentTransferRequest,
    DeptMembershipStatus,
    MembershipApplication,
)
from .permissions import PermissionEngine
from .services import GovernanceError, move_member
from .sync import _key, canonical_department_for, legacy_department_for, mirror_department

MANAGE = "club.governance.manage_departments"
MIN_REASON = 10


@dataclass(frozen=True)
class OpenItem:
    """Một loại việc còn mở ở Ban. `kind` quyết định cách xử lý khi hợp nhất."""

    key: str
    label: str
    count: int


def vn_slug(text: str) -> str:
    """slugify của Django bỏ mất chữ 'đ' vì không tách dấu được, nên thay trước."""
    return slugify((text or "").replace("đ", "d").replace("Đ", "D"))


def official(legacy) -> Department:
    """Ban chính thức của một dòng trong bảng cũ; chưa có thì đưa Ban đó vào cơ cấu chính thức."""
    phong_ban = canonical_department_for(legacy)
    if phong_ban is None:
        phong_ban = Department.objects.create(
            code=_free_code(legacy.slug), name=legacy.name, slug=_free_slug(legacy.slug, own=legacy),
            short_description=legacy.description, description=legacy.description, icon=legacy.icon,
            display_order=legacy.order)
        legacy.canonical = phong_ban
        legacy.save(update_fields=["canonical"])
    return phong_ban


def _free(value: str, limit: int, joiner: str, taken) -> str:
    ung_vien, so = value[:limit], 2
    while taken(ung_vien):
        phan_duoi = f"{joiner}{so}"
        ung_vien, so = value[:limit - len(phan_duoi)] + phan_duoi, so + 1
    return ung_vien


def _free_slug(name: str, *, own=None) -> str:
    """Đường dẫn chưa Ban nào dùng, kể cả ở bảng cũ: trùng ở đó sẽ nối nhầm hai Ban khác nhau."""
    from organizing.models import Department as Legacy

    cu = Legacy.objects.exclude(pk=own.pk) if own else Legacy.objects.all()
    return _free(vn_slug(_key(name)) or "ban", 80, "-", lambda slug: (
        Department.objects.filter(slug=slug).exists() or cu.filter(slug=slug).exists()))


def _free_code(name: str) -> str:
    return _free((vn_slug(_key(name)) or "ban").replace("-", "_").upper(), 32, "_",
                 lambda code: Department.objects.filter(code=code).exists())


def _clean_name(name: str, *, exclude: Department | None = None) -> str:
    """Làm sạch tên Ban và từ chối tên trùng, tính cả Ban đang ngừng hoạt động và Ban cũ chưa hợp nhất."""
    from organizing.models import Department as Legacy

    name = " ".join((name or "").split())
    if len(name) < 3:
        raise GovernanceError("Tên Ban cần ít nhất 3 ký tự.")
    if len(name) > 80:
        raise GovernanceError("Tên Ban dài tối đa 80 ký tự.")
    nguoi_khac = Department.objects.all()
    if exclude is not None:
        nguoi_khac = nguoi_khac.exclude(pk=exclude.pk)
    ban_song_song = next((d for d in nguoi_khac if _key(d.name) == _key(name)), None)
    if ban_song_song is not None:
        raise GovernanceError(
            f"Đã có {ban_song_song.name}." if ban_song_song.is_active
            else f"{ban_song_song.name} đã có và đang ngừng hoạt động. Hãy mở lại Ban đó thay vì tạo mới.")
    cu = next((d for d in Legacy.objects.filter(canonical=None) if _key(d.name) == _key(name)), None)
    if cu is not None:
        raise GovernanceError(f"Đã có {cu.name} trong danh sách Ban. Hãy sửa hoặc hợp nhất Ban đó.")
    return name


@transaction.atomic
def create_department(actor, *, name: str, short_description: str = "", icon: str = "bi-people",
                      display_order: int | None = None) -> Department:
    PermissionEngine.require(actor, MANAGE)
    name = _clean_name(name)
    if display_order is None:
        display_order = max(Department.objects.values_list("display_order", flat=True), default=0) + 1
    phong_ban = Department.objects.create(
        code=_free_code(name), name=name, slug=_free_slug(name), icon=icon, display_order=display_order,
        short_description=short_description.strip()[:255], description=short_description.strip())
    mirror_department(phong_ban)
    AuditLog.write(actor, "Thành lập Ban", phong_ban.name, phong_ban.code)
    return phong_ban


@transaction.atomic
def update_department(actor, department: Department, *, name: str, short_description: str = "",
                      icon: str = "bi-people", display_order: int | None = None) -> Department:
    """Đổi tên hoặc thông tin hiển thị. Mã Ban và đường dẫn giữ nguyên để liên kết cũ còn dùng được."""
    PermissionEngine.require(actor, MANAGE)
    department = Department.objects.select_for_update().get(pk=department.pk)
    cu = department.name
    department.name = _clean_name(name, exclude=department)
    department.short_description, department.icon = short_description.strip()[:255], icon
    if display_order is not None:
        department.display_order = display_order
    department.save(update_fields=["name", "short_description", "icon", "display_order"])
    mirror_department(department)
    if cu != department.name:
        from social.models import Conversation

        Conversation.objects.filter(channel_scope_key=f"DEPT:{department.pk}").update(
            title=f"Kênh nội bộ {department.name}")
    AuditLog.write(actor, "Sửa thông tin Ban", department.name,
                   f"Đổi tên từ {cu}" if cu != department.name else "")
    return department


# ---------------------------------------------------------------------------
# VIỆC CÒN MỞ
# ---------------------------------------------------------------------------
def _open(department: Department) -> dict:
    """Queryset của những thứ còn cần người phụ trách ở Ban này."""
    from operations.models import ClubEventApprovalStatus, ClubEventProfile, ClubTask, TaskWorkflowStatus
    from organizing.models import Task, TaskStatus
    from programs.models import (
        DepartmentProposal,
        PracticeSession,
        PracticeSessionStatus,
        ProposalStatus,
        TrainingCourse,
        TrainingCourseStatus,
    )
    from recruitment.models import Application, ApplicationStatus as CastingStatus

    from .transfers import OPEN

    du_lieu_cu = legacy_department_for(department)
    return {
        "members": DepartmentMembership.objects.filter(
            department=department, status__in=(DeptMembershipStatus.ACTIVE, DeptMembershipStatus.PENDING,
                                              DeptMembershipStatus.SUSPENDED)),
        "positions": Appointment.objects.filter(department=department, is_active=True, ended_at__isnull=True),
        "tasks": ClubTask.objects.filter(department=department).exclude(workflow_status__in=(
            TaskWorkflowStatus.APPROVED, TaskWorkflowStatus.REJECTED, TaskWorkflowStatus.CANCELLED)),
        "event_tasks": Task.objects.filter(department=du_lieu_cu).exclude(status=TaskStatus.DONE).exclude(
            event__status="CANCELLED") if du_lieu_cu else Task.objects.none(),
        "events": ClubEventProfile.objects.filter(
            Q(lead_department=department) | Q(department_roles__department=department),
        ).exclude(event__status__in=("DONE", "CANCELLED")).exclude(approval_status__in=(
            ClubEventApprovalStatus.COMPLETED, ClubEventApprovalStatus.CANCELLED,
            ClubEventApprovalStatus.ARCHIVED)).distinct(),
        "courses": TrainingCourse.objects.filter(department=department).exclude(
            status__in=(TrainingCourseStatus.COMPLETED, TrainingCourseStatus.CANCELLED)),
        "practice": PracticeSession.objects.filter(department=department).exclude(
            status__in=(PracticeSessionStatus.COMPLETED, PracticeSessionStatus.CANCELLED)),
        "proposals": DepartmentProposal.objects.filter(department=department).exclude(
            status__in=(ProposalStatus.REJECTED, ProposalStatus.COMPLETED)),
        "transfers": DepartmentTransferRequest.objects.filter(
            Q(from_department=department) | Q(to_department=department), status__in=OPEN),
        "joins": MembershipApplication.objects.filter(
            Q(primary_department=department) | Q(secondary_department=department),
            status__in=(ApplicationStatus.SUBMITTED, ApplicationStatus.DEPT_SCREENED)),
        "casting": Application.objects.filter(
            Q(department=du_lieu_cu) | Q(second_department=du_lieu_cu),
            status__in=(CastingStatus.PENDING, CastingStatus.NEED_INFO, CastingStatus.INTERVIEW,
                        CastingStatus.RESERVE)) if du_lieu_cu
            else Application.objects.none(),
    }


LABELS = {
    "members": "thành viên đang sinh hoạt",
    "positions": "chức vụ đang hiệu lực",
    "tasks": "công việc của Ban chưa xong",
    "event_tasks": "công việc sự kiện chưa xong",
    "events": "sự kiện đang chuẩn bị hoặc diễn ra",
    "courses": "khóa đào tạo chưa kết thúc",
    "practice": "buổi tập sắp tới",
    "proposals": "đề xuất đang xử lý",
    "transfers": "yêu cầu chuyển Ban chưa xử lý xong",
    "joins": "đơn gia nhập đang chờ",
    "casting": "đơn ứng tuyển đang xét",
}
# Người xét phải tự quyết định các hồ sơ này, chuyển sang Ban khác sẽ đổi cả tiêu chí chấm.
MUST_DECIDE = ("transfers", "joins", "casting")


def open_items(department: Department) -> list[OpenItem]:
    """Những gì còn mở ở Ban, chỉ gồm loại có dữ liệu."""
    return [OpenItem(khoa, LABELS[khoa], n) for khoa, ds_dong_du_lieu in _open(department).items() if (n := ds_dong_du_lieu.count())]


def _describe(items) -> str:
    return ", ".join(f"{muc.count} {muc.label}" for muc in items)


# ---------------------------------------------------------------------------
# HỢP NHẤT, NGỪNG HOẠT ĐỘNG, MỞ LẠI
# ---------------------------------------------------------------------------
def _reason(text: str) -> str:
    text = (text or "").strip()
    if len(text) < MIN_REASON:
        raise GovernanceError(f"Hãy ghi lý do, ít nhất {MIN_REASON} ký tự.")
    return text[:200]


@transaction.atomic
def merge_department(actor, source: Department, target: Department, *, reason: str) -> dict[str, int]:
    """Chuyển người và việc còn mở sang `target`, rồi cho `source` ngừng hoạt động. Trả về số lượng đã chuyển."""
    PermissionEngine.require(actor, MANAGE)
    PermissionEngine.require(actor, "club.member.transfer_dept")
    reason = _reason(reason)
    ban_da_khoa = {d.pk: d for d in Department.objects.select_for_update().filter(
        pk__in=(source.pk, target.pk)).order_by("pk")}
    source, target = ban_da_khoa[source.pk], ban_da_khoa[target.pk]
    if source.pk == target.pk:
        raise GovernanceError("Hãy chọn một Ban khác để nhận người và công việc.")
    if not source.is_active or not target.is_active:
        raise GovernanceError("Chỉ hợp nhất được hai Ban đang hoạt động.")
    viec_phai_quyet = [muc for muc in open_items(source) if muc.key in MUST_DECIDE]
    if viec_phai_quyet:
        raise GovernanceError(f"Hãy xử lý xong trước khi hợp nhất: {_describe(viec_phai_quyet)}.")

    da_chuyen = {muc.key: muc.count for muc in open_items(source)}
    # Chuyển việc trước, để người theo sau không bị gắn cờ "cần giao lại".
    da_chuyen["documents"] = _reassign_work(source, target)
    ghi_chu = f"Hợp nhất {source.name} vào {target.name}. {reason}"
    moi_nguoi = []
    for dong_du_lieu in list(DepartmentMembership.objects.select_related("user").filter(
            department=source, status=DeptMembershipStatus.ACTIVE)):
        move_member(actor, dong_du_lieu.user, source, target, ghi_chu)
        moi_nguoi.append(dong_du_lieu.user)
    # Người đang chờ tiếp nhận hoặc tạm ngưng tại Ban: đổi Ban, không kích hoạt.
    for dong_du_lieu in DepartmentMembership.objects.filter(department=source, status__in=(
            DeptMembershipStatus.PENDING, DeptMembershipStatus.SUSPENDED)):
        if DepartmentMembership.objects.filter(user_id=dong_du_lieu.user_id, department=target).exists():
            dong_du_lieu.status, dong_du_lieu.left_at = DeptMembershipStatus.TRANSFERRED, timezone.localdate()
        else:
            dong_du_lieu.department = target
        dong_du_lieu.save(update_fields=["status", "left_at", "department", "updated_at"])
    ClubMembership.objects.filter(primary_department=source).update(primary_department=target)

    source.is_active = False
    source.save(update_fields=["is_active"])
    AuditLog.write(actor, "Hợp nhất Ban", f"{source.name} vào {target.name}",
                   f"{len(moi_nguoi)} thành viên. {reason}"[:255])
    for nguoi_dung in moi_nguoi:
        if nguoi_dung.pk != actor.pk:
            notify_on_commit(nguoi_dung, NotificationKind.GOVERNANCE, f"{source.name} đã hợp nhất vào {target.name}",
                             f"Bạn sinh hoạt tại {target.name} từ hôm nay. Công việc đang làm được giữ nguyên.",
                             url=f"/workspace/ban/{target.slug}/")
    return da_chuyen


def _reassign_work(source: Department, target: Department) -> int:
    """Đổi Ban phụ trách của việc còn mở và tài liệu. Hồ sơ đã khép lại giữ tên Ban cũ."""
    from operations.models import ClubEventProfile, EventDepartmentRole, EventDeptRoleType
    from programs.models import ConfidentialDocument, DepartmentShowcaseItem, DocumentACLEntry, DocumentCategory
    from recruitment.models import RecruitmentRound
    from social.models import SocialPost

    from .models import ResourceAccessRule, SkillCategory

    ds_dong_du_lieu, du_lieu_cu = _open(source), legacy_department_for(target, create=True)
    ds_su_kien = list(ds_dong_du_lieu["events"].values_list("pk", flat=True))
    for khoa in ("tasks", "courses", "practice", "proposals"):
        ds_dong_du_lieu[khoa].update(department=target)
    ds_dong_du_lieu["event_tasks"].update(department=du_lieu_cu)

    ClubEventProfile.objects.filter(pk__in=ds_su_kien, lead_department=source).update(lead_department=target)
    for vai_tro in EventDepartmentRole.objects.filter(club_event__in=ds_su_kien, department=source):
        ban_song_song = EventDepartmentRole.objects.filter(club_event=vai_tro.club_event_id, department=target).first()
        if ban_song_song is None:
            vai_tro.department = target
            vai_tro.save(update_fields=["department"])
            continue
        if vai_tro.role_type == EventDeptRoleType.LEAD:
            ban_song_song.role_type = vai_tro.role_type
            ban_song_song.save(update_fields=["role_type"])
        vai_tro.delete()

    ds_van_ban = ConfidentialDocument.objects.filter(department=source).update(department=target)
    DocumentCategory.objects.filter(department=source).update(department=target)
    # Đọc trước thành danh sách: MySQL không cho sửa một bảng trong lúc truy vấn con đang đọc chính bảng đó.
    dung_chung = list(DocumentACLEntry.objects.filter(department=target).values_list("document_id", flat=True))
    DocumentACLEntry.objects.filter(department=source).exclude(document__in=dung_chung).update(department=target)
    for mo_hinh in (DepartmentShowcaseItem, ResourceAccessRule, SkillCategory, SocialPost):
        mo_hinh.objects.filter(department=source).update(department=target)
    bo_sung = [c for c in source.custom_categories or [] if c not in (target.custom_categories or [])]
    if bo_sung:
        target.custom_categories = [*(target.custom_categories or []), *bo_sung]
        target.save(update_fields=["custom_categories"])

    cu = legacy_department_for(source)
    if cu is not None:
        for vong_xet in RecruitmentRound.objects.filter(departments=cu, closes_at__gte=timezone.now()):
            vong_xet.departments.remove(cu)
            vong_xet.departments.add(du_lieu_cu)
    return ds_van_ban


@transaction.atomic
def deactivate_department(actor, department: Department, *, reason: str) -> Department:
    """Ngừng hoạt động một Ban đã bàn giao xong. Còn người hoặc còn việc thì phải hợp nhất."""
    PermissionEngine.require(actor, MANAGE)
    reason = _reason(reason)
    department = Department.objects.select_for_update().get(pk=department.pk)
    if not department.is_active:
        raise GovernanceError(f"{department.name} đã ngừng hoạt động từ trước.")
    if not Department.objects.filter(is_active=True).exclude(pk=department.pk).exists():
        raise GovernanceError("CLB cần ít nhất một Ban đang hoạt động.")
    ds_muc = open_items(department)
    if ds_muc:
        raise GovernanceError(
            f"{department.name} còn {_describe(ds_muc)}. Hãy hợp nhất vào Ban khác hoặc bàn giao hết trước.")
    department.is_active = False
    department.save(update_fields=["is_active"])
    AuditLog.write(actor, "Ngừng hoạt động Ban", department.name, reason)
    return department


@transaction.atomic
def reactivate_department(actor, department: Department) -> Department:
    PermissionEngine.require(actor, MANAGE)
    department = Department.objects.select_for_update().get(pk=department.pk)
    if department.is_active:
        raise GovernanceError(f"{department.name} đang hoạt động.")
    department.is_active = True
    department.save(update_fields=["is_active"])
    mirror_department(department)
    AuditLog.write(actor, "Mở lại Ban", department.name)
    return department
