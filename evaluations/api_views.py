"""REST API `/api/v1/evaluations/...`, `/api/v1/recognitions/...`, `/api/v1/analytics/...`: đánh giá, vinh danh và phân tích."""
from __future__ import annotations

from functools import wraps

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import User
from organization.api_views import _parse_json_body, api_error, api_ok
from organization.models import Department
from organization.permissions import (
    api_club_access_required,
    api_login_before_csrf,
    api_login_required,
    require_club_api_access,
)
from organization.services import GovernanceError

from .analytics import (
    accessible_departments_for_analytics,
    build_department_analytics,
    build_executive_analytics,
    can_view_club_analytics,
    export_analytics_csv,
)
from .models import (
    EvaluationCycle,
    EvaluationStatus,
    MemberEvaluation,
    MemberRecognition,
    RecognitionScope,
    RecognitionStatus,
)
from .services import (
    can_draft_in_department,
    can_view_evaluation,
    create_or_update_evaluation_draft,
    finalize_evaluation,
    get_current_cycle,
    nominate_recognition,
    submit_evaluation_response,
    verify_recognition,
)


def _api_guard(view_func):
    """Bọc API đánh giá: đổi lỗi nghiệp vụ, thiếu quyền, không tìm thấy thành JSON có mã lỗi."""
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
            return api_error(getattr(exc, "code", "BUSINESS_RULE"), str(exc), status=400)

    return wrapper


def evaluation_to_json(ev: MemberEvaluation) -> dict:
    """Đổi phiếu đánh giá sang JSON."""
    return {
        "id": ev.id,
        "cycle_code": ev.cycle.code,
        "member_id": ev.member_id,
        "member_name": ev.member.public_name,
        "department_id": ev.department_id,
        "department_name": ev.department.name,
        "status": ev.status,
        "overall_rating": ev.overall_rating or None,
        "strengths": ev.strengths,
        "growth_areas": ev.growth_areas,
        "development_plan": ev.development_plan,
        "telemetry_snapshot": ev.telemetry_snapshot,
        "criterion_scores": [
            {
                "criterion": s.criterion,
                "rating_level": s.rating_level,
                "auto_evidence": s.auto_evidence,
                "comment": s.comment,
            }
            for s in ev.criterion_scores.all()
        ],
        "finalized_at": ev.finalized_at.isoformat() if ev.finalized_at else None,
    }


def recognition_to_json(r: MemberRecognition) -> dict:
    """Đổi một lượt vinh danh sang JSON."""
    return {
        "id": r.id,
        "title": r.title,
        "citation": r.citation,
        "scope": r.scope,
        "recipient_id": r.recipient_id,
        "recipient_name": r.recipient.public_name,
        "department_id": r.department_id,
        "department_name": r.department.name if r.department else None,
        "status": r.status,
        "is_public": r.is_public,
        "verified_at": r.verified_at.isoformat() if r.verified_at else None,
    }


@require_GET
@api_login_required
@_api_guard
def api_evaluations_my(request):
    """Thành viên (kể cả SUSPENDED) xem các phiếu đánh giá của chính mình đã chốt."""
    cac_danh_gia = MemberEvaluation.objects.select_related("cycle", "department").prefetch_related(
        "criterion_scores"
    ).filter(member=request.user, status=EvaluationStatus.CONFIRMED)
    return api_ok([evaluation_to_json(e) for e in cac_danh_gia])


@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_evaluations_list(request):
    """API phiếu đánh giá: xem theo Ban và lập bản nháp."""
    nguoi_thuc_hien = request.user
    if request.method == "GET":
        id_ban = request.GET.get("department_id")
        if not id_ban:
            raise GovernanceError("Vui lòng truyền department_id để lọc phiếu đánh giá theo Ban.")
        ban = get_object_or_404(Department, pk=id_ban)
        if not can_draft_in_department(nguoi_thuc_hien, ban):
            raise PermissionDenied("Bạn không có quyền xem danh sách đánh giá của Ban này.")
        cac_danh_gia = MemberEvaluation.objects.select_related("cycle", "department", "member").prefetch_related(
            "criterion_scores"
        ).filter(department=ban)
        return api_ok([evaluation_to_json(e) for e in cac_danh_gia])

    du_lieu_gui = _parse_json_body(request)
    thanh_vien = get_object_or_404(User, pk=du_lieu_gui.get("member_id"))
    ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"), is_active=True)
    dot = get_current_cycle()
    if not dot:
        raise GovernanceError("Không có kỳ đánh giá nào đang mở.")

    ev = create_or_update_evaluation_draft(
        nguoi_thuc_hien,
        cycle=dot,
        member=thanh_vien,
        department=ban,
        criteria=du_lieu_gui.get("criteria"),
        comments=du_lieu_gui.get("comments"),
        overall_rating=du_lieu_gui.get("overall_rating", ""),
        strengths=du_lieu_gui.get("strengths", ""),
        growth_areas=du_lieu_gui.get("growth_areas", ""),
        development_plan=du_lieu_gui.get("development_plan", ""),
    )
    return api_ok(evaluation_to_json(ev), status=201)


@require_GET
@api_login_required
@_api_guard
def api_evaluation_detail(request, pk: int):
    ev = get_object_or_404(
        MemberEvaluation.objects.select_related("cycle", "department", "member").prefetch_related(
            "criterion_scores"
        ),
        pk=pk,
    )
    if not can_view_evaluation(request.user, ev):
        raise PermissionDenied("Bạn không có quyền xem phiếu đánh giá này.")
    return api_ok(evaluation_to_json(ev))


@require_POST
@api_login_required
@_api_guard
def api_evaluation_finalize(request, pk: int):
    ev = get_object_or_404(MemberEvaluation, pk=pk)
    ev = finalize_evaluation(request.user, ev)
    return api_ok(evaluation_to_json(ev))


@require_POST
@api_login_required
@_api_guard
def api_evaluation_response(request, pk: int):
    """API để thành viên phản hồi phiếu đánh giá của chính mình."""
    ev = get_object_or_404(MemberEvaluation, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    phan_hoi_ngan = submit_evaluation_response(request.user, ev, du_lieu_gui.get("message", ""))
    return api_ok(
        {
            "id": phan_hoi_ngan.id,
            "author_id": phan_hoi_ngan.author_id,
            "is_member_response": phan_hoi_ngan.is_member_response,
            "message": phan_hoi_ngan.message,
            "created_at": phan_hoi_ngan.created_at.isoformat(),
        },
        status=201,
    )


@require_http_methods(["GET", "POST"])
@api_login_before_csrf
@_api_guard
def api_recognitions(request):
    """API vinh danh: xem danh sách và gửi đề cử."""
    nguoi_thuc_hien = request.user
    chi_cong_khai = request.method == "GET" and request.GET.get("public_only") == "1"
    if not chi_cong_khai:
        require_club_api_access(nguoi_thuc_hien)

    if request.method == "GET":
        qs = MemberRecognition.objects.select_related("recipient", "department")
        if chi_cong_khai:
            qs = qs.filter(status=RecognitionStatus.VERIFIED, is_public=True)
        return api_ok([recognition_to_json(r) for r in qs[:100]])

    du_lieu_gui = _parse_json_body(request)
    nguoi_nhan = get_object_or_404(User, pk=du_lieu_gui.get("recipient_id"))
    ban = None
    if du_lieu_gui.get("department_id"):
        ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"))
    ghi_nhan = nominate_recognition(
        nguoi_thuc_hien,
        recipient=nguoi_nhan,
        title=du_lieu_gui.get("title", ""),
        citation=du_lieu_gui.get("citation", ""),
        scope=du_lieu_gui.get("scope", RecognitionScope.DEPARTMENT),
        department=ban,
        is_public=bool(du_lieu_gui.get("is_public", False)),
    )
    return api_ok(recognition_to_json(ghi_nhan), status=201)


@require_POST
@api_login_before_csrf
@_api_guard
@api_club_access_required
def api_recognition_verify(request, pk: int):
    ghi_nhan = get_object_or_404(MemberRecognition, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    quyet_dinh = (du_lieu_gui.get("decision") or "").upper()
    la_cong_khai = du_lieu_gui.get("is_public")
    ghi_nhan = verify_recognition(
        request.user, ghi_nhan, approve=(quyet_dinh == "APPROVE"), is_public=la_cong_khai
    )
    return api_ok(recognition_to_json(ghi_nhan))


@require_GET
@api_login_required
@_api_guard
def api_analytics_summary(request):
    """API số liệu tổng hợp theo Ban hoặc toàn CLB, tùy phạm vi người dùng được xem."""
    nguoi_thuc_hien = request.user
    id_ban = request.GET.get("department_id")
    if id_ban:
        ban = get_object_or_404(Department, pk=id_ban)
        du_lieu = build_department_analytics(nguoi_thuc_hien, ban)
        return api_ok(
            {
                "department": {"id": ban.id, "name": ban.name},
                "active_members_count": du_lieu["active_members_count"],
                "tasks": du_lieu["tasks"],
                "events": du_lieu["events"],
                "training": du_lieu["training"],
                "proposals": du_lieu["proposals"],
                "documents_count": du_lieu["documents_count"],
                "evaluations": du_lieu["evaluations"] and {
                    khoa: du_lieu["evaluations"][khoa] for khoa in ("total", "confirmed", "draft", "distribution")
                },
                "recognitions_count": du_lieu["recognitions_count"],
            }
        )

    if can_view_club_analytics(nguoi_thuc_hien):
        du_lieu = build_executive_analytics(nguoi_thuc_hien)
        return api_ok(
            {
                "is_advisor": du_lieu["is_advisor"],
                "club_kpis": du_lieu["club_kpis"],
                "departments": [
                    {
                        "id": d["department"].id,
                        "name": d["department"].name,
                        "members": d["active_members_count"],
                        "task_rate": d["tasks"]["rate"],
                        "attendance_rate": d["events"]["attendance_rate"],
                        "evals_confirmed": d["evaluations"]["confirmed"],
                    }
                    for d in du_lieu["dept_summaries"]
                ],
                "recent_recognitions": du_lieu["recent_recognitions"],
            }
        )
    raise PermissionDenied("Bạn không có quyền truy cập tổng quan toàn CLB.")


@require_GET
@api_login_required
@_api_guard
def api_analytics_export_csv(request):
    noi_dung = export_analytics_csv(request.user)
    phan_hoi_ngan = HttpResponse(noi_dung, content_type="text/csv; charset=utf-8")
    phan_hoi_ngan["Content-Disposition"] = 'attachment; filename="bao-cao-phan-tich-kmg.csv"'
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan
