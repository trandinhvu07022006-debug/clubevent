"""
REST API `/api/v1/` — Phase 2 Core Management (Công việc, Sự kiện CLB & RSVP, Kỷ luật, Khiếu nại, Thông báo).

Dùng chung JSON Envelope `{ok, data, meta}` / `{ok:false, error:{code,message,details}}` với Phase 1.
Mọi endpoint ủy quyền cho `operations.services`, nơi `PermissionEngine` kiểm tra quyền tại Backend.
"""
from __future__ import annotations

from functools import wraps

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import User
from notifications.models import PushSubscription
from notifications.services import get_or_create_notification_preference
from organization.api_views import _parse_json_body, api_error, api_ok
from organization.models import ClubMembershipStatus, Department
from organization.permissions import PermissionEngine, api_login_required
from organization.services import GovernanceError

from .models import (
    Appeal,
    AppealTargetType,
    ClubEventApprovalStatus,
    ClubEventProfile,
    ClubTask,
    DisciplineCase,
    TaskReview,
)
from .services import (
    adjudicate_appeal,
    broadcast_announcement,
    can_view_club_task,
    create_and_assign_task,
    finalize_task_review,
    resolve_discipline_case,
    respond_event_rsvp,
    review_club_event,
    submit_appeal,
    submit_task_deliverable,
    update_task_progress,
)


def _api_guard(view_func):
    """Chuyển lỗi nghiệp vụ / phân quyền thành JSON Envelope chuẩn."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except PermissionDenied as exc:
            return api_error("PERMISSION_DENIED", str(exc) or "Không đủ quyền.", status=403)
        except Http404:
            return api_error("NOT_FOUND", "Không tìm thấy tài nguyên.", status=404)
        except ValidationError as exc:
            return api_error("VALIDATION_ERROR", "; ".join(exc.messages), status=400)
        except GovernanceError as exc:
            ma_trang_thai = 409 if exc.code in ("RSVP_FROZEN", "CONFLICT_SINGLETON") else 400
            return api_error(exc.code, str(exc), status=ma_trang_thai)

    return wrapper


def _parse_dt(raw):
    if not raw:
        return None
    dt = parse_datetime(str(raw))
    if dt is None:
        raise GovernanceError("Định dạng thời gian ISO-8601 không hợp lệ.")
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def _serialize_task(task: ClubTask) -> dict:
    """Đổi một công việc CLB sang dữ liệu JSON."""
    return {
        "id": task.id,
        "title": task.title,
        "department": {"id": task.department_id, "name": task.department.name},
        "event_id": task.event_id,
        "priority": task.priority,
        "workflow_status": task.workflow_status,
        "is_overdue": task.is_overdue,
        "submission_mode": task.submission_mode,
        "progress_percent": task.progress_percent,
        "deadline": task.deadline.isoformat(),
        "reassignment_needed": task.reassignment_needed,
        "recommended_skill": task.recommended_skill.code if task.recommended_skill_id else None,
        "assignees": [
            {
                "user_id": a.user_id,
                "display_name": a.user.public_name,
                "role": a.role,
                "personal_status": a.personal_status,
                "progress_percent": a.progress_percent,
            }
            for a in task.assignees.select_related("user").filter(is_active=True)
        ],
    }


def _serialize_club_event(ce: ClubEventProfile, viewer: User) -> dict:
    """Đổi một sự kiện CLB sang JSON, kèm trạng thái tham gia của chính người đang xem."""
    diem_danh_cua_toi = ce.attendances.filter(user=viewer).first()
    return {
        "id": ce.id,
        "event_id": ce.event_id,
        "name": ce.event.name,
        "location": ce.event.location,
        "starts_at": ce.event.starts_at.isoformat(),
        "event_scope": ce.event_scope,
        "approval_status": ce.approval_status,
        "visibility": ce.event.visibility,
        "lead_department_id": ce.lead_department_id,
        "rsvp_freeze_at": ce.rsvp_freeze_at.isoformat() if ce.rsvp_freeze_at else None,
        "is_rsvp_frozen": ce.is_rsvp_frozen,
        "policy_version": ce.policy_version.version_number if ce.policy_version_id else None,
        "my_rsvp_status": diem_danh_cua_toi.rsvp_status if diem_danh_cua_toi else None,
    }


def _serialize_appeal(ap: Appeal) -> dict:
    return {
        "id": ap.id,
        "target_type": ap.target_type,
        "status": ap.status,
        "reason": ap.reason,
        "discipline_case_id": ap.discipline_case_id,
        "task_review_id": ap.task_review_id,
        "decision_note": ap.decision_note,
        "decided_at": ap.decided_at.isoformat() if ap.decided_at else None,
        "created_at": ap.created_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# Công việc
# ---------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_tasks(request):
    """`GET /api/v1/tasks/` — nhiệm vụ của tôi. `POST` — giao nhiệm vụ mới (`dept.task.assign`)."""
    if request.method == "GET":
        ds_viec = (
            ClubTask.objects.select_related("department", "recommended_skill")
            .filter(assignees__user=request.user, assignees__is_active=True)
            .distinct()[:100]
        )
        return api_ok([_serialize_task(t) for t in ds_viec])

    du_lieu_gui = _parse_json_body(request)
    ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"), is_active=True)
    ds_id = du_lieu_gui.get("assignee_ids") or []
    if not isinstance(ds_id, list):
        raise GovernanceError("assignee_ids phải là mảng.")
    ds_nguoi_nhan_viec = list(User.objects.filter(pk__in=ds_id))
    han_chot = _parse_dt(du_lieu_gui.get("deadline"))
    if han_chot is None:
        raise GovernanceError("Thiếu deadline.")
    viec = create_and_assign_task(
        actor=request.user,
        department=ban,
        title=str(du_lieu_gui.get("title", "")),
        description=str(du_lieu_gui.get("description", "")),
        deadline=han_chot,
        assignees=ds_nguoi_nhan_viec,
        priority=str(du_lieu_gui.get("priority", "MEDIUM")),
        submission_mode=str(du_lieu_gui.get("submission_mode", "ANY_ONE")),
    )
    return api_ok(_serialize_task(viec), status=201)


@require_GET
@api_login_required
@_api_guard
def api_task_detail(request, pk: int):
    """API chi tiết công việc; chỉ người liên quan hoặc người quản lý được xem."""
    viec = get_object_or_404(ClubTask.objects.select_related("department"), pk=pk)
    if not can_view_club_task(request.user, viec):
        raise PermissionDenied("Bạn không có quyền xem nhiệm vụ này.")
    du_lieu = _serialize_task(viec)
    du_lieu["reviews"] = [
        {
            "id": r.id,
            "decision": r.decision,
            "quality_score": r.quality_score,
            "feedback": r.feedback,
            "reviewer": r.reviewer.public_name,
            "created_at": r.created_at.isoformat(),
        }
        for r in viec.reviews.select_related("reviewer")
    ]
    return api_ok(du_lieu)


@require_POST
@api_login_required
@_api_guard
def api_task_progress(request, pk: int):
    viec = get_object_or_404(ClubTask, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    phan_tram = du_lieu_gui.get("progress_percent")
    viec = update_task_progress(
        actor=request.user,
        task=viec,
        new_status=str(du_lieu_gui.get("status", "IN_PROGRESS")),
        progress_percent=int(phan_tram) if phan_tram is not None else None,
    )
    return api_ok(_serialize_task(viec))


@require_POST
@api_login_required
@_api_guard
def api_task_submit(request, pk: int):
    """Nộp kết quả qua API (JSON — tệp đính kèm dùng giao diện Web multipart)."""
    viec = get_object_or_404(ClubTask, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    bai_nop = submit_task_deliverable(
        actor=request.user,
        task=viec,
        submission_note=str(du_lieu_gui.get("submission_note", "")),
        evidence_url=str(du_lieu_gui.get("evidence_url", "")),
    )
    return api_ok({"submission_id": bai_nop.id, "is_late": bai_nop.is_late, "task": _serialize_task(viec)}, status=201)


@require_POST
@api_login_required
@_api_guard
def api_task_review(request, pk: int):
    viec = get_object_or_404(ClubTask, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    luot_xet = finalize_task_review(
        actor=request.user,
        task=viec,
        decision=str(du_lieu_gui.get("decision", "")),
        quality_score=int(du_lieu_gui.get("quality_score", 5)),
        feedback=str(du_lieu_gui.get("feedback", "")),
    )
    return api_ok({"review_id": luot_xet.id, "decision": luot_xet.decision, "task": _serialize_task(viec)}, status=201)


# ---------------------------------------------------------------------------
# Sự kiện CLB & RSVP
# ---------------------------------------------------------------------------
@require_GET
@api_login_required
@_api_guard
def api_club_events(request):
    """API danh sách sự kiện CLB dành cho thành viên."""
    PermissionEngine.require(request.user, "club.event.view_internal")
    qs = ClubEventProfile.objects.select_related("event", "policy_version")
    if not (
        PermissionEngine.authorize(request.user, "club.event.approve")
        or PermissionEngine.authorize(request.user, "club.overview.supervise")
    ):
        qs = qs.filter(
            approval_status__in=[
                ClubEventApprovalStatus.PUBLISHED,
                ClubEventApprovalStatus.ONGOING,
                ClubEventApprovalStatus.COMPLETED,
            ]
        )
    return api_ok([_serialize_club_event(ce, request.user) for ce in qs[:100]])


@require_POST
@api_login_required
@_api_guard
def api_club_event_rsvp(request, pk: int):
    ce = get_object_or_404(ClubEventProfile.objects.select_related("event"), pk=pk)
    du_lieu_gui = _parse_json_body(request)
    diem_danh = respond_event_rsvp(
        actor=request.user,
        club_event=ce,
        attending=bool(du_lieu_gui.get("attending", True)),
        decline_reason=str(du_lieu_gui.get("decline_reason", "")),
    )
    return api_ok({"club_event_id": ce.id, "rsvp_status": diem_danh.rsvp_status})


@require_POST
@api_login_required
@_api_guard
def api_club_event_review(request, pk: int):
    ce = get_object_or_404(ClubEventProfile.objects.select_related("event"), pk=pk)
    du_lieu_gui = _parse_json_body(request)
    ce = review_club_event(
        actor=request.user,
        club_event=ce,
        approved=bool(du_lieu_gui.get("approved", False)),
        review_note=str(du_lieu_gui.get("review_note", "")),
        auto_publish=bool(du_lieu_gui.get("auto_publish", False)),
    )
    return api_ok(_serialize_club_event(ce, request.user))


# ---------------------------------------------------------------------------
# Kỷ luật & Khiếu nại
# ---------------------------------------------------------------------------
@require_GET
@api_login_required
@_api_guard
def api_discipline_cases(request):
    """API hồ sơ kỷ luật: người quản lý thấy toàn bộ, thành viên chỉ thấy hồ sơ của mình."""
    if PermissionEngine.authorize(request.user, "club.member.suspend_temporary") or PermissionEngine.authorize(
        request.user, "club.overview.supervise"
    ):
        qs = DisciplineCase.objects.select_related("target_user")[:100]
    else:
        qs = DisciplineCase.objects.select_related("target_user").filter(target_user=request.user)
    return api_ok(
        [
            {
                "id": c.id,
                "target_user_id": c.target_user_id,
                "trigger_type": c.trigger_type,
                "status": c.status,
                "violation_count": c.violation_count,
                "threshold_applied": c.threshold_applied,
                "summary": c.summary,
                "evidence_snapshot": c.evidence_snapshot,
            }
            for c in qs
        ]
    )


@require_POST
@api_login_required
@_api_guard
def api_discipline_case_resolve(request, pk: int):
    vu_viec = get_object_or_404(DisciplineCase, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    vu_viec = resolve_discipline_case(
        actor=request.user,
        case=vu_viec,
        new_status=str(du_lieu_gui.get("status", "")),
        resolution_note=str(du_lieu_gui.get("resolution_note", "")),
    )
    return api_ok({"id": vu_viec.id, "status": vu_viec.status})


@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_appeals(request):
    """`GET/POST /api/v1/appeals/` — mở cho cả thành viên đang SUSPENDED (whitelist trong LockedUserMiddleware)."""
    if request.method == "GET":
        return api_ok(
            [_serialize_appeal(a) for a in Appeal.objects.filter(appellant=request.user)[:50]]
        )
    du_lieu_gui = _parse_json_body(request)
    loai_dich = str(du_lieu_gui.get("target_type", AppealTargetType.MEMBERSHIP_SUSPENSION))
    vu_ky_luat = None
    luot_nghiem_thu = None
    if du_lieu_gui.get("discipline_case_id"):
        vu_ky_luat = get_object_or_404(DisciplineCase, pk=du_lieu_gui["discipline_case_id"])
    if du_lieu_gui.get("task_review_id"):
        luot_nghiem_thu = get_object_or_404(TaskReview, pk=du_lieu_gui["task_review_id"])
    khieu_nai = submit_appeal(
        appellant=request.user,
        target_type=loai_dich,
        reason=str(du_lieu_gui.get("reason", "")),
        discipline_case=vu_ky_luat,
        task_review=luot_nghiem_thu,
        evidence_url=str(du_lieu_gui.get("evidence_url", "")),
    )
    return api_ok(_serialize_appeal(khieu_nai), status=201)


@require_POST
@api_login_required
@_api_guard
def api_appeal_adjudicate(request, pk: int):
    if request.user.club_status == ClubMembershipStatus.SUSPENDED:
        raise PermissionDenied("Thành viên đang tạm khoá không thể thụ lý khiếu nại.")
    khieu_nai = get_object_or_404(Appeal, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    khieu_nai = adjudicate_appeal(
        actor=request.user,
        appeal=khieu_nai,
        decision_status=str(du_lieu_gui.get("status", "")),
        decision_note=str(du_lieu_gui.get("decision_note", "")),
    )
    return api_ok(_serialize_appeal(khieu_nai))


# ---------------------------------------------------------------------------
# Thông báo chính thức & Tuỳ chọn nhận thông báo / Push PWA
# ---------------------------------------------------------------------------
@require_POST
@api_login_required
@_api_guard
def api_announcements(request):
    """API gửi thông báo chung cho cả CLB hoặc một Ban."""
    du_lieu_gui = _parse_json_body(request)
    ban = None
    if du_lieu_gui.get("department_id"):
        ban = get_object_or_404(Department, pk=du_lieu_gui["department_id"], is_active=True)
    thong_bao_chung = broadcast_announcement(
        actor=request.user,
        title=str(du_lieu_gui.get("title", "")),
        content=str(du_lieu_gui.get("content", "")),
        department=ban,
        is_pinned=bool(du_lieu_gui.get("is_pinned", False)),
        send_email=bool(du_lieu_gui.get("send_email", False)),
    )
    return api_ok({"id": thong_bao_chung.id, "recipient_count": thong_bao_chung.recipient_count}, status=201)


_PREF_FIELDS = ("email_important", "email_task_deadline", "email_event_rsvp", "web_push_enabled")


@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_notification_preferences(request):
    tuy_chon = get_or_create_notification_preference(request.user)
    if request.method == "POST":
        du_lieu_gui = _parse_json_body(request)
        for truong_du_lieu in _PREF_FIELDS:
            if truong_du_lieu in du_lieu_gui:
                setattr(tuy_chon, truong_du_lieu, bool(du_lieu_gui[truong_du_lieu]))
        tuy_chon.save()
    return api_ok({f: getattr(tuy_chon, f) for f in _PREF_FIELDS})


@require_POST
@api_login_required
@_api_guard
def api_push_subscribe(request):
    """Lưu Web Push Subscription chuẩn W3C (`{endpoint, keys:{p256dh, auth}}`)."""
    du_lieu_gui = _parse_json_body(request)
    diem_nhan = str(du_lieu_gui.get("endpoint", "")).strip()
    ds_khoa = du_lieu_gui.get("keys") or {}
    if not diem_nhan.startswith("https://") or not isinstance(ds_khoa, dict):
        raise GovernanceError("Push subscription không hợp lệ (endpoint phải là https).")
    p256dh = str(ds_khoa.get("p256dh", "")).strip()
    auth = str(ds_khoa.get("auth", "")).strip()
    if not p256dh or not auth:
        raise GovernanceError("Thiếu khoá p256dh / auth.")
    dang_ky_nhan_tin, moi_tao = PushSubscription.objects.update_or_create(
        user=request.user,
        endpoint=diem_nhan[:500],
        defaults={
            "p256dh": p256dh[:255],
            "auth": auth[:128],
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:255],
            "is_active": True,
        },
    )
    tuy_chon = get_or_create_notification_preference(request.user)
    if not tuy_chon.web_push_enabled:
        tuy_chon.web_push_enabled = True
        tuy_chon.save(update_fields=["web_push_enabled", "updated_at"])
    return api_ok({"id": dang_ky_nhan_tin.id, "created": moi_tao}, status=201 if moi_tao else 200)
