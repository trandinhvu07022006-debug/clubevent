"""
Tầng Nghiệp vụ Vận hành Cốt lõi CLB KMG (Phase 2 — Core Management).

Mọi hàm nghiệp vụ bắt buộc tuân thủ:
1. Kiểm tra `PermissionEngine` tại Backend (RBAC + DBAC + ABAC + Delegation).
2. Thực thi phân tách nhiệm vụ:
   - Cấm tự nghiệm thu nhiệm vụ bản thân được giao (`PA-04` / `INV-03`).
   - Cấm người ra quyết định ban đầu tự bác bỏ/phán quyết đơn khiếu nại về quyết định đó (`WF24`).
   - Cố vấn chỉ có quyền xem, xem Audit Log đã tự động che PII (`PA-07`).
3. Tự động gắn cờ `reassignment_needed` cho công việc đang dở dang khi thành viên chuyển Ban,
   bị tạm khoá hoặc rời CLB (`BE-02`).
4. Vượt ngưỡng `> 3` lần vi phạm chỉ tạo `DisciplineCase(status=FLAGGED)` để BCN xem xét,
   TUYỆT ĐỐI KHÔNG tự khoá tài khoản hay tự tạm khoá thành viên (`R04`).
"""
from __future__ import annotations

from datetime import timedelta
import re

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.utils import timezone

from accounts.models import AccountStatus, AuditLog, User
from events.models import Event, EventCategory, EventStatus, EventVisibility
from notifications.models import (
    NotificationKind,
    ReminderStage,
    ReminderTargetType,
)
from notifications.services import (
    dispatch_idempotent_reminder,
    notify_many,
    notify_on_commit,
    send_operational_alert,
)
from organization.models import (
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    LifecycleEventType,
    MemberLifecycleEvent,
    PolicyVersion,
    Skill,
    SkillVerificationStatus,
    UserSkill,
)
from organization.permissions import PermissionEngine
from organization.services import GovernanceError, holders, restore_club_member, suspend_club_member

from .models import (
    Appeal,
    AppealStatus,
    AppealTargetType,
    AssigneeRole,
    CheckinStatus,
    ClubAnnouncement,
    ClubEventApprovalStatus,
    ClubEventProfile,
    ClubEventScope,
    ClubTask,
    ClubTaskAssignee,
    DisciplineCase,
    DisciplineStatus,
    DisciplineTriggerType,
    EventAttendance,
    EventAttendanceHistory,
    EventDepartmentRole,
    EventDeptRoleType,
    ExtensionStatus,
    RsvpStatus,
    TaskExtensionRequest,
    TaskPriority,
    TaskReview,
    TaskReviewDecision,
    TaskSubmission,
    TaskSubmissionMode,
    TaskWorkflowStatus,
)

_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_PHONE_RE = re.compile(r"(?<!\d)(\+?84|0)(\d{2})\d{4,6}(\d{2})(?!\d)")
_HTTP_URL_VALIDATOR = URLValidator(schemes=["http", "https"])


def clean_evidence_url(raw: str) -> str:
    """Chỉ chấp nhận liên kết minh chứng `http(s)://` (chặn `javascript:` / `data:` khi render vào `href`)."""
    gia_tri = (raw or "").strip()
    if not gia_tri:
        return ""
    try:
        _HTTP_URL_VALIDATOR(gia_tri)
    except ValidationError as exc:
        raise GovernanceError("Liên kết minh chứng phải là địa chỉ http(s) hợp lệ.") from exc
    return gia_tri[:200]


def redact_pii_for_advisor(text: str) -> str:
    """
    `PA-07` & Data Privacy Rule 10: Tự động che Email & SĐT cá nhân trong nhật ký hệ thống
    khi hiển thị ở Cổng Giám sát Cố vấn (`ADVISOR`).
    """
    if not text:
        return ""
    da_che = _EMAIL_RE.sub(r"\1***@\2", str(text))
    da_che = _PHONE_RE.sub(r"\1\2*****\3", da_che)
    return da_che


# ---------------------------------------------------------------------------
# 1. GỢI Ý NHÂN SỰ THEO KỸ NĂNG & QUẢN LÝ CÔNG VIỆC 10 BƯỚC (`WF13–WF15`)
# ---------------------------------------------------------------------------
def recommend_assignees_for_task(
    department: Department,
    skill: Skill | None = None,
) -> list[dict]:
    """
    Gợi ý thành viên phù hợp trong Ban dựa trên `UserSkill` đã xác minh và tải công việc hiện tại.
    BẤT BIẾN `INV-01`: Chỉ phục vụ lọc & đề xuất giao việc, không cấp bất kỳ quyền truy cập nào!
    """
    ds_tu_cach = list(
        DepartmentMembership.objects.select_related("user", "user__club_membership")
        .filter(
            department=department,
            status=DeptMembershipStatus.ACTIVE,
            user__is_locked=False,
            user__club_membership__status=ClubMembershipStatus.ACTIVE,
        )
    )
    ds_ma_nguoi_dung = [m.user_id for m in ds_tu_cach]
    ky_nang_da_xac_nhan_theo_nguoi: dict[int, UserSkill] = {}
    if skill is not None and ds_ma_nguoi_dung:
        for us in UserSkill.objects.filter(
            user_id__in=ds_ma_nguoi_dung,
            skill=skill,
            verification_status=SkillVerificationStatus.VERIFIED,
        ):
            ky_nang_da_xac_nhan_theo_nguoi[us.user_id] = us

    phan_cong_dang_mo = list(
        ClubTaskAssignee.objects.select_related("task")
        .filter(
            user_id__in=ds_ma_nguoi_dung,
            is_active=True,
        )
        .exclude(
            task__workflow_status__in=[
                TaskWorkflowStatus.APPROVED,
                TaskWorkflowStatus.REJECTED,
                TaskWorkflowStatus.CANCELLED,
            ]
        )
    )
    so_dang_hoat_dong: dict[int, int] = {id_nguoi_dung: 0 for id_nguoi_dung in ds_ma_nguoi_dung}
    so_viec_qua_han: dict[int, int] = {id_nguoi_dung: 0 for id_nguoi_dung in ds_ma_nguoi_dung}
    bay_gio = timezone.now()
    for a in phan_cong_dang_mo:
        so_dang_hoat_dong[a.user_id] = so_dang_hoat_dong.get(a.user_id, 0) + 1
        if a.task.deadline < bay_gio:
            so_viec_qua_han[a.user_id] = so_viec_qua_han.get(a.user_id, 0) + 1

    ds_ung_vien = []
    for dm in ds_tu_cach:
        u = dm.user
        us = ky_nang_da_xac_nhan_theo_nguoi.get(u.id)
        ds_ung_vien.append(
            {
                "user": u,
                "has_verified_skill": us is not None,
                "proficiency_label": us.get_proficiency_display() if us else "",
                "active_task_count": so_dang_hoat_dong.get(u.id, 0),
                "overdue_task_count": so_viec_qua_han.get(u.id, 0),
            }
        )

    ds_ung_vien.sort(
        key=lambda item: (
            not item["has_verified_skill"],
            item["overdue_task_count"],
            item["active_task_count"],
            item["user"].public_name,
        )
    )
    return ds_ung_vien


def can_view_club_task(actor: User, task: ClubTask) -> bool:
    """
    Kiểm tra quyền xem chi tiết một nhiệm vụ cá nhân/nhóm trong Ban:
    - Cố vấn (`ADVISOR`) chỉ xem tiến độ tổng hợp của Ban, KHÔNG xem nhiệm vụ cá nhân (`D04` dòng 2).
    - Cán bộ/Thành viên Ban khác ghé sang ở chế độ `READ_ONLY` KHÔNG xem được nhiệm vụ nội bộ Ban.
    """
    if not actor or not getattr(actor, "is_authenticated", False):
        return False
    if PermissionEngine.authorize(actor, "dept.task.view_all", department=task.department):
        return True
    if PermissionEngine.authorize(actor, "club.dept.supervise_ops"):
        return True
    if (
        actor.id in task.assignee_user_ids
        and PermissionEngine.authorize(
            actor, "dept.task.view_personal_self", department=task.department
        )
    ):
        return True
    # Thành viên từ Ban phối hợp được giao nhiệm vụ trong sự kiện liên Ban
    if (
        task.event_id
        and actor.id in task.assignee_user_ids
        and getattr(actor, "club_status", "") == ClubMembershipStatus.ACTIVE
    ):
        return True
    return manages_task_event(actor, task)


def manages_task_event(actor: User, task: ClubTask) -> bool:
    """Người phụ trách sự kiện theo dõi được việc của mọi Ban trong sự kiện đó, nhưng không nghiệm thu thay Ban."""
    from events.access import can_do
    from events.models import EventDuty

    return bool(task.event_id) and can_do(actor, task.event, EventDuty.MANAGER)


def can_access_task_submission_file(actor: User, submission: TaskSubmission) -> bool:
    """`SEC-01`: Kiểm tra phân quyền Backend trước khi mở tệp bài nộp từ `PrivateVaultStorage`."""
    if not actor or not getattr(actor, "is_authenticated", False):
        return False
    viec = submission.task
    if PermissionEngine.authorize(actor, "dept.task.view_all", department=viec.department):
        return True
    if PermissionEngine.authorize(actor, "dept.task.approve", department=viec.department):
        return True
    if PermissionEngine.authorize(actor, "club.dept.supervise_ops") or manages_task_event(actor, viec):
        return True
    if submission.submitted_by_id == actor.id and can_view_club_task(actor, viec):
        return True
    if actor.id in viec.assignee_user_ids and can_view_club_task(actor, viec):
        return True
    return False


def _validate_assignee_eligible_for_task(
    user: User,
    department: Department,
    event: Event | None = None,
) -> None:
    """Chỉ giao việc được cho thành viên đang sinh hoạt trong Ban, hoặc trong Ban cùng tham gia sự kiện đó."""
    cm = user.club_membership_record
    if not cm or cm.status != ClubMembershipStatus.ACTIVE:
        raise GovernanceError(
            f"Chỉ có thể giao nhiệm vụ cho thành viên đang sinh hoạt ({user.public_name} không đủ điều kiện)."
        )
    thuoc_ban = DepartmentMembership.objects.filter(
        user=user,
        department=department,
        status=DeptMembershipStatus.ACTIVE,
    ).exists()
    if thuoc_ban:
        return
    if event is not None and hasattr(event, "club_profile"):
        ma_ban_tham_gia = set(
            event.club_profile.department_roles.values_list("department_id", flat=True)
        ) | {event.club_profile.lead_department_id}
        ma_ban_cua_nguoi = PermissionEngine.get_active_department_ids(user)
        if ma_ban_cua_nguoi & ma_ban_tham_gia:
            return
    raise GovernanceError(
        f"{user.public_name} hiện không phải thành viên đang sinh hoạt tại {department.name}."
    )


@transaction.atomic
def create_and_assign_task(
    *,
    actor: User,
    department: Department,
    title: str,
    deadline,
    assignees: list[User],
    description: str = "",
    priority: str = TaskPriority.MEDIUM,
    submission_mode: str = TaskSubmissionMode.ANY_ONE,
    recommended_skill: Skill | None = None,
    event: Event | None = None,
    category_tag: str = "",
    lead_user: User | None = None,
) -> ClubTask:
    """Tạo và phân công nhiệm vụ cá nhân hoặc theo nhóm (`WF13`)."""
    if not (
        PermissionEngine.authorize(actor, "dept.task.assign", department=department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.task.assign", department=department)

    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Tiêu đề nhiệm vụ không được để trống.")
    if not assignees:
        raise GovernanceError("Phải chọn ít nhất 01 thành viên nhận nhiệm vụ.")
    if deadline <= timezone.now():
        raise GovernanceError("Thời hạn hoàn thành (deadline) phải nằm ở tương lai.")

    nguoi_nhan_viec_khac_nhau: list[User] = []
    ma_da_gap = set()
    for u in assignees:
        if u.id not in ma_da_gap:
            _validate_assignee_eligible_for_task(u, department, event=event)
            ma_da_gap.add(u.id)
            nguoi_nhan_viec_khac_nhau.append(u)

    viec = ClubTask.objects.create(
        title=tieu_de_sach[:200],
        description=(description or "").strip(),
        department=department,
        event=event,
        recommended_skill=recommended_skill,
        category_tag=(category_tag or "").strip()[:60],
        priority=priority if priority in TaskPriority.values else TaskPriority.MEDIUM,
        workflow_status=TaskWorkflowStatus.ASSIGNED,
        submission_mode=(
            submission_mode
            if submission_mode in TaskSubmissionMode.values
            else TaskSubmissionMode.ANY_ONE
        ),
        deadline=deadline,
        created_by=actor,
    )

    ma_truong_thuc_te = lead_user.id if (lead_user and lead_user.id in ma_da_gap) else nguoi_nhan_viec_khac_nhau[0].id
    for u in nguoi_nhan_viec_khac_nhau:
        ClubTaskAssignee.objects.create(
            task=viec,
            user=u,
            role=AssigneeRole.LEAD if u.id == ma_truong_thuc_te else AssigneeRole.COLLABORATOR,
            personal_status=TaskWorkflowStatus.ASSIGNED,
            assigned_by=actor,
        )
        dispatch_idempotent_reminder(
            target_type=ReminderTargetType.CLUB_TASK,
            target_id=viec.id,
            recipient=u,
            stage=ReminderStage.ASSIGNED,
            kind=NotificationKind.TASK_ASSIGNED,
            title=f"Nhiệm vụ mới tại {department.name}",
            message=f"{viec.title} (Hạn: {timezone.localtime(viec.deadline):%H:%M %d/%m/%Y})",
            url=f"/workspace/cong-viec/{viec.id}/",
            email_category="task_deadline",
        )

    AuditLog.write(
        actor,
        "Giao nhiệm vụ CLB",
        f"{viec.title} ({department.name})",
        note=", ".join(u.public_name for u in nguoi_nhan_viec_khac_nhau),
    )
    return viec


@transaction.atomic
def reassign_club_task(
    *,
    actor: User,
    task: ClubTask,
    new_assignees: list[User],
    note: str = "",
) -> ClubTask:
    """Phân công lại nhân sự cho nhiệm vụ đang dở dang (`BE-02`)."""
    if not (
        PermissionEngine.authorize(actor, "dept.task.assign", department=task.department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.task.assign", department=task.department)

    if task.is_finalized:
        raise GovernanceError("Không thể phân công lại nhiệm vụ đã kết thúc.")
    if not new_assignees:
        raise GovernanceError("Phải chọn ít nhất 01 thành viên tiếp nhận nhiệm vụ.")

    nguoi_khac_nhau: list[User] = []
    da_gap = set()
    for u in new_assignees:
        if u.id not in da_gap:
            _validate_assignee_eligible_for_task(u, task.department, event=task.event)
            da_gap.add(u.id)
            nguoi_khac_nhau.append(u)

    task.assignees.exclude(user_id__in=da_gap).update(is_active=False)
    for chi_so, u in enumerate(nguoi_khac_nhau):
        dong_nguoi_nhan_viec, moi_tao = ClubTaskAssignee.objects.get_or_create(
            task=task,
            user=u,
            defaults={
                "role": AssigneeRole.LEAD if chi_so == 0 else AssigneeRole.COLLABORATOR,
                "personal_status": TaskWorkflowStatus.ASSIGNED,
                "assigned_by": actor,
                "is_active": True,
            },
        )
        if not moi_tao and not dong_nguoi_nhan_viec.is_active:
            dong_nguoi_nhan_viec.is_active = True
            dong_nguoi_nhan_viec.personal_status = TaskWorkflowStatus.ASSIGNED
            dong_nguoi_nhan_viec.assigned_by = actor
            dong_nguoi_nhan_viec.save(update_fields=["is_active", "personal_status", "assigned_by"])
        if moi_tao:
            send_operational_alert(
                user=u,
                kind=NotificationKind.TASK_ASSIGNED,
                title=f"Được phân công tiếp nhận: {task.title}",
                message=f"Ban: {task.department.name}. {note}".strip(),
                url=f"/workspace/cong-viec/{task.id}/",
                email_category="task_deadline",
            )

    task.reassignment_needed = False
    task.reassignment_reason = ""
    if task.workflow_status == TaskWorkflowStatus.DRAFT:
        task.workflow_status = TaskWorkflowStatus.ASSIGNED
    task.save(
        update_fields=[
            "reassignment_needed",
            "reassignment_reason",
            "workflow_status",
            "updated_at",
        ]
    )
    AuditLog.write(
        actor,
        "Phân công lại nhiệm vụ",
        task.title,
        note=", ".join(u.public_name for u in nguoi_khac_nhau),
    )
    return task


@transaction.atomic
def update_task_progress(
    *,
    actor: User,
    task: ClubTask,
    new_status: str,
    progress_percent: int | None = None,
) -> ClubTask:
    """Thành viên tiếp nhận (`ACCEPTED`) hoặc cập nhật tiến độ thực hiện (`IN_PROGRESS`)."""
    if not can_view_club_task(actor, task) or actor.id not in task.assignee_user_ids:
        raise PermissionDenied("Chỉ thành viên đang được giao nhiệm vụ này mới có thể cập nhật tiến độ.")
    if task.is_finalized:
        raise GovernanceError("Nhiệm vụ này đã đóng, không thể cập nhật tiến độ.")
    if new_status not in (TaskWorkflowStatus.ACCEPTED, TaskWorkflowStatus.IN_PROGRESS):
        raise GovernanceError("Trạng thái cập nhật tiến độ không hợp lệ.")

    nguoi_nhan_viec = ClubTaskAssignee.objects.select_for_update().get(
        task=task, user=actor, is_active=True
    )
    bay_gio = timezone.now()
    if nguoi_nhan_viec.accepted_at is None:
        nguoi_nhan_viec.accepted_at = bay_gio
    nguoi_nhan_viec.personal_status = new_status
    if progress_percent is not None:
        nguoi_nhan_viec.progress_percent = max(0, min(100, int(progress_percent)))
    elif new_status == TaskWorkflowStatus.ACCEPTED and nguoi_nhan_viec.progress_percent == 0:
        nguoi_nhan_viec.progress_percent = 10
    elif new_status == TaskWorkflowStatus.IN_PROGRESS and nguoi_nhan_viec.progress_percent < 25:
        nguoi_nhan_viec.progress_percent = 50
    nguoi_nhan_viec.save(update_fields=["accepted_at", "personal_status", "progress_percent"])

    dong_hieu_luc = list(task.assignees.filter(is_active=True))
    tien_do_trung_binh = (
        round(sum(r.progress_percent for r in dong_hieu_luc) / len(dong_hieu_luc))
        if dong_hieu_luc
        else 0
    )
    if task.workflow_status in (
        TaskWorkflowStatus.ASSIGNED,
        TaskWorkflowStatus.ACCEPTED,
        TaskWorkflowStatus.IN_PROGRESS,
        TaskWorkflowStatus.REVISION_REQUESTED,
    ):
        task.workflow_status = new_status
    task.progress_percent = min(95, tien_do_trung_binh)
    task.save(update_fields=["workflow_status", "progress_percent", "updated_at"])
    return task


@transaction.atomic
def submit_task_deliverable(
    *,
    actor: User,
    task: ClubTask,
    submission_note: str,
    evidence_url: str = "",
    attachment=None,
) -> TaskSubmission:
    """
    Thành viên nộp kết quả công việc (`WF14`, `CM-01`, `CM-02`, `SEC-01`).
    - Cho phép nộp cả khi nhiệm vụ đã trễ hạn (`CM-01`), tự động đánh dấu `is_late=True`.
    - Tệp đính kèm tự động lưu vào `PrivateVaultStorage` (`SEC-01`).
    """
    if not can_view_club_task(actor, task) or actor.id not in task.assignee_user_ids:
        raise PermissionDenied("Chỉ người được giao nhiệm vụ này mới có quyền nộp kết quả.")
    if task.is_finalized:
        raise GovernanceError("Nhiệm vụ đã kết thúc, không thể nộp thêm bài.")
    ghi_chu_sach = (submission_note or "").strip()
    if not ghi_chu_sach:
        raise GovernanceError("Vui lòng nhập báo cáo / mô tả kết quả thực hiện.")

    co_tre = task.is_overdue
    dia_chi_an_toan = clean_evidence_url(evidence_url)
    dinh_kem_an_toan = None
    if attachment is not None:
        from programs.services import validate_and_prepare_vault_file
        dinh_kem_an_toan = validate_and_prepare_vault_file(attachment)["content_file"]
    bai_nop = TaskSubmission.objects.create(
        task=task,
        submitted_by=actor,
        submission_note=ghi_chu_sach,
        evidence_url=dia_chi_an_toan,
        attachment=dinh_kem_an_toan,
        is_late=co_tre,
    )

    nguoi_nhan_viec = ClubTaskAssignee.objects.select_for_update().get(
        task=task, user=actor, is_active=True
    )
    if nguoi_nhan_viec.accepted_at is None:
        nguoi_nhan_viec.accepted_at = timezone.now()
    nguoi_nhan_viec.personal_status = TaskWorkflowStatus.SUBMITTED
    nguoi_nhan_viec.progress_percent = 100
    nguoi_nhan_viec.save(update_fields=["accepted_at", "personal_status", "progress_percent"])

    dong_hieu_luc = list(task.assignees.filter(is_active=True))
    da_nop_het = all(
        r.personal_status == TaskWorkflowStatus.SUBMITTED for r in dong_hieu_luc
    )
    if task.submission_mode == TaskSubmissionMode.ANY_ONE or da_nop_het:
        task.workflow_status = TaskWorkflowStatus.SUBMITTED
        task.progress_percent = 100
    else:
        task.workflow_status = TaskWorkflowStatus.IN_PROGRESS
        task.progress_percent = round(
            sum(r.progress_percent for r in dong_hieu_luc) / max(len(dong_hieu_luc), 1)
        )
    task.save(update_fields=["workflow_status", "progress_percent", "updated_at"])

    if task.created_by_id and task.created_by_id != actor.id:
        send_operational_alert(
            user=task.created_by,
            kind=NotificationKind.TASK_REVIEWED,
            title=f"Bài nộp mới chờ nghiệm thu: {task.title}",
            message=f"{actor.public_name} vừa nộp kết quả nhiệm vụ tại {task.department.name}.",
            url=f"/workspace/cong-viec/{task.id}/",
        )
    AuditLog.write(actor, "Nộp kết quả nhiệm vụ", task.title, note="Trễ hạn" if co_tre else "Đúng hạn")
    return bai_nop


@transaction.atomic
def request_task_extension(
    *,
    actor: User,
    task: ClubTask,
    requested_deadline,
    reason: str,
) -> TaskExtensionRequest:
    """Thành viên xin gia hạn deadline nhiệm vụ trước khi chốt nghiệm thu."""
    if not can_view_club_task(actor, task) or actor.id not in task.assignee_user_ids:
        raise PermissionDenied("Chỉ người được giao nhiệm vụ mới được gửi yêu cầu gia hạn.")
    if task.is_finalized:
        raise GovernanceError("Nhiệm vụ đã đóng, không thể xin gia hạn.")
    if requested_deadline <= task.deadline:
        raise GovernanceError("Thời hạn gia hạn mới phải sau deadline hiện tại.")
    if not (reason or "").strip():
        raise GovernanceError("Bắt buộc nêu rõ lý do xin gia hạn.")

    return TaskExtensionRequest.objects.create(
        task=task,
        requested_by=actor,
        requested_deadline=requested_deadline,
        reason=reason.strip()[:255],
    )


@transaction.atomic
def review_task_extension(
    *,
    actor: User,
    extension_request: TaskExtensionRequest,
    approved: bool,
    review_note: str = "",
) -> TaskExtensionRequest:
    """Cán bộ có thẩm quyền duyệt hoặc từ chối yêu cầu gia hạn (chặn tự duyệt `PA-04`)."""
    viec = extension_request.task
    if not (
        PermissionEngine.authorize(actor, "dept.task.approve", department=viec.department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.task.approve", department=viec.department)

    if actor.id == extension_request.requested_by_id or actor.id in viec.assignee_user_ids:
        raise PermissionDenied(
            "Không được tự duyệt gia hạn cho nhiệm vụ của chính mình."
        )
    if extension_request.status != ExtensionStatus.PENDING:
        raise GovernanceError("Yêu cầu gia hạn này đã được xử lý trước đó.")

    extension_request.status = ExtensionStatus.APPROVED if approved else ExtensionStatus.REJECTED
    extension_request.reviewed_by = actor
    extension_request.reviewed_at = timezone.now()
    extension_request.review_note = (review_note or "").strip()[:255]
    extension_request.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "review_note"]
    )
    if approved:
        viec.deadline = extension_request.requested_deadline
        viec.save(update_fields=["deadline", "updated_at"])
    return extension_request


@transaction.atomic
def finalize_task_review(
    *,
    actor: User,
    task: ClubTask,
    decision: str,
    quality_score: int = 5,
    feedback: str = "",
    submission: TaskSubmission | None = None,
) -> TaskReview:
    """
    Nghiệm thu & chốt kết quả nhiệm vụ vào sổ cái bất biến `TaskReview` (`WF15`, `PA-04`, `INV-03`).

    CHẶN CỨNG `PA-04`: Nếu `actor` nằm trong danh sách người thực hiện nhiệm vụ (`task.assignee_user_ids`)
    hoặc là người nộp bài, Backend từ chối `403 PermissionDenied` ngay lập tức (kể cả Trưởng ban / Chủ nhiệm)!
    """
    if not (
        PermissionEngine.authorize(actor, "dept.task.approve", department=task.department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.task.approve", department=task.department)

    if actor.id in task.assignee_user_ids or (
        submission is not None and submission.submitted_by_id == actor.id
    ):
        raise PermissionDenied(
            "Người được giao việc không được tự nghiệm thu nhiệm vụ của chính mình."
        )

    if decision not in TaskReviewDecision.values:
        raise GovernanceError("Quyết định nghiệm thu không hợp lệ.")
    if task.is_finalized:
        raise GovernanceError("Nhiệm vụ này đã được chốt kết quả trước đó.")

    phan_hoi_sach = (feedback or "").strip()
    if not phan_hoi_sach:
        raise GovernanceError("Cán bộ nghiệm thu cần ghi nhận xét minh bạch cho thành viên.")

    bai_nop_moi_nhat = submission or task.submissions.order_by("-submitted_at", "-id").first()
    if decision in (TaskReviewDecision.APPROVED, TaskReviewDecision.REVISION_REQUESTED):
        if bai_nop_moi_nhat is None and task.workflow_status not in (
            TaskWorkflowStatus.SUBMITTED,
            TaskWorkflowStatus.UNDER_REVIEW,
        ):
            raise GovernanceError(
                "Chỉ có thể duyệt hoàn thành hoặc yêu cầu sửa khi thành viên đã nộp kết quả."
            )
    elif decision == TaskReviewDecision.REJECTED:
        if (
            bai_nop_moi_nhat is None
            and not task.is_overdue
            and task.workflow_status
            not in (TaskWorkflowStatus.SUBMITTED, TaskWorkflowStatus.UNDER_REVIEW)
        ):
            raise GovernanceError(
                "Chỉ có thể đánh giá Không đạt khi bài nộp không đạt yêu cầu hoặc nhiệm vụ đã quá hạn không nộp."
            )

    diem = max(1, min(5, int(quality_score)))
    luot_xet = TaskReview.objects.create(
        task=task,
        submission=bai_nop_moi_nhat,
        reviewer=actor,
        decision=decision,
        quality_score=diem,
        feedback=phan_hoi_sach,
    )

    bay_gio = timezone.now()
    if decision == TaskReviewDecision.APPROVED:
        task.workflow_status = TaskWorkflowStatus.APPROVED
        task.progress_percent = 100
        task.completed_at = bay_gio
        task.assignees.filter(is_active=True).update(
            personal_status=TaskWorkflowStatus.APPROVED,
            progress_percent=100,
        )
    elif decision == TaskReviewDecision.REVISION_REQUESTED:
        task.workflow_status = TaskWorkflowStatus.REVISION_REQUESTED
        task.assignees.filter(is_active=True).update(
            personal_status=TaskWorkflowStatus.REVISION_REQUESTED
        )
    else:
        task.workflow_status = TaskWorkflowStatus.REJECTED
        task.completed_at = bay_gio
        task.assignees.filter(is_active=True).update(
            personal_status=TaskWorkflowStatus.REJECTED
        )

    task.save(
        update_fields=["workflow_status", "progress_percent", "completed_at", "updated_at"]
    )

    nguoi_dang_nhan_viec = [
        a.user for a in task.assignees.select_related("user").filter(is_active=True)
    ]
    for u in nguoi_dang_nhan_viec:
        send_operational_alert(
            user=u,
            kind=NotificationKind.TASK_REVIEWED,
            title=f"Kết quả nghiệm thu: {luot_xet.get_decision_display()}",
            message=f"{task.title} · Điểm chất lượng: {diem}/5. Nhận xét: {phan_hoi_sach[:120]}",
            url=f"/workspace/cong-viec/{task.id}/",
            email_category="important" if decision == TaskReviewDecision.REJECTED else None,
        )
        if decision == TaskReviewDecision.REJECTED and task.event_id is not None:
            evaluate_member_discipline_thresholds(u)

    AuditLog.write(
        actor,
        "Nghiệm thu nhiệm vụ CLB",
        f"{task.title} -> {luot_xet.get_decision_display()}",
        note=f"Điểm {diem}/5",
    )
    return luot_xet


@transaction.atomic
def flag_tasks_needing_reassignment(
    target_user: User,
    department: Department | None = None,
    reason: str = "",
) -> int:
    """
    `BE-02`: Tự động gắn cờ `reassignment_needed=True` cho các nhiệm vụ chưa hoàn thành
    khi nhân sự chuyển Ban, bị tạm khoá (`SUSPENDED`) hoặc rời CLB.
    """
    qs = ClubTaskAssignee.objects.select_related("task", "task__department", "task__created_by").filter(
        user=target_user,
        is_active=True,
    ).exclude(
        task__workflow_status__in=[
            TaskWorkflowStatus.APPROVED,
            TaskWorkflowStatus.REJECTED,
            TaskWorkflowStatus.CANCELLED,
        ]
    )
    if department is not None:
        qs = qs.filter(task__department=department)

    viec_bi_anh_huong: dict[int, ClubTask] = {}
    for dong_du_lieu in list(qs):
        dong_du_lieu.is_active = False
        dong_du_lieu.save(update_fields=["is_active"])
        viec_bi_anh_huong[dong_du_lieu.task_id] = dong_du_lieu.task

    so_bi_gan_co = 0
    for viec in viec_bi_anh_huong.values():
        phu_trach_con_lai = viec.assignees.filter(
            is_active=True, role=AssigneeRole.LEAD
        ).exists()
        con_muc_nao = viec.assignees.filter(is_active=True).exists()
        if not con_muc_nao or not phu_trach_con_lai:
            viec.reassignment_needed = True
            viec.reassignment_reason = (
                reason or f"{target_user.public_name} không còn phụ trách tại {viec.department.name}"
            )[:255]
            viec.save(update_fields=["reassignment_needed", "reassignment_reason", "updated_at"])
            so_bi_gan_co += 1
            if viec.created_by_id and viec.created_by_id != target_user.id:
                send_operational_alert(
                    user=viec.created_by,
                    kind=NotificationKind.TASK_DEADLINE,
                    title=f"Cần phân công lại: {viec.title}",
                    message=viec.reassignment_reason,
                    url=f"/workspace/cong-viec/{viec.id}/",
                )
    return so_bi_gan_co


# ---------------------------------------------------------------------------
# 2. QUẢN LÝ SỰ KIỆN KÉP, PHỐI HỢP LIÊN BAN & ĐIỂM DANH RSVP (`WF09–WF12`)
# ---------------------------------------------------------------------------
@transaction.atomic
def create_club_event(
    *,
    actor: User,
    lead_department: Department,
    name: str,
    location: str,
    starts_at,
    ends_at=None,
    register_deadline=None,
    rsvp_freeze_at=None,
    event_scope: str = ClubEventScope.DEPT_INTERNAL,
    category: str = EventCategory.MUSIC,
    capacity: int = 100,
    budget: int = 0,
    description: str = "",
    proposal_note: str = "",
    require_club_rsvp: bool | None = None,
    default_opt_out_rsvp: bool = True,
    supporting_departments: list[tuple[Department, str, str]] | None = None,
) -> ClubEventProfile:
    """
    Khởi tạo sự kiện nội bộ Ban / đề xuất sự kiện toàn CLB / đề xuất Show công khai (`WF09`, `INT-01`, `CF-05`).
    - Luôn tạo `events.Event` ở `visibility=INTERNAL` và `status=DRAFT` trước khi được duyệt & ban hành
      để đề xuất chưa duyệt không bao giờ rò rỉ ra trang chủ công khai (`INT-01`).
    """
    if not (
        PermissionEngine.authorize(
            actor, "dept.event.manage_internal", department=lead_department
        )
        or PermissionEngine.authorize(actor, "club.event.approve")
    ):
        PermissionEngine.require(
            actor, "dept.event.manage_internal", department=lead_department
        )

    ten_sach = (name or "").strip()
    dia_diem_sach = (location or "").strip()
    if not ten_sach or not dia_diem_sach:
        raise GovernanceError("Tên sự kiện và địa điểm không được để trống.")
    if event_scope not in ClubEventScope.values:
        raise GovernanceError("Phạm vi sự kiện không hợp lệ.")

    han_dang_ky = register_deadline or (starts_at - timedelta(hours=12))
    khoa_luc = rsvp_freeze_at or han_dang_ky
    can_xac_nhan = (
        bool(require_club_rsvp)
        if require_club_rsvp is not None
        else (event_scope == ClubEventScope.CLUB_WIDE)
    )

    su_kien_goc = Event.objects.create(
        name=ten_sach[:200],
        description=(description or "").strip(),
        location=dia_diem_sach[:200],
        category=category if category in EventCategory.values else EventCategory.MUSIC,
        starts_at=starts_at,
        ends_at=ends_at,
        register_deadline=han_dang_ky,
        capacity=max(1, int(capacity)),
        budget=max(0, int(budget)),
        status=EventStatus.DRAFT,
        visibility=EventVisibility.INTERNAL,
        created_by=actor,
    )

    ho_so = ClubEventProfile.objects.create(
        event=su_kien_goc,
        event_scope=event_scope,
        approval_status=ClubEventApprovalStatus.DRAFT,
        lead_department=lead_department,
        require_club_rsvp=can_xac_nhan,
        default_opt_out_rsvp=default_opt_out_rsvp,
        rsvp_freeze_at=khoa_luc if can_xac_nhan else None,
        proposal_note=(proposal_note or "").strip(),
        proposed_by=actor,
    )

    EventDepartmentRole.objects.create(
        club_event=ho_so,
        department=lead_department,
        role_type=EventDeptRoleType.LEAD,
        responsibility_note="Ban Chủ trì kế hoạch & điều phối tổng thể",
    )
    for ban_ho_tro, loai_vai_tro, ghi_chu_phan_hoi in supporting_departments or []:
        if ban_ho_tro.id == lead_department.id:
            continue
        EventDepartmentRole.objects.update_or_create(
            club_event=ho_so,
            department=ban_ho_tro,
            defaults={
                "role_type": (
                    loai_vai_tro
                    if loai_vai_tro in EventDeptRoleType.values
                    and loai_vai_tro != EventDeptRoleType.LEAD
                    else EventDeptRoleType.SUPPORT
                ),
                "responsibility_note": (ghi_chu_phan_hoi or "")[:255],
            },
        )

    AuditLog.write(
        actor,
        "Khởi tạo kế hoạch sự kiện CLB",
        f"{su_kien_goc.name} ({ho_so.get_event_scope_display()})",
        note=lead_department.name,
    )
    return ho_so


def open_event_file(actor: User, event: Event, department: Department) -> ClubEventProfile:
    """Lập hồ sơ duyệt cho sự kiện công khai do một Ban tạo ở trang Sự kiện."""
    PermissionEngine.require(actor, "dept.event.manage_internal", department=department)
    ho_so = ClubEventProfile.objects.create(
        event=event, event_scope=ClubEventScope.PUBLIC_SHOW, lead_department=department,
        proposal_note=event.description, proposed_by=actor)
    EventDepartmentRole.objects.create(
        club_event=ho_so, department=department, role_type=EventDeptRoleType.LEAD)
    AuditLog.write(actor, "Lập hồ sơ duyệt sự kiện", event.name, department.name)
    return ho_so


@transaction.atomic
def propose_event(actor: User, event: Event) -> ClubEventProfile:
    """Gửi sự kiện đang chuẩn bị cho Ban Chủ nhiệm duyệt, lập hồ sơ nếu sự kiện chưa có."""
    from events.access import planning_departments

    event = Event.objects.select_for_update().get(pk=event.pk)
    if event.status != EventStatus.DRAFT:
        raise GovernanceError("Chỉ sự kiện đang chuẩn bị mới cần gửi duyệt.")
    if not event.ticket_types.filter(quota__gt=0).exists():
        raise GovernanceError("Hãy thêm ít nhất một loại vé có số lượng trước khi gửi duyệt.")
    ho_so = ClubEventProfile.objects.filter(event=event).first()
    if ho_so is None:
        ds_phong_ban = planning_departments(actor)
        if not ds_phong_ban:
            raise GovernanceError("Cần người lập kế hoạch sự kiện của một Ban gửi duyệt.")
        ho_so = open_event_file(actor, event, ds_phong_ban[0])
    return submit_club_event_for_approval(actor, ho_so)


@transaction.atomic
def submit_club_event_for_approval(
    actor: User,
    club_event: ClubEventProfile,
) -> ClubEventProfile:
    """Trưởng ban / Phó ban được ủy quyền trình đề xuất sự kiện lên cấp phê duyệt (`WF09`)."""
    if not (
        PermissionEngine.authorize(
            actor, "dept.event.manage_internal", department=club_event.lead_department
        )
        or PermissionEngine.authorize(actor, "club.event.approve")
    ):
        PermissionEngine.require(
            actor, "dept.event.manage_internal", department=club_event.lead_department
        )
    if club_event.approval_status not in (
        ClubEventApprovalStatus.DRAFT,
        ClubEventApprovalStatus.REJECTED,
    ):
        raise GovernanceError("Chỉ có thể gửi duyệt sự kiện đang ở trạng thái Nháp hoặc Từ chối.")

    club_event.approval_status = ClubEventApprovalStatus.SUBMITTED
    club_event.proposed_by = actor
    club_event.save(update_fields=["approval_status", "proposed_by", "updated_at"])
    AuditLog.write(actor, "Trình duyệt sự kiện CLB", club_event.event.name)
    for nguoi_xet in holders("club.event.approve"):
        if nguoi_xet.pk != actor.pk:
            notify_on_commit(
                nguoi_xet, NotificationKind.GOVERNANCE, f"Sự kiện chờ duyệt: {club_event.event.name}",
                f"{club_event.lead_department.name} gửi duyệt. Diễn ra "
                f"{timezone.localtime(club_event.event.starts_at):%H:%M %d/%m/%Y}.",
                url=f"/workspace/su-kien/{club_event.pk}/")
    return club_event


@transaction.atomic
def review_club_event(
    *,
    actor: User,
    club_event: ClubEventProfile,
    approved: bool,
    review_note: str = "",
    auto_publish: bool = False,
) -> ClubEventProfile:
    """
    Phê duyệt hoặc từ chối sự kiện (`WF10`, Ma trận phân quyền dòng 7):
    - `CLUB_WIDE` và `PUBLIC_SHOW`: BẮT BUỘC có quyền `club.event.approve` (Chủ nhiệm hoặc Phó CN mảng Sự kiện).
      Trưởng ban chỉ có quyền Đề xuất, gọi hàm này sẽ bị chặn `403`!
    - `DEPT_INTERNAL`: Trưởng ban chủ trì (`dept.event.manage_internal`) hoặc BCN (`club.event.approve`) duyệt.
    """
    if club_event.event_scope in (ClubEventScope.CLUB_WIDE, ClubEventScope.PUBLIC_SHOW):
        PermissionEngine.require(actor, "club.event.approve")
    else:
        if not (
            PermissionEngine.authorize(
                actor, "dept.event.manage_internal", department=club_event.lead_department
            )
            or PermissionEngine.authorize(actor, "club.event.approve")
        ):
            PermissionEngine.require(
                actor, "dept.event.manage_internal", department=club_event.lead_department
            )

    if club_event.approval_status not in (
        ClubEventApprovalStatus.DRAFT,
        ClubEventApprovalStatus.SUBMITTED,
        ClubEventApprovalStatus.UNDER_REVIEW,
    ):
        raise GovernanceError("Sự kiện không ở trạng thái chờ phê duyệt.")

    club_event.approval_status = (
        ClubEventApprovalStatus.APPROVED if approved else ClubEventApprovalStatus.REJECTED
    )
    club_event.approved_by = actor
    club_event.approved_at = timezone.now()
    club_event.review_note = (review_note or "").strip()[:255]
    club_event.save(
        update_fields=[
            "approval_status",
            "approved_by",
            "approved_at",
            "review_note",
            "updated_at",
        ]
    )

    AuditLog.write(
        actor,
        "Phê duyệt sự kiện CLB" if approved else "Từ chối đề xuất sự kiện CLB",
        club_event.event.name,
        note=club_event.review_note,
    )
    if approved and auto_publish:
        club_event = publish_club_event(actor=actor, club_event=club_event)
    if club_event.proposed_by_id and club_event.proposed_by_id != actor.pk:
        notify_on_commit(
            club_event.proposed_by, NotificationKind.GOVERNANCE,
            f"{'Đã duyệt' if approved else 'Chưa duyệt'}: {club_event.event.name}",
            club_event.review_note or (f"Trạng thái: {club_event.get_approval_status_display()}."
                                       if approved else "Hãy chỉnh lại kế hoạch rồi gửi duyệt lần nữa."),
            url=f"/workspace/su-kien/{club_event.pk}/")
    return club_event


@transaction.atomic
def publish_club_event(
    *,
    actor: User,
    club_event: ClubEventProfile,
) -> ClubEventProfile:
    """
    Ban hành chính thức sự kiện (`WF11`, `INT-01`, `BE-08`, `CF-02`, `CM-04`):
    - Gắn phiên bản chính sách RSVP hiện hành (`PolicyVersion`).
    - Chỉ `PUBLIC_SHOW` đã được duyệt mới mở `Event.visibility = PUBLIC`;
      `DEPT_INTERNAL` và `CLUB_WIDE` luôn giữ `Event.visibility = INTERNAL` (`INT-01`).
    - Nếu sự kiện có RSVP cấp CLB: khởi tạo `PENDING_RESPONSE` cho thành viên `ACTIVE`,
      và tự động gắn `EXEMPT_SUSPENDED` cho thành viên đang `SUSPENDED` để không bao giờ phạt kép (`CF-02`).
    """
    if club_event.event_scope in (ClubEventScope.CLUB_WIDE, ClubEventScope.PUBLIC_SHOW):
        PermissionEngine.require(actor, "club.event.approve")
    else:
        if not (
            PermissionEngine.authorize(
                actor, "dept.event.manage_internal", department=club_event.lead_department
            )
            or PermissionEngine.authorize(actor, "club.event.approve")
        ):
            PermissionEngine.require(
                actor, "dept.event.manage_internal", department=club_event.lead_department
            )

    if club_event.approval_status != ClubEventApprovalStatus.APPROVED:
        raise GovernanceError("Sự kiện bắt buộc phải được phê duyệt trước khi ban hành.")

    chinh_sach_xac_nhan = PolicyVersion.objects.filter(
        policy_key="CLUB_EVENT_DEFAULT_RSVP", is_current=True
    ).first()
    bay_gio = timezone.now()
    su_kien_goc = club_event.event

    club_event.approval_status = ClubEventApprovalStatus.PUBLISHED
    if su_kien_goc.effective_ends_at <= bay_gio:
        raise GovernanceError("Sự kiện đã kết thúc nên không ban hành được. Hãy sửa lại thời gian.")
    # Sự kiện nội bộ dùng xác nhận tham gia, chỉ sự kiện công khai mới cần loại vé trước khi mở.
    if club_event.event_scope == ClubEventScope.PUBLIC_SHOW and su_kien_goc.status != EventStatus.OPEN:
        if ly_do := su_kien_goc.status_block_reason(EventStatus.OPEN):
            raise GovernanceError(ly_do)
    club_event.published_at = bay_gio
    club_event.policy_version = chinh_sach_xac_nhan
    club_event.save(
        update_fields=["approval_status", "published_at", "policy_version", "updated_at"]
    )

    su_kien_goc.status = EventStatus.OPEN
    if club_event.event_scope == ClubEventScope.PUBLIC_SHOW:
        su_kien_goc.visibility = EventVisibility.PUBLIC
    else:
        su_kien_goc.visibility = EventVisibility.INTERNAL
    su_kien_goc.save(update_fields=["status", "visibility"])

    if club_event.event_scope == ClubEventScope.CLUB_WIDE or club_event.require_club_rsvp:
        ds_tu_cach = list(
            ClubMembership.objects.select_related("user").filter(
                status__in=[ClubMembershipStatus.ACTIVE, ClubMembershipStatus.SUSPENDED],
                user__is_locked=False,
            )
        )
        for cm in ds_tu_cach:
            trang_thai_ban_dau = (
                RsvpStatus.EXEMPT_SUSPENDED
                if cm.status == ClubMembershipStatus.SUSPENDED
                else RsvpStatus.PENDING_RESPONSE
            )
            diem_danh, moi_tao = EventAttendance.objects.get_or_create(
                club_event=club_event,
                user=cm.user,
                defaults={"rsvp_status": trang_thai_ban_dau},
            )
            if moi_tao and trang_thai_ban_dau == RsvpStatus.PENDING_RESPONSE:
                chu_khoa = (
                    f"Hạn phản hồi: {timezone.localtime(club_event.rsvp_freeze_at):%H:%M %d/%m/%Y}"
                    if club_event.rsvp_freeze_at
                    else "Vui lòng xác nhận tham gia"
                )
                dispatch_idempotent_reminder(
                    target_type=ReminderTargetType.EVENT_RSVP,
                    target_id=club_event.id,
                    recipient=cm.user,
                    stage=ReminderStage.ASSIGNED,
                    kind=NotificationKind.EVENT_RSVP,
                    title=f"Sự kiện CLB mới: {su_kien_goc.name}",
                    message=f"{chu_khoa} tại {su_kien_goc.location}.",
                    url=f"/workspace/su-kien/{club_event.id}/",
                    email_category="event_rsvp",
                )
    elif club_event.event_scope == ClubEventScope.DEPT_INTERNAL:
        ds_ma_ban = set(
            club_event.department_roles.values_list("department_id", flat=True)
        ) | {club_event.lead_department_id}
        thanh_vien_cua_ban = list(
            DepartmentMembership.objects.select_related("user", "user__club_membership")
            .filter(
                department_id__in=ds_ma_ban,
                status=DeptMembershipStatus.ACTIVE,
                user__is_locked=False,
                user__club_membership__status=ClubMembershipStatus.ACTIVE,
            )
        )
        nguoi_da_gap = set()
        for dm in thanh_vien_cua_ban:
            if dm.user_id in nguoi_da_gap:
                continue
            nguoi_da_gap.add(dm.user_id)
            EventAttendance.objects.get_or_create(
                club_event=club_event,
                user=dm.user,
                defaults={"rsvp_status": RsvpStatus.PENDING_RESPONSE},
            )

    AuditLog.write(
        actor,
        "Ban hành sự kiện CLB",
        su_kien_goc.name,
        note=f"Visibility={su_kien_goc.visibility}",
    )
    return club_event


@transaction.atomic
def respond_event_rsvp(
    *,
    actor: User,
    club_event: ClubEventProfile,
    attending: bool,
    decline_reason: str = "",
) -> EventAttendance:
    """Thành viên phản hồi Tham gia hoặc Xin vắng có lý do trước hạn chốt (`WF12`)."""
    cm = actor.club_membership_record if getattr(actor, "is_authenticated", False) else None
    if not cm or cm.status != ClubMembershipStatus.ACTIVE:
        raise PermissionDenied("Chỉ thành viên đang hoạt động mới được phản hồi sự kiện nội bộ.")

    if club_event.approval_status not in (
        ClubEventApprovalStatus.PUBLISHED,
        ClubEventApprovalStatus.ONGOING,
    ):
        raise GovernanceError("Sự kiện này hiện chưa nhận phản hồi.")

    if club_event.is_rsvp_frozen:
        raise GovernanceError(
            "Đã quá hạn xác nhận tham gia của sự kiện này, không thể tự thay đổi phản hồi.",
            code="RSVP_FROZEN",
        )

    ly_do_sach = (decline_reason or "").strip()
    if not attending and not ly_do_sach:
        raise GovernanceError("Khi báo vắng sự kiện cấp CLB, bạn bắt buộc phải ghi rõ lý do xin phép.")

    diem_danh, _ = EventAttendance.objects.select_for_update().get_or_create(
        club_event=club_event,
        user=actor,
        defaults={"rsvp_status": RsvpStatus.PENDING_RESPONSE},
    )
    trang_thai_truoc = diem_danh.rsvp_status
    trang_thai_moi = (
        RsvpStatus.CONFIRMED_ATTENDING if attending else RsvpStatus.DECLINED_PENDING
    )
    diem_danh.rsvp_status = trang_thai_moi
    diem_danh.decline_reason = "" if attending else ly_do_sach[:255]
    diem_danh.responded_at = timezone.now()
    diem_danh.save(update_fields=["rsvp_status", "decline_reason", "responded_at", "updated_at"])

    EventAttendanceHistory.objects.create(
        attendance=diem_danh,
        previous_rsvp_status=trang_thai_truoc,
        new_rsvp_status=trang_thai_moi,
        actor=actor,
        note=diem_danh.decline_reason or "Thành viên xác nhận tham gia",
    )
    return diem_danh


@transaction.atomic
def review_rsvp_exemption(
    *,
    actor: User,
    attendance: EventAttendance,
    exempted: bool,
    note: str = "",
) -> EventAttendance:
    """Cán bộ xét duyệt đơn xin vắng sự kiện cấp CLB (`DECLINED_EXEMPTED` vs `DECLINED_UNEXCUSED` — `BE-03`)."""
    su_kien_clb = attendance.club_event
    if not (
        PermissionEngine.authorize(actor, "club.event.configure_rsvp")
        or PermissionEngine.authorize(actor, "club.event.approve")
        or PermissionEngine.authorize(
            actor, "dept.event.manage_internal", department=su_kien_clb.lead_department
        )
    ):
        PermissionEngine.require(actor, "club.event.configure_rsvp")

    if actor.id == attendance.user_id:
        raise PermissionDenied("Không được tự phê duyệt đơn xin vắng sự kiện của chính mình.")

    truoc_do = attendance.rsvp_status
    attendance.rsvp_status = (
        RsvpStatus.DECLINED_EXEMPTED if exempted else RsvpStatus.DECLINED_UNEXCUSED
    )
    attendance.exemption_reviewed_by = actor
    attendance.exemption_reviewed_at = timezone.now()
    attendance.exemption_note = (note or "").strip()[:255]
    attendance.save(
        update_fields=[
            "rsvp_status",
            "exemption_reviewed_by",
            "exemption_reviewed_at",
            "exemption_note",
            "updated_at",
        ]
    )
    EventAttendanceHistory.objects.create(
        attendance=attendance,
        previous_rsvp_status=truoc_do,
        new_rsvp_status=attendance.rsvp_status,
        actor=actor,
        note=attendance.exemption_note,
    )

    if not exempted and su_kien_clb.event_scope == ClubEventScope.CLUB_WIDE:
        evaluate_member_discipline_thresholds(attendance.user)
    return attendance


@transaction.atomic
def freeze_event_rsvp(
    club_event: ClubEventProfile,
    actor: User | None = None,
) -> int:
    """
    Khoá sổ RSVP tại thời điểm `rsvp_freeze_at` (Quyết định `A3` & `CF-02`):
    - Thành viên đang bị `SUSPENDED` tự động chuyển sang `EXEMPT_SUSPENDED` (không bao giờ phạt kép `CF-02`).
    - Thành viên `ACTIVE` còn `PENDING_RESPONSE` chuyển sang `AUTO_COMMITTED` nếu `default_opt_out_rsvp=True`.
    """
    if actor is not None:
        if not (
            PermissionEngine.authorize(actor, "club.event.configure_rsvp")
            or PermissionEngine.authorize(actor, "club.event.approve")
            or PermissionEngine.authorize(
                actor, "dept.event.manage_internal", department=club_event.lead_department
            )
        ):
            PermissionEngine.require(actor, "club.event.configure_rsvp")

    dong_dang_cho = list(
        EventAttendance.objects.select_for_update()
        .select_related("user", "user__club_membership")
        .filter(club_event=club_event, rsvp_status=RsvpStatus.PENDING_RESPONSE)
    )
    so_tu_xac_nhan = 0
    for diem_danh in dong_dang_cho:
        cm = diem_danh.user.club_membership_record
        if not cm or cm.status != ClubMembershipStatus.ACTIVE:
            diem_danh.rsvp_status = RsvpStatus.EXEMPT_SUSPENDED
            diem_danh.save(update_fields=["rsvp_status", "updated_at"])
            EventAttendanceHistory.objects.create(
                attendance=diem_danh,
                previous_rsvp_status=RsvpStatus.PENDING_RESPONSE,
                new_rsvp_status=RsvpStatus.EXEMPT_SUSPENDED,
                actor=actor,
                note="Tự động miễn trừ vì thành viên tạm khóa hoặc không hoạt động khi chốt danh sách.",
            )
            continue

        if club_event.default_opt_out_rsvp:
            diem_danh.rsvp_status = RsvpStatus.AUTO_COMMITTED
            diem_danh.save(update_fields=["rsvp_status", "updated_at"])
            so_tu_xac_nhan += 1
            EventAttendanceHistory.objects.create(
                attendance=diem_danh,
                previous_rsvp_status=RsvpStatus.PENDING_RESPONSE,
                new_rsvp_status=RsvpStatus.AUTO_COMMITTED,
                actor=actor,
                note="Chốt danh sách theo quy định xác nhận tham gia sự kiện CLB",
            )

    if club_event.rsvp_frozen_at is None:
        club_event.rsvp_frozen_at = timezone.now()
        club_event.save(update_fields=["rsvp_frozen_at", "updated_at"])
    return so_tu_xac_nhan


@transaction.atomic
def record_member_event_checkin(
    *,
    actor: User,
    attendance: EventAttendance,
    checkin_status: str,
) -> EventAttendance:
    """Điểm danh thực tế thành viên tại sự kiện nội bộ (`PRESENT` / `LATE` / `NO_SHOW`)."""
    su_kien_clb = attendance.club_event
    if not (
        PermissionEngine.authorize(actor, "club.event.approve")
        or PermissionEngine.authorize(actor, "club.event.configure_rsvp")
        or PermissionEngine.authorize(
            actor, "dept.event.manage_internal", department=su_kien_clb.lead_department
        )
    ):
        PermissionEngine.require(
            actor, "dept.event.manage_internal", department=su_kien_clb.lead_department
        )
    if checkin_status not in CheckinStatus.values:
        raise GovernanceError("Trạng thái điểm danh không hợp lệ.")

    # CF-02: Thành viên đang tạm khoá được bảo vệ miễn trừ tuyệt đối, không ghi NO_SHOW
    if (
        attendance.rsvp_status == RsvpStatus.EXEMPT_SUSPENDED
        or attendance.user.club_status == ClubMembershipStatus.SUSPENDED
    ):
        attendance.rsvp_status = RsvpStatus.EXEMPT_SUSPENDED
        attendance.checkin_status = CheckinStatus.NOT_YET
        attendance.save(update_fields=["rsvp_status", "checkin_status", "updated_at"])
        return attendance

    attendance.checkin_status = checkin_status
    attendance.checked_in_by = actor
    attendance.checked_in_at = timezone.now()
    attendance.save(
        update_fields=["checkin_status", "checked_in_by", "checked_in_at", "updated_at"]
    )

    if (
        checkin_status == CheckinStatus.NO_SHOW
        and su_kien_clb.event_scope == ClubEventScope.CLUB_WIDE
    ):
        evaluate_member_discipline_thresholds(attendance.user)
    return attendance


# ---------------------------------------------------------------------------
# 3. CẢNH BÁO KỶ LUẬT MINH BẠCH (`> 3` VI PHẠM — CẤM TỰ KHOÁ `R04`) & KHIẾU NẠI (`WF23–WF24`)
# ---------------------------------------------------------------------------
@transaction.atomic
def evaluate_member_discipline_thresholds(target_user: User) -> list[DisciplineCase]:
    """
    Quét minh bạch số lần vi phạm của `target_user` trong kỳ theo `PolicyVersion` hiện hành (`BE-08`):
    1. Số sự kiện cấp CLB vắng không phép / No-show sau cam kết `> threshold` (mặc định `> 3`, tức từ lần thứ 4).
    2. Số nhiệm vụ sự kiện bị đánh giá Không đạt (`REJECTED`) hoặc quá hạn `> threshold` (mặc định `> 3`).

    QUY TẮC BẤT BIẾN `R04`: Chỉ tạo/cập nhật `DisciplineCase(status=FLAGGED)` kèm bằng chứng JSON,
    TUYỆT ĐỐI KHÔNG tự động khoá tài khoản hay tự động chuyển `ClubMembership` sang `SUSPENDED`!
    """
    cm = target_user.club_membership_record
    if not cm or cm.status != ClubMembershipStatus.ACTIVE:
        return []

    chinh_sach = PolicyVersion.objects.filter(
        policy_key="VIOLATION_THRESHOLD_SEMESTER", is_current=True
    ).first()
    cau_hinh = chinh_sach.config if chinh_sach else {}
    nguong = int(cau_hinh.get("warning_threshold_exceeded_after", 3))
    so_thang_xet = int(cau_hinh.get("window_months", 6))
    dau_khung = timezone.now() - timedelta(days=30 * so_thang_xet)

    vu_viec_bi_gan_co: list[DisciplineCase] = []

    # 1. Quét vi phạm chuyên cần Sự kiện cấp CLB
    diem_danh_clb = list(
        EventAttendance.objects.select_related("club_event__event")
        .filter(
            user=target_user,
            club_event__event_scope=ClubEventScope.CLUB_WIDE,
            updated_at__gte=dau_khung,
        )
    )
    vang_khong_phep = [a for a in diem_danh_clb if a.counts_as_unexcused_violation]
    if len(vang_khong_phep) > nguong:
        minh_chung = {
            "window_months": so_thang_xet,
            "threshold_exceeded_after": nguong,
            "events": [
                {
                    "club_event_id": a.club_event_id,
                    "event_name": a.club_event.event.name,
                    "rsvp_status": a.rsvp_status,
                    "checkin_status": a.checkin_status,
                }
                for a in vang_khong_phep
            ],
        }
        vu_viec = (
            DisciplineCase.objects.filter(
                target_user=target_user,
                trigger_type=DisciplineTriggerType.EVENT_ATTENDANCE_THRESHOLD,
                status__in=[DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW],
            )
            .order_by("-created_at")
            .first()
        )
        co_tao_moi = False
        if vu_viec is None:
            vu_viec = DisciplineCase.objects.create(
                target_user=target_user,
                trigger_type=DisciplineTriggerType.EVENT_ATTENDANCE_THRESHOLD,
                violation_count=len(vang_khong_phep),
                threshold_applied=nguong,
                policy_version=chinh_sach,
                summary=(
                    f"Cảnh báo chuyên cần: {len(vang_khong_phep)} lần vắng sự kiện cấp CLB không phép "
                    f"(vượt ngưỡng > {nguong} lần/kỳ). Chờ Ban Chủ nhiệm xem xét thủ công."
                ),
                evidence_snapshot=minh_chung,
                status=DisciplineStatus.FLAGGED,
            )
            co_tao_moi = True
        else:
            vu_viec.violation_count = len(vang_khong_phep)
            vu_viec.evidence_snapshot = minh_chung
            vu_viec.summary = (
                f"Cảnh báo chuyên cần: {len(vang_khong_phep)} lần vắng sự kiện cấp CLB không phép "
                f"(vượt ngưỡng > {nguong} lần/kỳ). Chờ Ban Chủ nhiệm xem xét thủ công."
            )
            vu_viec.save(update_fields=["violation_count", "evidence_snapshot", "summary", "updated_at"])

        if co_tao_moi:
            send_operational_alert(
                user=target_user,
                kind=NotificationKind.DISCIPLINE_ALERT,
                title="Cảnh báo ngưỡng chuyên cần sự kiện CLB",
                message=vu_viec.summary,
                url="/workspace/ky-luat/",
                email_category="important",
            )
            for nguoi_xet in holders("club.member.suspend_temporary"):
                if nguoi_xet.id != target_user.id:
                    send_operational_alert(
                        user=nguoi_xet,
                        kind=NotificationKind.DISCIPLINE_ALERT,
                        title=f"Hồ sơ cần Ban Chủ nhiệm xem xét: {target_user.public_name}",
                        message=vu_viec.summary,
                        url="/workspace/ky-luat/",
                    )
        vu_viec_bi_gan_co.append(vu_viec)

    # 2. Quét vi phạm nhiệm vụ gắn với Sự kiện
    viec_cua_su_kien = list(
        ClubTask.objects.filter(
            assignees__user=target_user,
            event__isnull=False,
            created_at__gte=dau_khung,
        ).distinct()
    )
    viec_vi_pham = [
        t
        for t in viec_cua_su_kien
        if t.workflow_status == TaskWorkflowStatus.REJECTED or t.is_overdue
    ]
    if len(viec_vi_pham) > nguong:
        minh_chung_viec = {
            "window_months": so_thang_xet,
            "threshold_exceeded_after": nguong,
            "tasks": [
                {
                    "task_id": t.id,
                    "title": t.title,
                    "workflow_status": t.workflow_status,
                    "is_overdue": t.is_overdue,
                }
                for t in viec_vi_pham
            ],
        }
        vu_viec_moi = (
            DisciplineCase.objects.filter(
                target_user=target_user,
                trigger_type=DisciplineTriggerType.EVENT_TASK_THRESHOLD,
                status__in=[DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW],
            )
            .order_by("-created_at")
            .first()
        )
        vu_viec_vua_tao = False
        if vu_viec_moi is None:
            vu_viec_moi = DisciplineCase.objects.create(
                target_user=target_user,
                trigger_type=DisciplineTriggerType.EVENT_TASK_THRESHOLD,
                violation_count=len(viec_vi_pham),
                threshold_applied=nguong,
                policy_version=chinh_sach,
                summary=(
                    f"Cảnh báo trách nhiệm sự kiện: {len(viec_vi_pham)} nhiệm vụ sự kiện không đạt/quá hạn "
                    f"(vượt ngưỡng > {nguong} lần/kỳ). Chờ Ban Chủ nhiệm xem xét."
                ),
                evidence_snapshot=minh_chung_viec,
                status=DisciplineStatus.FLAGGED,
            )
            vu_viec_vua_tao = True
        else:
            vu_viec_moi.violation_count = len(viec_vi_pham)
            vu_viec_moi.evidence_snapshot = minh_chung_viec
            vu_viec_moi.save(update_fields=["violation_count", "evidence_snapshot", "updated_at"])

        if vu_viec_vua_tao:
            send_operational_alert(
                user=target_user,
                kind=NotificationKind.DISCIPLINE_ALERT,
                title="Cảnh báo tiến độ nhiệm vụ sự kiện CLB",
                message=vu_viec_moi.summary,
                url="/workspace/ky-luat/",
                email_category="important",
            )
        vu_viec_bi_gan_co.append(vu_viec_moi)

    return vu_viec_bi_gan_co


@transaction.atomic
def propose_manual_discipline_case(
    *,
    actor: User,
    target_user: User,
    department: Department | None,
    summary: str,
    evidence_note: str = "",
) -> DisciplineCase:
    """Trưởng ban / Phó ban HR hoặc BCN lập hồ sơ đề xuất xem xét kỷ luật minh bạch."""
    if actor.id == target_user.id:
        raise PermissionDenied("Không thể tự lập hồ sơ kỷ luật đối với chính mình.")
    du_quyen = PermissionEngine.authorize(
        actor, "club.member.suspend_temporary", target_user=target_user
    )
    if not du_quyen and department is not None:
        du_quyen = PermissionEngine.authorize(
            actor,
            "dept.evaluation.propose",
            department=department,
            target_user=target_user,
        )
    if not du_quyen:
        if department is not None:
            PermissionEngine.require(
                actor,
                "dept.evaluation.propose",
                department=department,
                target_user=target_user,
            )
        PermissionEngine.require(
            actor, "club.member.suspend_temporary", target_user=target_user
        )

    tom_tat_sach = (summary or "").strip()
    if not tom_tat_sach:
        raise GovernanceError("Tóm tắt hồ sơ đề xuất không được để trống.")

    chinh_sach = PolicyVersion.objects.filter(
        policy_key="VIOLATION_THRESHOLD_SEMESTER", is_current=True
    ).first()
    vu_viec = DisciplineCase.objects.create(
        target_user=target_user,
        department=department,
        trigger_type=DisciplineTriggerType.MANUAL_PROPOSAL,
        violation_count=1,
        policy_version=chinh_sach,
        summary=tom_tat_sach[:255],
        evidence_snapshot={"note": (evidence_note or "").strip()},
        status=DisciplineStatus.FLAGGED,
        created_by=actor,
    )
    send_operational_alert(
        user=target_user,
        kind=NotificationKind.DISCIPLINE_ALERT,
        title="Hồ sơ xem xét tư cách thành viên mới",
        message=vu_viec.summary,
        url="/workspace/ky-luat/",
        email_category="important",
    )
    AuditLog.write(actor, "Đề xuất xem xét kỷ luật", target_user.public_name, note=vu_viec.summary)
    return vu_viec


@transaction.atomic
def resolve_discipline_case(
    *,
    actor: User,
    case: DisciplineCase,
    new_status: str,
    resolution_note: str,
    suspended_until=None,
) -> DisciplineCase:
    """
    Chủ nhiệm (hoặc Phó CN mảng Nhân sự) xem xét thủ công hồ sơ `DisciplineCase` (`WF23`, `R04`).
    Chỉ khi lãnh đạo chọn rõ `SUSPENSION_APPLIED` kèm lý do, hệ thống mới gọi `suspend_club_member`.
    """
    PermissionEngine.require(
        actor, "club.member.suspend_temporary", target_user=case.target_user
    )
    if new_status not in (
        DisciplineStatus.UNDER_REVIEW,
        DisciplineStatus.EXEMPTED_DISMISSED,
        DisciplineStatus.WARNING_ISSUED,
        DisciplineStatus.SUSPENSION_APPLIED,
    ):
        raise GovernanceError("Quyết định xử lý hồ sơ không hợp lệ.")
    ghi_chu_sach = (resolution_note or "").strip()
    if not ghi_chu_sach:
        raise GovernanceError("Bắt buộc phải ghi rõ kết luận xem xét minh bạch.")

    case.status = new_status
    case.reviewed_by = actor
    case.reviewed_at = timezone.now()
    case.resolution_note = ghi_chu_sach
    case.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "resolution_note", "updated_at"]
    )

    if new_status == DisciplineStatus.SUSPENSION_APPLIED:
        suspend_club_member(
            actor=actor,
            target_user=case.target_user,
            reason=ghi_chu_sach[:255],
            suspended_until=suspended_until,
        )

    send_operational_alert(
        user=case.target_user,
        kind=NotificationKind.DISCIPLINE_ALERT,
        title=f"Kết luận hồ sơ #{case.pk}: {case.get_status_display()}",
        message=ghi_chu_sach[:220],
        url=(
            "/taikhoan/trang-thai/"
            if new_status == DisciplineStatus.SUSPENSION_APPLIED
            else "/workspace/ky-luat/"
        ),
        email_category="important",
    )
    AuditLog.write(
        actor,
        "Xử lý hồ sơ cảnh báo kỷ luật",
        f"{case.target_user.public_name} -> {case.get_status_display()}",
        note=ghi_chu_sach[:180],
    )
    return case


@transaction.atomic
def submit_appeal(
    *,
    appellant: User,
    target_type: str,
    reason: str,
    discipline_case: DisciplineCase | None = None,
    task_review: TaskReview | None = None,
    evidence_url: str = "",
) -> Appeal:
    """
    Thành viên (kể cả đang bị tạm khoá `SUSPENDED`!) gửi đơn khiếu nại / giải trình độc lập (`WF24`, Chỉ thị 3.3).
    """
    if not appellant or not getattr(appellant, "is_authenticated", False):
        raise PermissionDenied("Bạn cần đăng nhập để gửi khiếu nại.")
    if appellant.is_locked or appellant.account_status == AccountStatus.LOCKED:
        raise PermissionDenied("Tài khoản đã bị khoá cấp hệ thống.")

    cm = appellant.club_membership_record
    if cm is None:
        raise PermissionDenied("Chức năng khiếu nại nội bộ chỉ dành cho thành viên CLB.")

    ly_do_sach = (reason or "").strip()
    if not ly_do_sach:
        raise GovernanceError("Nội dung giải trình / khiếu nại không được để trống.")
    if target_type not in AppealTargetType.values:
        raise GovernanceError("Loại khiếu nại không hợp lệ.")

    nguoi_thuc_hien_goc = None
    if target_type == AppealTargetType.TASK_REVIEW:
        if task_review is None:
            raise GovernanceError("Vui lòng chỉ định biên bản nghiệm thu cần phản hồi.")
        if not task_review.task.assignees.filter(user=appellant).exists():
            raise PermissionDenied("Bạn chỉ được phản hồi biên bản nghiệm thu nhiệm vụ của chính mình.")
        nguoi_thuc_hien_goc = task_review.reviewer
        truy_van_trung = Appeal.objects.filter(
            appellant=appellant,
            target_type=target_type,
            task_review=task_review,
            status__in=[AppealStatus.SUBMITTED, AppealStatus.UNDER_REVIEW],
        )
    elif target_type == AppealTargetType.DISCIPLINE_CASE:
        if discipline_case is None or discipline_case.target_user_id != appellant.id:
            raise PermissionDenied("Hồ sơ cảnh báo/kỷ luật không thuộc về bạn.")
        nguoi_thuc_hien_goc = discipline_case.reviewed_by or discipline_case.created_by
        truy_van_trung = Appeal.objects.filter(
            appellant=appellant,
            target_type=target_type,
            discipline_case=discipline_case,
            status__in=[AppealStatus.SUBMITTED, AppealStatus.UNDER_REVIEW],
        )
    else:
        if cm.status != ClubMembershipStatus.SUSPENDED and discipline_case is None:
            raise GovernanceError("Tư cách thành viên của bạn hiện không bị tạm khoá.")
        dinh_chi_moi_nhat = (
            MemberLifecycleEvent.objects.filter(
                user=appellant, event_type=LifecycleEventType.SUSPENDED
            )
            .order_by("-created_at", "-id")
            .first()
        )
        nguoi_thuc_hien_goc = (
            (discipline_case.reviewed_by if discipline_case else None)
            or (dinh_chi_moi_nhat.actor if dinh_chi_moi_nhat else None)
        )
        truy_van_trung = Appeal.objects.filter(
            appellant=appellant,
            target_type=AppealTargetType.MEMBERSHIP_SUSPENSION,
            status__in=[AppealStatus.SUBMITTED, AppealStatus.UNDER_REVIEW],
        )

    if truy_van_trung.exists():
        raise GovernanceError("Bạn đang có một đơn khiếu nại cùng nội dung chờ thụ lý.")

    dia_chi_an_toan = clean_evidence_url(evidence_url)
    khieu_nai = Appeal.objects.create(
        appellant=appellant,
        target_type=target_type,
        discipline_case=discipline_case,
        task_review=task_review,
        original_actor=nguoi_thuc_hien_goc,
        reason=ly_do_sach,
        evidence_url=dia_chi_an_toan,
    )

    for nguoi_xet in holders("club.member.suspend_temporary"):
        if nguoi_xet.id != appellant.id:
            send_operational_alert(
                user=nguoi_xet,
                kind=NotificationKind.APPEAL_UPDATE,
                title=f"Đơn khiếu nại mới từ {appellant.public_name}",
                message=f"[{khieu_nai.get_target_type_display()}] {ly_do_sach[:140]}",
                url="/workspace/ky-luat/",
            )

    AuditLog.write(
        appellant,
        "Gửi đơn khiếu nại / giải trình",
        khieu_nai.get_target_type_display(),
        note=ly_do_sach[:160],
    )
    return khieu_nai


@transaction.atomic
def adjudicate_appeal(
    *,
    actor: User,
    appeal: Appeal,
    decision_status: str,
    decision_note: str,
) -> Appeal:
    """
    Thụ lý & phán quyết độc lập đơn khiếu nại (`WF24`, `INV-03`):
    - Cấm người gửi tự giải quyết đơn của mình.
    - Cấm người ra quyết định ban đầu (`original_actor`) tự phán quyết đơn khiếu nại về quyết định đó
      (trừ trường hợp Admin Server can thiệp kỹ thuật tối cao).
    - Nếu `OVERTURNED` đối với quyết định tạm khoá: tự động khôi phục `ClubMembership` về `ACTIVE`!
    """
    if appeal.target_type == AppealTargetType.TASK_REVIEW:
        if not (
            PermissionEngine.authorize(
                actor, "club.dept.supervise_ops", target_user=appeal.appellant
            )
            or PermissionEngine.authorize(
                actor, "club.member.suspend_temporary", target_user=appeal.appellant
            )
        ):
            PermissionEngine.require(
                actor, "club.dept.supervise_ops", target_user=appeal.appellant
            )
    else:
        PermissionEngine.require(
            actor, "club.member.suspend_temporary", target_user=appeal.appellant
        )

    if actor.id == appeal.appellant_id:
        raise PermissionDenied("Không thể tự giải quyết đơn khiếu nại của chính mình.")

    if (
        appeal.original_actor_id is not None
        and actor.id == appeal.original_actor_id
        and not getattr(actor, "is_server_admin", False)
    ):
        raise PermissionDenied(
            "Người ra quyết định ban đầu không được tự phán quyết đơn khiếu nại về chính quyết định đó."
        )

    if decision_status not in (
        AppealStatus.UNDER_REVIEW,
        AppealStatus.UPHELD,
        AppealStatus.OVERTURNED,
    ):
        raise GovernanceError("Trạng thái giải quyết khiếu nại không hợp lệ.")
    if appeal.status in (AppealStatus.UPHELD, AppealStatus.OVERTURNED):
        raise GovernanceError("Đơn khiếu nại này đã có phán quyết cuối cùng.")

    ghi_chu_sach = (decision_note or "").strip()
    if not ghi_chu_sach:
        raise GovernanceError("Bắt buộc ghi rõ lý do và căn cứ giải quyết khiếu nại.")

    appeal.status = decision_status
    appeal.decided_by = actor
    appeal.decided_at = timezone.now()
    appeal.decision_note = ghi_chu_sach
    appeal.save(
        update_fields=["status", "decided_by", "decided_at", "decision_note", "updated_at"]
    )

    if decision_status == AppealStatus.OVERTURNED:
        if (
            appeal.target_type == AppealTargetType.MEMBERSHIP_SUSPENSION
            or (
                appeal.discipline_case
                and appeal.discipline_case.status == DisciplineStatus.SUSPENSION_APPLIED
            )
        ) and appeal.appellant.club_status == ClubMembershipStatus.SUSPENDED:
            restore_club_member(
                actor=actor,
                target_user=appeal.appellant,
                reason=f"Chấp nhận khiếu nại #{appeal.pk}: {ghi_chu_sach[:180]}",
            )
        if appeal.discipline_case is not None:
            appeal.discipline_case.status = DisciplineStatus.EXEMPTED_DISMISSED
            appeal.discipline_case.resolution_note = (
                f"Được huỷ/miễn trừ qua đơn khiếu nại #{appeal.pk}: {ghi_chu_sach}"
            )
            appeal.discipline_case.save(
                update_fields=["status", "resolution_note", "updated_at"]
            )
        if (
            appeal.target_type == AppealTargetType.TASK_REVIEW
            and appeal.task_review is not None
        ):
            # Giữ nguyên biên bản cũ trong sổ cái bất biến, mở lại trạng thái task để chấm lại độc lập
            viec = appeal.task_review.task
            viec.workflow_status = TaskWorkflowStatus.UNDER_REVIEW
            viec.completed_at = None
            viec.save(update_fields=["workflow_status", "completed_at", "updated_at"])

    send_operational_alert(
        user=appeal.appellant,
        kind=NotificationKind.APPEAL_UPDATE,
        title=f"Kết quả khiếu nại #{appeal.pk}: {appeal.get_status_display()}",
        message=ghi_chu_sach[:220],
        url=(
            "/workspace/"
            if appeal.appellant.club_status == ClubMembershipStatus.ACTIVE
            else "/taikhoan/trang-thai/"
        ),
        email_category="important",
    )
    AuditLog.write(
        actor,
        "Phán quyết đơn khiếu nại",
        f"Đơn #{appeal.pk} ({appeal.appellant.public_name}) -> {appeal.get_status_display()}",
        note=ghi_chu_sach[:160],
    )
    return appeal


# ---------------------------------------------------------------------------
# 4. THÔNG BÁO CHÍNH THỨC CLB & TIẾN TRÌNH NHẮC VIỆC CHỦ ĐỘNG (MỤC 3.5)
# ---------------------------------------------------------------------------
@transaction.atomic
def broadcast_announcement(
    *,
    actor: User,
    title: str,
    content: str,
    department: Department | None = None,
    is_pinned: bool = False,
    send_email: bool = False,
) -> ClubAnnouncement:
    """Phát bản tin thông báo điều hành chính thức toàn CLB hoặc trong phạm vi một Ban."""
    if department is None:
        PermissionEngine.require(actor, "club.announcement.publish")
        ds_nguoi_nhan = [
            cm.user
            for cm in ClubMembership.objects.select_related("user").filter(
                status=ClubMembershipStatus.ACTIVE,
                user__is_locked=False,
            )
        ]
    else:
        if not (
            PermissionEngine.authorize(
                actor, "dept.event.manage_internal", department=department
            )
            or PermissionEngine.authorize(actor, "club.announcement.publish")
        ):
            PermissionEngine.require(
                actor, "dept.event.manage_internal", department=department
            )
        ds_nguoi_nhan = [
            dm.user
            for dm in DepartmentMembership.objects.select_related("user", "user__club_membership").filter(
                department=department,
                status=DeptMembershipStatus.ACTIVE,
                user__is_locked=False,
                user__club_membership__status=ClubMembershipStatus.ACTIVE,
            )
        ]

    tieu_de_sach = (title or "").strip()
    noi_dung_sach = (content or "").strip()
    if not tieu_de_sach or not noi_dung_sach:
        raise GovernanceError("Tiêu đề và nội dung thông báo không được để trống.")

    thong_bao_chung = ClubAnnouncement.objects.create(
        title=tieu_de_sach[:160],
        content=noi_dung_sach,
        department=department,
        is_pinned=is_pinned,
        send_email=send_email,
        published_by=actor,
        recipient_count=len(ds_nguoi_nhan),
    )

    dia_chi_dich = (
        f"/workspace/ban/{department.slug}/" if department is not None else "/workspace/"
    )
    if send_email:
        for u in ds_nguoi_nhan:
            send_operational_alert(
                user=u,
                kind=NotificationKind.ANNOUNCEMENT,
                title=thong_bao_chung.title,
                message=noi_dung_sach[:220],
                url=dia_chi_dich,
                email_category="important",
            )
    else:
        notify_many(
            ds_nguoi_nhan,
            kind=NotificationKind.ANNOUNCEMENT,
            title=thong_bao_chung.title,
            message=noi_dung_sach[:220],
            url=dia_chi_dich,
        )

    ten_pham_vi = department.name if department is not None else "Toàn CLB"
    AuditLog.write(actor, "Phát thông báo chính thức", f"[{ten_pham_vi}] {thong_bao_chung.title}")
    return thong_bao_chung


def run_proactive_operations_cycle(now=None) -> dict:
    """
    Chu trình tự động định kỳ (Chỉ thị 3.5 & `DB-06` Idempotent Reminders):
    1. Khoá sổ RSVP các sự kiện cấp CLB đã tới `rsvp_freeze_at` (`freeze_event_rsvp`).
    2. Gửi nhắc hạn `T_48H`, `T_12H`, `OVERDUE` cho các `ClubTask` đang thực hiện (chống gửi trùng 100%).
    3. Gửi nhắc phản hồi `T_48H`, `T_12H` cho thành viên chưa trả lời RSVP sự kiện CLB.
    4. Quét cảnh báo vượt ngưỡng `> 3` vi phạm (`evaluate_member_discipline_thresholds`).
    """
    moc_hien_tai = now or timezone.now()
    su_kien_da_khoa = 0
    thanh_vien_tu_xac_nhan = 0
    nhac_viec_da_gui = 0
    nhac_xac_nhan_da_gui = 0
    so_vu_viec_gan_co = 0

    su_kien_den_han = list(
        ClubEventProfile.objects.select_related("event").filter(
            approval_status__in=[
                ClubEventApprovalStatus.PUBLISHED,
                ClubEventApprovalStatus.ONGOING,
            ],
            rsvp_freeze_at__isnull=False,
            rsvp_freeze_at__lte=moc_hien_tai,
            rsvp_frozen_at__isnull=True,
        )
    )
    for ce in su_kien_den_han:
        thanh_vien_tu_xac_nhan += freeze_event_rsvp(ce, actor=None)
        su_kien_da_khoa += 1

    # Nhắc deadline công việc CLB
    ds_viec_dang_mo = list(
        ClubTask.objects.select_related("department")
        .prefetch_related("assignees__user")
        .exclude(
            workflow_status__in=[
                TaskWorkflowStatus.SUBMITTED,
                TaskWorkflowStatus.UNDER_REVIEW,
                TaskWorkflowStatus.APPROVED,
                TaskWorkflowStatus.REJECTED,
                TaskWorkflowStatus.CANCELLED,
            ]
        )
    )
    for viec in ds_viec_dang_mo:
        do_lech = viec.deadline - moc_hien_tai
        giai_doan = None
        ten_giai_doan = ""
        if do_lech.total_seconds() < 0:
            giai_doan = ReminderStage.OVERDUE
            ten_giai_doan = "đã quá hạn hoàn thành"
        elif do_lech <= timedelta(hours=12):
            giai_doan = ReminderStage.T_12H
            ten_giai_doan = "còn dưới 12 giờ nữa đến hạn"
        elif do_lech <= timedelta(hours=48):
            giai_doan = ReminderStage.T_48H
            ten_giai_doan = "còn dưới 48 giờ nữa đến hạn"

        if giai_doan is not None:
            for a in viec.assignees.all():
                if not a.is_active:
                    continue
                if dispatch_idempotent_reminder(
                    target_type=ReminderTargetType.CLUB_TASK,
                    target_id=viec.id,
                    recipient=a.user,
                    stage=giai_doan,
                    kind=NotificationKind.TASK_DEADLINE,
                    title=f"Nhắc hạn nhiệm vụ: {viec.title}",
                    message=f"Nhiệm vụ tại {viec.department.name} {ten_giai_doan}.",
                    url=f"/workspace/cong-viec/{viec.id}/",
                    email_category="task_deadline",
                ):
                    nhac_viec_da_gui += 1

    # Nhắc phản hồi RSVP sự kiện cấp CLB trước hạn chốt
    su_kien_can_xac_nhan = list(
        ClubEventProfile.objects.select_related("event").filter(
            approval_status=ClubEventApprovalStatus.PUBLISHED,
            rsvp_freeze_at__gt=moc_hien_tai,
            rsvp_frozen_at__isnull=True,
        )
    )
    for ce in su_kien_can_xac_nhan:
        do_lech = ce.rsvp_freeze_at - moc_hien_tai
        giai_doan = None
        if do_lech <= timedelta(hours=12):
            giai_doan = ReminderStage.T_12H
        elif do_lech <= timedelta(hours=48):
            giai_doan = ReminderStage.T_48H
        if giai_doan is not None:
            diem_danh_cho = list(
                ce.attendances.select_related("user").filter(
                    rsvp_status=RsvpStatus.PENDING_RESPONSE
                )
            )
            for diem_danh in diem_danh_cho:
                if dispatch_idempotent_reminder(
                    target_type=ReminderTargetType.EVENT_RSVP,
                    target_id=ce.id,
                    recipient=diem_danh.user,
                    stage=giai_doan,
                    kind=NotificationKind.EVENT_RSVP,
                    title=f"Nhắc xác nhận tham gia: {ce.event.name}",
                    message=(
                        f"Vui lòng xác nhận Tham gia hoặc Xin phép trước "
                        f"{timezone.localtime(ce.rsvp_freeze_at):%H:%M %d/%m/%Y}."
                    ),
                    url=f"/workspace/su-kien/{ce.id}/",
                    email_category="event_rsvp",
                ):
                    nhac_xac_nhan_da_gui += 1

    # Quét ngưỡng cảnh báo chuyên cần (> 3 lần/kỳ)
    for cm in ClubMembership.objects.select_related("user").filter(
        status=ClubMembershipStatus.ACTIVE
    ):
        ds_vu_viec = evaluate_member_discipline_thresholds(cm.user)
        so_vu_viec_gan_co += len(ds_vu_viec)

    # Phase 3: Nhắc lịch đào tạo & lịch tập Band (`T_48H`, `T_12H`)
    from organization.sync import best_effort
    from programs.services import dispatch_training_and_practice_reminders

    thong_ke_chuong_trinh = best_effort("nhắc lịch đào tạo và lịch tập", dispatch_training_and_practice_reminders,
                                        ref_now=moc_hien_tai) or {}
    nhac_hoc_da_gui = thong_ke_chuong_trinh.get("training_reminders_sent", 0)
    nhac_tap_da_gui = thong_ke_chuong_trinh.get("practice_reminders_sent", 0)

    return {
        "frozen_events": su_kien_da_khoa,
        "auto_committed_members": thanh_vien_tu_xac_nhan,
        "task_reminders_sent": nhac_viec_da_gui,
        "rsvp_reminders_sent": nhac_xac_nhan_da_gui,
        "training_reminders_sent": nhac_hoc_da_gui,
        "practice_reminders_sent": nhac_tap_da_gui,
        "flagged_cases_checked": so_vu_viec_gan_co,
    }
