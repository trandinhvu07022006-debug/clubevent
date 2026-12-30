"""
Tầng Nghiệp vụ Phase 5: Đánh giá 7 Tiêu chí, Phản hồi (`BE-06`) & Vinh danh.

Ranh giới quyền:
- Lập nháp: `dept.evaluation.propose` (Trưởng ban, Phó ban có gói HR) trong ĐÚNG Ban; hoặc `club.evaluation.finalize`.
- Chốt: `dept.evaluation.finalize` (chỉ Trưởng ban — Phó ban bị Hard Ceiling) hoặc `club.evaluation.finalize`.
- `INV-03`: không tự đánh giá / tự chốt / tự xác nhận vinh danh cho chính mình.
- `INV-04`: Cố vấn không có bất kỳ quyền ghi nào, không xem điểm cá nhân.
- Ban A không bao giờ thấy phiếu đánh giá Ban B của thành viên đa Ban.
"""
from __future__ import annotations

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, User
from notifications.models import NotificationKind
from notifications.services import notify_on_commit
from organization.models import (
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    SkillVerificationStatus,
    UserSkill,
)
from organization.permissions import PermissionEngine
from organization.services import GovernanceError
from programs.services import _is_pure_advisor

from .models import (
    EvaluationCriterion,
    EvaluationCriterionScore,
    EvaluationCycle,
    EvaluationCycleStatus,
    EvaluationResponse,
    EvaluationStatus,
    MemberEvaluation,
    MemberRecognition,
    OverallRating,
    RecognitionScope,
    RecognitionStatus,
)


# ---------------------------------------------------------------------------
# Quyền hạn
# ---------------------------------------------------------------------------
def can_draft_in_department(actor: User, department: Department) -> bool:
    if _is_pure_advisor(actor):
        return False
    return PermissionEngine.authorize(
        actor, "dept.evaluation.propose", department=department
    ) or PermissionEngine.authorize(actor, "club.evaluation.finalize")


def can_finalize_in_department(actor: User, department: Department, target_user=None) -> bool:
    if _is_pure_advisor(actor):
        return False
    return PermissionEngine.authorize(
        actor, "dept.evaluation.finalize", department=department, target_user=target_user
    ) or PermissionEngine.authorize(actor, "club.evaluation.finalize", target_user=target_user)


def can_view_evaluation(actor: User, ev: MemberEvaluation) -> bool:
    if not actor or not getattr(actor, "is_authenticated", False):
        return False
    if ev.member_id == actor.pk:
        return ev.status == EvaluationStatus.CONFIRMED
    return can_draft_in_department(actor, ev.department)


def reviewable_departments(actor: User) -> list[Department]:
    return [d for d in Department.objects.filter(is_active=True) if can_draft_in_department(actor, d)]


def visible_evaluations_qs(actor: User):
    ds_ban = reviewable_departments(actor)
    return MemberEvaluation.objects.select_related(
        "cycle", "member", "department", "drafted_by", "finalized_by"
    ).filter(department__in=ds_ban)


# ---------------------------------------------------------------------------
# Kỳ đánh giá & Số liệu tự động
# ---------------------------------------------------------------------------
def get_current_cycle() -> EvaluationCycle | None:
    return EvaluationCycle.objects.filter(status=EvaluationCycleStatus.OPEN).order_by("-starts_on").first()


def ensure_cycle(actor: User | None, *, code: str, name: str, starts_on, ends_on, response_deadline=None) -> EvaluationCycle:
    dot, _ = EvaluationCycle.objects.get_or_create(
        code=code,
        defaults={
            "name": name,
            "starts_on": starts_on,
            "ends_on": ends_on,
            "response_deadline": response_deadline,
            "created_by": actor,
        },
    )
    return dot


def create_cycle(actor: User, *, code: str, name: str, starts_on, ends_on, response_deadline=None) -> EvaluationCycle:
    """Mở kỳ đánh giá mới; ngày kết thúc phải sau ngày bắt đầu."""
    PermissionEngine.require(actor, "club.evaluation.finalize")
    if not code or not name or not starts_on or not ends_on:
        raise GovernanceError("Vui lòng nhập đủ mã kỳ, tên kỳ và khoảng thời gian.")
    if ends_on < starts_on:
        raise GovernanceError("Ngày kết thúc phải sau ngày bắt đầu.")
    if EvaluationCycle.objects.filter(code=code).exists():
        raise GovernanceError(f"Mã kỳ '{code}' đã tồn tại.")
    dot = EvaluationCycle.objects.create(
        code=code.strip()[:32],
        name=name.strip()[:160],
        starts_on=starts_on,
        ends_on=ends_on,
        response_deadline=response_deadline,
        created_by=actor,
    )
    AuditLog.write(actor, "Mở kỳ đánh giá", dot.code, dot.name)
    return dot


def close_cycle(actor: User, cycle: EvaluationCycle) -> EvaluationCycle:
    PermissionEngine.require(actor, "club.evaluation.finalize")
    cycle.status = EvaluationCycleStatus.CLOSED
    cycle.save(update_fields=["status"])
    AuditLog.write(actor, "Khoá kỳ đánh giá", cycle.code, "")
    return cycle


def compute_member_dept_telemetry(member: User, department: Department, cycle: EvaluationCycle) -> dict:
    """Thu thập số liệu hoạt động Phase 2/3 của thành viên trong phạm vi ĐÚNG một Ban."""
    from operations.models import CheckinStatus, ClubTaskAssignee, EventAttendance, TaskWorkflowStatus
    from programs.models import (
        PracticeParticipant,
        PracticeResponseStatus,
        TrainingEnrollment,
        TrainingEnrollmentStatus,
    )

    bat_dau, ket_thuc = cycle.starts_on, cycle.ends_on
    ds_phan_cong = ClubTaskAssignee.objects.filter(user=member, task__department=department).filter(
        Q(task__deadline__isnull=True) | Q(task__deadline__date__range=(bat_dau, ket_thuc))
    )
    tong_so_viec = ds_phan_cong.count()
    so_viec_duoc_duyet = ds_phan_cong.filter(task__workflow_status=TaskWorkflowStatus.APPROVED).count()
    bay_gio = timezone.now()
    so_viec_tre_han = (
        ds_phan_cong.exclude(
            task__workflow_status__in=[
                TaskWorkflowStatus.APPROVED,
                TaskWorkflowStatus.REJECTED,
                TaskWorkflowStatus.CANCELLED,
            ]
        )
        .filter(task__deadline__lt=bay_gio)
        .count()
    )

    cac_diem_danh = EventAttendance.objects.filter(
        user=member,
        club_event__lead_department=department,
        club_event__event__starts_at__date__range=(bat_dau, ket_thuc),
    )
    tong_su_kien = cac_diem_danh.count()
    so_su_kien_co_mat = cac_diem_danh.filter(checkin_status__in=[CheckinStatus.PRESENT, CheckinStatus.LATE]).count()
    so_su_kien_vang = cac_diem_danh.filter(checkin_status=CheckinStatus.NO_SHOW).count()

    ds_phan = PracticeParticipant.objects.filter(
        user=member, session__department=department, session__starts_at__date__range=(bat_dau, ket_thuc)
    )
    tong_buoi_tap = ds_phan.count()
    so_buoi_tap_da_du = ds_phan.filter(response_status=PracticeResponseStatus.ATTENDED).count()

    ds_ghi_danh = TrainingEnrollment.objects.filter(user=member, course__department=department)
    dao_tao_da_ghi_danh = ds_ghi_danh.exclude(status=TrainingEnrollmentStatus.DROPPED).count()
    dao_tao_hoan_thanh = ds_ghi_danh.filter(status=TrainingEnrollmentStatus.COMPLETED).count()

    ky_nang_da_xac_nhan = UserSkill.objects.filter(
        user=member, verification_status=SkillVerificationStatus.VERIFIED
    ).count()

    return {
        "tasks_total": tong_so_viec,
        "tasks_approved": so_viec_duoc_duyet,
        "tasks_overdue": so_viec_tre_han,
        "events_total": tong_su_kien,
        "events_present": so_su_kien_co_mat,
        "events_no_show": so_su_kien_vang,
        "practice_total": tong_buoi_tap,
        "practice_attended": so_buoi_tap_da_du,
        "training_enrolled": dao_tao_da_ghi_danh,
        "training_completed": dao_tao_hoan_thanh,
        "verified_skills": ky_nang_da_xac_nhan,
        "computed_at": timezone.now().isoformat(),
    }


def _auto_evidence(criterion: str, t: dict) -> str:
    """Viết câu bằng chứng cho từng tiêu chí từ số liệu thật; tiêu chí định tính thì để người đánh giá nhận xét."""
    if criterion == EvaluationCriterion.TASK_COMPLETION:
        return f"{t['tasks_approved']}/{t['tasks_total']} nhiệm vụ được duyệt hoàn thành · {t['tasks_overdue']} đang quá hạn"
    if criterion == EvaluationCriterion.ATTENDANCE:
        return f"Có mặt {t['events_present']}/{t['events_total']} sự kiện Ban · {t['events_no_show']} vắng không phép"
    if criterion == EvaluationCriterion.PROFESSIONAL_SKILL:
        return f"{t['verified_skills']} kỹ năng chuyên môn đã được xác minh"
    if criterion == EvaluationCriterion.TRAINING_GROWTH:
        return (
            f"Tập luyện {t['practice_attended']}/{t['practice_total']} buổi · "
            f"hoàn thành {t['training_completed']}/{t['training_enrolled']} khoá đào tạo"
        )
    return "Nhận định định tính của cán bộ Ban"


# ---------------------------------------------------------------------------
# Lập nháp & Chốt đánh giá
# ---------------------------------------------------------------------------
def _clean_rating(value) -> int:
    try:
        v = int(value)
    except (TypeError, ValueError) as exc:
        raise GovernanceError("Mức đánh giá tiêu chí phải là số từ 1 đến 5.") from exc
    if v < 1 or v > 5:
        raise GovernanceError("Mức đánh giá tiêu chí phải trong khoảng 1 đến 5.")
    return v


@transaction.atomic
def create_or_update_evaluation_draft(
    actor: User,
    *,
    cycle: EvaluationCycle,
    member: User,
    department: Department,
    criteria: dict | None = None,
    comments: dict | None = None,
    overall_rating: str = "",
    strengths: str = "",
    growth_areas: str = "",
    development_plan: str = "",
) -> MemberEvaluation:
    """Lập hoặc sửa bản nháp phiếu đánh giá kèm số liệu hoạt động mới nhất.
    Không ai được lập phiếu cho chính mình, và phiếu đã chốt thì không sửa được nữa.
    """
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if member.pk == actor.pk:
        raise PermissionDenied("Không được tự lập phiếu đánh giá cho chính mình.")
    if not can_draft_in_department(actor, department):
        raise PermissionDenied(f"Bạn không có quyền lập đánh giá trong {department.name}.")
    if not cycle.is_open:
        raise GovernanceError("Kỳ đánh giá đã khoá, không thể chỉnh sửa.")
    if not DepartmentMembership.objects.filter(
        user=member, department=department, status=DeptMembershipStatus.ACTIVE
    ).exists():
        raise GovernanceError(f"{member.public_name} không phải thành viên đang sinh hoạt tại {department.name}.")
    if overall_rating and overall_rating not in OverallRating.values:
        raise GovernanceError("Nhận định tổng quát không hợp lệ.")

    ev = (
        MemberEvaluation.objects.select_for_update()
        .filter(cycle=cycle, member=member, department=department)
        .first()
    )
    if ev is not None and ev.status != EvaluationStatus.DRAFT:
        raise GovernanceError("Phiếu đánh giá đã được chốt, không thể chỉnh sửa.")

    telemetry = compute_member_dept_telemetry(member, department, cycle)
    if ev is None:
        ev = MemberEvaluation(cycle=cycle, member=member, department=department, drafted_by=actor)
    ev.telemetry_snapshot = telemetry
    ev.overall_rating = overall_rating or ev.overall_rating
    ev.strengths = (strengths or ev.strengths or "").strip()
    ev.growth_areas = (growth_areas or ev.growth_areas or "").strip()
    ev.development_plan = (development_plan or ev.development_plan or "").strip()
    ev.drafted_by = actor
    ev.save()

    criteria = criteria or {}
    comments = comments or {}
    for ma in EvaluationCriterion.values:
        diem, _ = EvaluationCriterionScore.objects.get_or_create(evaluation=ev, criterion=ma)
        if ma in criteria and criteria[ma] not in (None, ""):
            diem.rating_level = _clean_rating(criteria[ma])
        if ma in comments:
            diem.comment = (comments.get(ma) or "").strip()[:500]
        diem.auto_evidence = _auto_evidence(ma, telemetry)[:255]
        diem.save()

    AuditLog.write(actor, "Lập/cập nhật nháp đánh giá", member, f"{cycle.code} · {department.name}")
    return ev


@transaction.atomic
def finalize_evaluation(actor: User, ev: MemberEvaluation) -> MemberEvaluation:
    """Chốt phiếu đánh giá và báo cho thành viên.
    Điều kiện: kỳ còn mở, đủ 7 tiêu chí, có nhận định chung, và người chốt không phải người được đánh giá.
    """
    ev = MemberEvaluation.objects.select_for_update().select_related("cycle", "member", "department").get(pk=ev.pk)
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if ev.member_id == actor.pk:
        raise PermissionDenied("Không được tự chốt đánh giá của chính mình.")
    if not can_finalize_in_department(actor, ev.department, target_user=ev.member):
        raise PermissionDenied(
            f"Chỉ Trưởng ban {ev.department.name} hoặc Ban Chủ nhiệm phụ trách nhân sự mới được chốt đánh giá."
        )
    if ev.status != EvaluationStatus.DRAFT:
        raise GovernanceError("Phiếu đánh giá này đã được chốt trước đó.")
    if not ev.cycle.is_open:
        raise GovernanceError("Kỳ đánh giá đã khoá.")
    if not ev.overall_rating:
        raise GovernanceError("Vui lòng chọn nhận định tổng quát trước khi chốt.")
    if ev.criterion_scores.count() < len(EvaluationCriterion.values):
        raise GovernanceError("Phiếu chưa có đủ 7 tiêu chí đánh giá.")

    ev.status = EvaluationStatus.CONFIRMED
    ev.finalized_by = actor
    ev.finalized_at = timezone.now()
    ev.save(update_fields=["status", "finalized_by", "finalized_at", "updated_at"])
    AuditLog.write(actor, "Chốt đánh giá thành viên", ev.member, f"{ev.cycle.code} · {ev.department.name}")
    notify_on_commit(
        ev.member,
        NotificationKind.EVALUATION,
        f"Phiếu đánh giá {ev.cycle.code} · {ev.department.name}",
        "Ban đã gửi nhận xét phát triển cá nhân cho bạn. Bạn có thể phản hồi trực tiếp trên phiếu.",
        url=reverse("evaluations:detail", kwargs={"pk": ev.pk}),
    )
    return ev


@transaction.atomic
def submit_evaluation_response(actor: User, ev: MemberEvaluation, message: str) -> EvaluationResponse:
    """`BE-06`: Phản hồi nhẹ nhàng hai chiều (không phải Khiếu nại)."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if ev.status != EvaluationStatus.CONFIRMED:
        raise GovernanceError("Chỉ phản hồi trên phiếu đánh giá đã chốt.")
    if not ev.cycle.is_open:
        raise GovernanceError("Kỳ đánh giá đã khoá. Không thể gửi thêm phản hồi.")
    han_chot = ev.cycle.response_deadline
    la_thanh_vien = ev.member_id == actor.pk
    if la_thanh_vien:
        if han_chot and timezone.localdate() > han_chot:
            raise GovernanceError("Đã quá hạn gửi phản hồi cho kỳ đánh giá này.")
    elif not can_draft_in_department(actor, ev.department):
        raise PermissionDenied("Bạn không có quyền phản hồi trên phiếu đánh giá này.")
    van_ban_thuan = (message or "").strip()
    if not van_ban_thuan:
        raise GovernanceError("Nội dung phản hồi không được để trống.")
    phan_hoi_ngan = EvaluationResponse.objects.create(
        evaluation=ev, author=actor, is_member_response=la_thanh_vien, message=van_ban_thuan[:3000]
    )
    if la_thanh_vien:
        AuditLog.write(actor, "Phản hồi phiếu đánh giá", ev.department.name, ev.cycle.code)
        if ev.finalized_by_id and ev.finalized_by_id != actor.pk:
            notify_on_commit(
                ev.finalized_by,
                NotificationKind.EVALUATION,
                f"{actor.public_name} phản hồi phiếu đánh giá",
                van_ban_thuan[:200],
                url=reverse("evaluations:detail", kwargs={"pk": ev.pk}),
            )
    else:
        notify_on_commit(
            ev.member,
            NotificationKind.EVALUATION,
            f"Cán bộ {ev.department.name} trả lời phản hồi của bạn",
            van_ban_thuan[:200],
            url=reverse("evaluations:detail", kwargs={"pk": ev.pk}),
        )
    return phan_hoi_ngan


# ---------------------------------------------------------------------------
# Vinh danh (tách biệt khỏi điểm số)
# ---------------------------------------------------------------------------
@transaction.atomic
def nominate_recognition(
    actor: User,
    *,
    recipient: User,
    title: str,
    citation: str,
    scope: str = RecognitionScope.DEPARTMENT,
    department: Department | None = None,
    cycle: EvaluationCycle | None = None,
    is_public: bool = False,
) -> MemberRecognition:
    """Gửi đề cử vinh danh cho người khác, trong Ban hoặc toàn CLB tùy quyền."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if recipient.pk == actor.pk:
        raise PermissionDenied("Không được tự đề cử vinh danh cho chính mình.")
    if scope not in RecognitionScope.values:
        raise GovernanceError("Phạm vi vinh danh không hợp lệ.")
    if scope == RecognitionScope.DEPARTMENT:
        if department is None or not can_draft_in_department(actor, department):
            raise PermissionDenied("Bạn không có quyền đề cử vinh danh trong Ban này.")
    elif not (
        PermissionEngine.authorize(actor, "club.evaluation.finalize")
        or any(can_draft_in_department(actor, d) for d in Department.objects.filter(is_active=True))
    ):
        raise PermissionDenied("Bạn không có quyền đề cử vinh danh cấp CLB.")
    if not (title or "").strip() or not (citation or "").strip():
        raise GovernanceError("Vui lòng nhập danh hiệu và lời vinh danh.")
    ghi_nhan = MemberRecognition.objects.create(
        recipient=recipient,
        scope=scope,
        department=department,
        cycle=cycle,
        title=title.strip()[:160],
        citation=citation.strip(),
        is_public=bool(is_public),
        proposed_by=actor,
    )
    AuditLog.write(actor, "Đề cử vinh danh", recipient, ghi_nhan.title)
    return ghi_nhan


def can_verify_recognition(actor: User, rec: MemberRecognition, *, _preloaded=None) -> bool:
    """Có thẩm quyền xử lý đề cử này. Người được đề cử không bao giờ tự xử lý."""
    if rec.recipient_id == actor.pk or _is_pure_advisor(actor):
        return False
    if PermissionEngine.authorize(actor, "club.evaluation.finalize", target_user=rec.recipient, _preloaded=_preloaded):
        return True
    return (rec.scope == RecognitionScope.DEPARTMENT and rec.department_id is not None
            and PermissionEngine.authorize(actor, "dept.evaluation.finalize", department=rec.department,
                                           target_user=rec.recipient, _preloaded=_preloaded))


def recognitions_for(actor: User, limit: int = 20) -> list[MemberRecognition]:
    """Vinh danh đã xác nhận cho mọi người; đề cử đang chờ chỉ người gửi và người có quyền xác nhận thấy."""
    ds_dong_du_lieu = MemberRecognition.objects.select_related("recipient", "department", "proposed_by").order_by("-created_at")
    da_nap_san = PermissionEngine.preload_actor_permissions(actor)
    dang_cho_duyet = [r for r in ds_dong_du_lieu.filter(status=RecognitionStatus.PROPOSED)
                      if r.proposed_by_id == actor.pk or can_verify_recognition(actor, r, _preloaded=da_nap_san)]
    for r in dang_cho_duyet:
        r.can_verify = can_verify_recognition(actor, r, _preloaded=da_nap_san)
        r.is_mine = r.proposed_by_id == actor.pk
    return dang_cho_duyet + list(ds_dong_du_lieu.filter(status=RecognitionStatus.VERIFIED)[:limit])


@transaction.atomic
def verify_recognition(actor: User, rec: MemberRecognition, *, approve: bool, is_public: bool | None = None) -> MemberRecognition:
    """Xác nhận hoặc từ chối đề cử vinh danh.
    Người đề cử không tự xác nhận đề cử của mình; người được đề cử cũng không.
    """
    rec = MemberRecognition.objects.select_for_update().select_related("recipient", "department").get(pk=rec.pk)
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if rec.recipient_id == actor.pk:
        raise PermissionDenied("Không được tự xác nhận vinh danh của chính mình.")
    if not can_verify_recognition(actor, rec):
        raise PermissionDenied("Bạn không có quyền xác nhận vinh danh này.")
    if rec.status != RecognitionStatus.PROPOSED:
        raise GovernanceError("Đề cử này đã được xử lý.")
    if approve and rec.proposed_by_id == actor.pk:
        raise GovernanceError("Đề cử do bạn gửi cần một người khác xác nhận.")
    rec.status = RecognitionStatus.VERIFIED if approve else RecognitionStatus.REJECTED
    rec.verified_by = actor
    rec.verified_at = timezone.now()
    if is_public is not None:
        rec.is_public = bool(is_public)
    rec.save()
    AuditLog.write(actor, "Xác nhận vinh danh" if approve else "Từ chối đề cử vinh danh", rec.recipient, rec.title)
    if approve:
        notify_on_commit(
            rec.recipient,
            NotificationKind.RECOGNITION,
            f"Chúc mừng! Bạn được vinh danh: {rec.title}",
            rec.citation[:200],
            url=reverse("evaluations:hub"),
        )
    return rec


def public_recognitions(limit: int = 6):
    return list(
        MemberRecognition.objects.select_related("recipient", "department")
        .filter(status=RecognitionStatus.VERIFIED, is_public=True)
        .order_by("-verified_at")[:limit]
    )
