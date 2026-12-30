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
    department = canonical_department_for(legacy)
    if department is None:
        department = Department.objects.create(
            code=_free_code(legacy.slug), name=legacy.name, slug=_free_slug(legacy.slug, own=legacy),
            short_description=legacy.description, description=legacy.description, icon=legacy.icon,
            display_order=legacy.order)
        legacy.canonical = department
        legacy.save(update_fields=["canonical"])
    return department


def _free(value: str, limit: int, joiner: str, taken) -> str:
    candidate, number = value[:limit], 2
    while taken(candidate):
        tail = f"{joiner}{number}"
        candidate, number = value[:limit - len(tail)] + tail, number + 1
    return candidate


def _free_slug(name: str, *, own=None) -> str:
    """Đường dẫn chưa Ban nào dùng, kể cả ở bảng cũ: trùng ở đó sẽ nối nhầm hai Ban khác nhau."""
    from organizing.models import Department as Legacy

    old = Legacy.objects.exclude(pk=own.pk) if own else Legacy.objects.all()
    return _free(vn_slug(_key(name)) or "ban", 80, "-", lambda slug: (
        Department.objects.filter(slug=slug).exists() or old.filter(slug=slug).exists()))


def _free_code(name: str) -> str:
    return _free((vn_slug(_key(name)) or "ban").replace("-", "_").upper(), 32, "_",
                 lambda code: Department.objects.filter(code=code).exists())


def _clean_name(name: str, *, exclude: Department | None = None) -> str:
    from organizing.models import Department as Legacy

    name = " ".join((name or "").split())
    if len(name) < 3:
        raise GovernanceError("Tên Ban cần ít nhất 3 ký tự.")
    if len(name) > 80:
        raise GovernanceError("Tên Ban dài tối đa 80 ký tự.")
    others = Department.objects.all()
    if exclude is not None:
        others = others.exclude(pk=exclude.pk)
    twin = next((d for d in others if _key(d.name) == _key(name)), None)
    if twin is not None:
        raise GovernanceError(
            f"Đã có {twin.name}." if twin.is_active
            else f"{twin.name} đã có và đang ngừng hoạt động. Hãy mở lại Ban đó thay vì tạo mới.")
    old = next((d for d in Legacy.objects.filter(canonical=None) if _key(d.name) == _key(name)), None)
    if old is not None:
        raise GovernanceError(f"Đã có {old.name} trong danh sách Ban. Hãy sửa hoặc hợp nhất Ban đó.")
    return name


@transaction.atomic
def create_department(actor, *, name: str, short_description: str = "", icon: str = "bi-people",
                      display_order: int | None = None) -> Department:
    PermissionEngine.require(actor, MANAGE)
    name = _clean_name(name)
    if display_order is None:
        display_order = max(Department.objects.values_list("display_order", flat=True), default=0) + 1
    department = Department.objects.create(
        code=_free_code(name), name=name, slug=_free_slug(name), icon=icon, display_order=display_order,
        short_description=short_description.strip()[:255], description=short_description.strip())
    mirror_department(department)
    AuditLog.write(actor, "Thành lập Ban", department.name, department.code)
    return department


@transaction.atomic
def update_department(actor, department: Department, *, name: str, short_description: str = "",
                      icon: str = "bi-people", display_order: int | None = None) -> Department:
    """Đổi tên hoặc thông tin hiển thị. Mã Ban và đường dẫn giữ nguyên để liên kết cũ còn dùng được."""
    PermissionEngine.require(actor, MANAGE)
    department = Department.objects.select_for_update().get(pk=department.pk)
    old = department.name
    department.name = _clean_name(name, exclude=department)
    department.short_description, department.icon = short_description.strip()[:255], icon
    if display_order is not None:
        department.display_order = display_order
    department.save(update_fields=["name", "short_description", "icon", "display_order"])
    mirror_department(department)
    if old != department.name:
        from social.models import Conversation

        Conversation.objects.filter(channel_scope_key=f"DEPT:{department.pk}").update(
            title=f"Kênh nội bộ {department.name}")
    AuditLog.write(actor, "Sửa thông tin Ban", department.name,
                   f"Đổi tên từ {old}" if old != department.name else "")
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

    legacy = legacy_department_for(department)
    return {
        "members": DepartmentMembership.objects.filter(
            department=department, status__in=(DeptMembershipStatus.ACTIVE, DeptMembershipStatus.PENDING,
                                              DeptMembershipStatus.SUSPENDED)),
        "positions": Appointment.objects.filter(department=department, is_active=True, ended_at__isnull=True),
        "tasks": ClubTask.objects.filter(department=department).exclude(workflow_status__in=(
            TaskWorkflowStatus.APPROVED, TaskWorkflowStatus.REJECTED, TaskWorkflowStatus.CANCELLED)),
        "event_tasks": Task.objects.filter(department=legacy).exclude(status=TaskStatus.DONE).exclude(
            event__status="CANCELLED") if legacy else Task.objects.none(),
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
            Q(department=legacy) | Q(second_department=legacy),
            status__in=(CastingStatus.PENDING, CastingStatus.NEED_INFO, CastingStatus.INTERVIEW,
                        CastingStatus.RESERVE)) if legacy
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
    return [OpenItem(key, LABELS[key], n) for key, rows in _open(department).items() if (n := rows.count())]


def _describe(items) -> str:
    return ", ".join(f"{item.count} {item.label}" for item in items)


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
    locked = {d.pk: d for d in Department.objects.select_for_update().filter(
        pk__in=(source.pk, target.pk)).order_by("pk")}
    source, target = locked[source.pk], locked[target.pk]
    if source.pk == target.pk:
        raise GovernanceError("Hãy chọn một Ban khác để nhận người và công việc.")
    if not source.is_active or not target.is_active:
        raise GovernanceError("Chỉ hợp nhất được hai Ban đang hoạt động.")
    waiting = [item for item in open_items(source) if item.key in MUST_DECIDE]
    if waiting:
        raise GovernanceError(f"Hãy xử lý xong trước khi hợp nhất: {_describe(waiting)}.")

    moved = {item.key: item.count for item in open_items(source)}
    # Chuyển việc trước, để người theo sau không bị gắn cờ "cần giao lại".
    moved["documents"] = _reassign_work(source, target)
    note = f"Hợp nhất {source.name} vào {target.name}. {reason}"
    people = []
    for row in list(DepartmentMembership.objects.select_related("user").filter(
            department=source, status=DeptMembershipStatus.ACTIVE)):
        move_member(actor, row.user, source, target, note)
        people.append(row.user)
    # Người đang chờ tiếp nhận hoặc tạm ngưng tại Ban: đổi Ban, không kích hoạt.
    for row in DepartmentMembership.objects.filter(department=source, status__in=(
            DeptMembershipStatus.PENDING, DeptMembershipStatus.SUSPENDED)):
        if DepartmentMembership.objects.filter(user_id=row.user_id, department=target).exists():
            row.status, row.left_at = DeptMembershipStatus.TRANSFERRED, timezone.localdate()
        else:
            row.department = target
        row.save(update_fields=["status", "left_at", "department", "updated_at"])
    ClubMembership.objects.filter(primary_department=source).update(primary_department=target)

    source.is_active = False
    source.save(update_fields=["is_active"])
    AuditLog.write(actor, "Hợp nhất Ban", f"{source.name} vào {target.name}",
                   f"{len(people)} thành viên. {reason}"[:255])
    for user in people:
        if user.pk != actor.pk:
            notify_on_commit(user, NotificationKind.GOVERNANCE, f"{source.name} đã hợp nhất vào {target.name}",
                             f"Bạn sinh hoạt tại {target.name} từ hôm nay. Công việc đang làm được giữ nguyên.",
                             url=f"/workspace/ban/{target.slug}/")
    return moved


def _reassign_work(source: Department, target: Department) -> int:
    """Đổi Ban phụ trách của việc còn mở và tài liệu. Hồ sơ đã khép lại giữ tên Ban cũ."""
    from operations.models import ClubEventProfile, EventDepartmentRole, EventDeptRoleType
    from programs.models import ConfidentialDocument, DepartmentShowcaseItem, DocumentACLEntry, DocumentCategory
    from recruitment.models import RecruitmentRound
    from social.models import SocialPost

    from .models import ResourceAccessRule, SkillCategory

    rows, legacy = _open(source), legacy_department_for(target, create=True)
    events = list(rows["events"].values_list("pk", flat=True))
    for key in ("tasks", "courses", "practice", "proposals"):
        rows[key].update(department=target)
    rows["event_tasks"].update(department=legacy)

    ClubEventProfile.objects.filter(pk__in=events, lead_department=source).update(lead_department=target)
    for role in EventDepartmentRole.objects.filter(club_event__in=events, department=source):
        twin = EventDepartmentRole.objects.filter(club_event=role.club_event_id, department=target).first()
        if twin is None:
            role.department = target
            role.save(update_fields=["department"])
            continue
        if role.role_type == EventDeptRoleType.LEAD:
            twin.role_type = role.role_type
            twin.save(update_fields=["role_type"])
        role.delete()

    documents = ConfidentialDocument.objects.filter(department=source).update(department=target)
    DocumentCategory.objects.filter(department=source).update(department=target)
    # Đọc trước thành danh sách: MySQL không cho sửa một bảng trong lúc truy vấn con đang đọc chính bảng đó.
    shared = list(DocumentACLEntry.objects.filter(department=target).values_list("document_id", flat=True))
    DocumentACLEntry.objects.filter(department=source).exclude(document__in=shared).update(department=target)
    for model in (DepartmentShowcaseItem, ResourceAccessRule, SkillCategory, SocialPost):
        model.objects.filter(department=source).update(department=target)
    extra = [c for c in source.custom_categories or [] if c not in (target.custom_categories or [])]
    if extra:
        target.custom_categories = [*(target.custom_categories or []), *extra]
        target.save(update_fields=["custom_categories"])

    old = legacy_department_for(source)
    if old is not None:
        for round_ in RecruitmentRound.objects.filter(departments=old, closes_at__gte=timezone.now()):
            round_.departments.remove(old)
            round_.departments.add(legacy)
    return documents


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
    items = open_items(department)
    if items:
        raise GovernanceError(
            f"{department.name} còn {_describe(items)}. Hãy hợp nhất vào Ban khác hoặc bàn giao hết trước.")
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
