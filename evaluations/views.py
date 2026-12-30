"""
Giao diện Web Phase 5 — Đánh giá 7 Tiêu chí, Vinh danh & Phân tích Báo cáo.

- Thành viên: xem phiếu đánh giá cá nhân đã chốt, gửi phản hồi xây dựng (`BE-06`).
- Cán bộ Ban: lập nháp đánh giá 7 tiêu chí theo số liệu tự động, chốt đánh giá (Trưởng ban).
- Ban Chủ nhiệm / Cố vấn: trung tâm phân tích vận hành toàn CLB & theo từng Ban, xuất CSV.
"""
from __future__ import annotations

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from accounts.models import User
from organization.models import Department, DepartmentMembership, DeptMembershipStatus
from organization.permissions import PermissionEngine, club_member_required
from organization.services import GovernanceError
from programs.services import _is_pure_advisor

from .analytics import (
    accessible_departments_for_analytics,
    build_department_analytics,
    build_executive_analytics,
    can_view_club_analytics,
    export_analytics_csv,
)
from .models import (
    EvaluationCriterion,
    EvaluationCriterionScore,
    EvaluationCycle,
    EvaluationStatus,
    MemberEvaluation,
    MemberRecognition,
    OverallRating,
    RatingLevel,
    RecognitionScope,
    RecognitionStatus,
)
from .services import (
    can_draft_in_department,
    can_finalize_in_department,
    can_view_evaluation,
    close_cycle,
    create_cycle,
    create_or_update_evaluation_draft,
    finalize_evaluation,
    get_current_cycle,
    nominate_recognition,
    reviewable_departments,
    submit_evaluation_response,
    recognitions_for,
    verify_recognition,
)


@club_member_required
def evaluation_hub(request):
    """Trang đánh giá: kỳ hiện tại, phiếu theo Ban, vinh danh; mở hoặc khóa kỳ tùy quyền."""
    nguoi_thuc_hien = request.user
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    dot_hien_tai = get_current_cycle()

    danh_gia_cua_toi = list(
        MemberEvaluation.objects.select_related("cycle", "department", "finalized_by")
        .filter(member=nguoi_thuc_hien, status=EvaluationStatus.CONFIRMED)
        .order_by("-cycle__starts_on", "-id")
    )

    ban_duoc_xet = reviewable_departments(nguoi_thuc_hien)
    duoc_xet = bool(ban_duoc_xet) and not la_co_van
    duoc_chot_toan_clb = PermissionEngine.authorize(nguoi_thuc_hien, "club.evaluation.finalize") and not la_co_van

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "open_cycle":
                dot = create_cycle(
                    nguoi_thuc_hien,
                    code=request.POST.get("code", "").strip(),
                    name=request.POST.get("name", "").strip(),
                    starts_on=parse_date(request.POST.get("starts_on", "")),
                    ends_on=parse_date(request.POST.get("ends_on", "")),
                )
                messages.success(request, f"Đã mở kỳ đánh giá {dot.name}.")
            elif hanh_dong == "close_cycle":
                dot = get_object_or_404(EvaluationCycle, pk=request.POST.get("cycle_id"))
                close_cycle(nguoi_thuc_hien, dot)
                messages.success(request, f"Đã khóa kỳ đánh giá {dot.name}.")
            elif hanh_dong == "nominate_recognition":
                nguoi_nhan = get_object_or_404(User, pk=request.POST.get("recipient_id"))
                id_ban = (request.POST.get("department_id") or "").strip()
                ban = (
                    Department.objects.filter(pk=id_ban, is_active=True).first()
                    if id_ban.isdigit()
                    else None
                )
                pham_vi = request.POST.get("scope", RecognitionScope.DEPARTMENT)
                ghi_nhan = nominate_recognition(
                    nguoi_thuc_hien,
                    recipient=nguoi_nhan,
                    title=request.POST.get("title", ""),
                    citation=request.POST.get("citation", ""),
                    scope=pham_vi,
                    department=ban,
                    cycle=dot_hien_tai,
                    is_public=request.POST.get("is_public") == "1",
                )
                messages.success(request, f"Đã gửi đề cử vinh danh '{ghi_nhan.title}' cho {nguoi_nhan.public_name}.")
            elif hanh_dong == "verify_recognition":
                ghi_nhan = get_object_or_404(MemberRecognition, pk=request.POST.get("recognition_id"))
                quyet_dinh = request.POST.get("decision", "")
                la_cong_khai = request.POST.get("is_public") == "1" if "is_public" in request.POST else None
                verify_recognition(nguoi_thuc_hien, ghi_nhan, approve=(quyet_dinh == "approve"), is_public=la_cong_khai)
                messages.success(
                    request,
                    "Đã cập nhật trạng thái vinh danh.",
                    extra_tags="kmg-recognition" if quyet_dinh == "approve" else "",
                )
            return redirect("evaluations:hub")
        except (GovernanceError, PermissionDenied, ValidationError) as exc:
            messages.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))

    danh_gia_can_xet = []
    thanh_vien_phu_trach = []
    if duoc_xet:
        danh_gia_can_xet = list(
            MemberEvaluation.objects.select_related("cycle", "member", "department")
            .filter(department__in=ban_duoc_xet, cycle=dot_hien_tai)
            .order_by("department__display_order", "member__full_name")
        )
        thanh_vien_ban_hieu_luc = DepartmentMembership.objects.select_related("user", "department").filter(
            department__in=ban_duoc_xet, status=DeptMembershipStatus.ACTIVE
        ).exclude(user=nguoi_thuc_hien)
        thanh_vien_phu_trach = [dm for dm in thanh_vien_ban_hieu_luc]

    ds_ghi_nhan = recognitions_for(nguoi_thuc_hien)

    return render(
        request,
        "evaluations/hub.html",
        {
            "is_advisor": la_co_van,
            "current_cycle": dot_hien_tai,
            "my_evaluations": danh_gia_cua_toi,
            "can_review": duoc_xet,
            "can_finalize_club": duoc_chot_toan_clb,
            "review_depts": ban_duoc_xet,
            "evaluations_to_review": danh_gia_can_xet,
            "managed_members": thanh_vien_phu_trach,
            "recognitions": ds_ghi_nhan,
            "scopes": RecognitionScope.choices,
        },
    )


@club_member_required
def evaluation_detail(request, pk: int):
    """Trang một phiếu đánh giá: lưu nháp, chốt và để thành viên phản hồi."""
    nguoi_thuc_hien = request.user
    ev = get_object_or_404(
        MemberEvaluation.objects.select_related(
            "cycle", "member", "department", "drafted_by", "finalized_by"
        ),
        pk=pk,
    )
    if not can_view_evaluation(nguoi_thuc_hien, ev):
        raise PermissionDenied("Bạn không có quyền xem phiếu đánh giá này.")

    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    la_thanh_vien = ev.member_id == nguoi_thuc_hien.pk
    duoc_soan_nhap = can_draft_in_department(nguoi_thuc_hien, ev.department) and not la_co_van
    duoc_chot = can_finalize_in_department(nguoi_thuc_hien, ev.department, target_user=ev.member) and not la_co_van

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        hanh_dong = request.POST.get("action", "")
        try:
            dang_chot = hanh_dong == "finalize" and duoc_chot
            if (hanh_dong == "save_draft" or dang_chot) and duoc_soan_nhap and ev.status == EvaluationStatus.DRAFT:
                # Chốt dùng đúng nội dung đang hiện trên màn hình, không phải bản nháp lưu lần trước.
                if "overall_rating" in request.POST:
                    create_or_update_evaluation_draft(
                        nguoi_thuc_hien,
                        cycle=ev.cycle,
                        member=ev.member,
                        department=ev.department,
                        criteria={c: v for c in EvaluationCriterion.values if (v := request.POST.get(f"criterion_{c}"))},
                        comments={c: request.POST.get(f"comment_{c}", "") for c in EvaluationCriterion.values},
                        overall_rating=request.POST.get("overall_rating", ""),
                        strengths=request.POST.get("strengths", ""),
                        growth_areas=request.POST.get("growth_areas", ""),
                        development_plan=request.POST.get("development_plan", ""),
                    )
                if dang_chot:
                    finalize_evaluation(nguoi_thuc_hien, ev)
                messages.success(request, "Đã chốt phiếu đánh giá và gửi kết quả cho thành viên." if dang_chot
                                 else "Đã lưu bản nháp đánh giá.")
                return redirect("evaluations:detail", pk=ev.pk)

            elif hanh_dong == "submit_response":
                tin = request.POST.get("message", "")
                submit_evaluation_response(nguoi_thuc_hien, ev, tin)
                messages.success(request, "Đã gửi phản hồi trao đổi hai chiều.")
                return redirect("evaluations:detail", pk=ev.pk)

            else:
                messages.error(request, "Thao tác không hợp lệ.")
        except (GovernanceError, PermissionDenied, ValidationError) as exc:
            messages.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))

    ds_diem = list(ev.criterion_scores.all().order_by("id"))
    ds_phan_hoi = list(ev.responses.select_related("author").order_by("created_at"))

    return render(
        request,
        "evaluations/detail.html",
        {
            "ev": ev,
            "scores": ds_diem,
            "responses": ds_phan_hoi,
            "is_advisor": la_co_van,
            "is_member": la_thanh_vien,
            "can_draft": duoc_soan_nhap,
            "can_finalize": duoc_chot,
            "criteria_choices": EvaluationCriterion.choices,
            "rating_levels": RatingLevel.choices,
            "overall_ratings": OverallRating.choices,
        },
    )


@club_member_required
@require_POST
def evaluation_draft_new(request):
    """Bắt đầu soạn phiếu đánh giá mới cho một thành viên trong Ban."""
    nguoi_thuc_hien = request.user
    if _is_pure_advisor(nguoi_thuc_hien):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")

    dot = get_current_cycle()
    if not dot:
        messages.error(request, "Chưa có kỳ đánh giá nào đang mở.")
        return redirect("evaluations:hub")

    # Danh sách chọn gửi một giá trị "người:Ban" vì một thành viên có thể thuộc nhiều Ban.
    id_thanh_vien, _, id_ban = request.POST.get("target", "").partition(":")
    id_thanh_vien = id_thanh_vien or request.POST.get("member_id", "")
    id_ban = id_ban or request.POST.get("dept_id", "")
    if not (id_thanh_vien.isdigit() and id_ban.isdigit()):
        messages.error(request, "Hãy chọn thành viên cần đánh giá.")
        return redirect("evaluations:hub")
    thanh_vien = get_object_or_404(User, pk=id_thanh_vien)
    ban = get_object_or_404(Department, pk=id_ban, is_active=True)

    try:
        ev = create_or_update_evaluation_draft(
            nguoi_thuc_hien,
            cycle=dot,
            member=thanh_vien,
            department=ban,
        )
    except GovernanceError as exc:
        messages.error(request, str(exc))
        return redirect("evaluations:hub")
    return redirect("evaluations:detail", pk=ev.pk)


@club_member_required
def analytics_dashboard(request):
    """Trung tâm Phân tích Vận hành & Đánh giá (Cấp CLB / Cấp Ban)."""
    nguoi_thuc_hien = request.user
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    co_quyen_toan_clb = can_view_club_analytics(nguoi_thuc_hien)
    ds_ban = accessible_departments_for_analytics(nguoi_thuc_hien)

    if not co_quyen_toan_clb and not ds_ban:
        raise PermissionDenied("Bạn không có quyền xem trang phân tích.")

    ma_ban_duoc_chon = request.GET.get("dept")
    ban_duoc_chon = None
    if ma_ban_duoc_chon and ma_ban_duoc_chon.isdigit():
        ban_duoc_chon = Department.objects.filter(pk=ma_ban_duoc_chon, is_active=True).first()

    boi_canh = {
        "is_advisor": la_co_van,
        "can_club": co_quyen_toan_clb,
        "can_export": co_quyen_toan_clb or PermissionEngine.authorize(nguoi_thuc_hien, "club.report.export"),
        "accessible_departments": ds_ban,
        "selected_dept": ban_duoc_chon,
    }

    if co_quyen_toan_clb and not ban_duoc_chon:
        boi_canh["executive_data"] = build_executive_analytics(nguoi_thuc_hien)
    elif ban_duoc_chon:
        boi_canh["dept_data"] = build_department_analytics(nguoi_thuc_hien, ban_duoc_chon)
    elif ds_ban:
        boi_canh["dept_data"] = build_department_analytics(nguoi_thuc_hien, ds_ban[0])
        boi_canh["selected_dept"] = ds_ban[0]

    if "dept_data" in boi_canh:
        ds_nhan, ds_diem_sao = dict(OverallRating.choices), boi_canh["dept_data"]["evaluations"] or {}
        boi_canh["rating_rows"] = [(ds_nhan.get(ma, ma), n) for ma, n in ds_diem_sao.get("distribution", {}).items()]

    if request.GET.get("ai") == "1":
        from aiassist.services import analyze_club_operations
        from core.security import is_rate_limited
        if not is_rate_limited(request, scope="kmg_ai_assist", limit=20, window_seconds=300):
            if "executive_data" in boi_canh:
                ed = boi_canh["executive_data"]
                ds_chi_so = {
                    "club_kpis": ed.get("club_kpis", {}),
                    "departments": [
                        {
                            "name": ds["department"].name,
                            "members": ds["active_members_count"],
                            "task_rate": ds["tasks"]["rate"],
                            "attendance_rate": ds["events"]["attendance_rate"],
                        }
                        for ds in ed.get("dept_summaries", [])[:8]
                    ],
                }
                ten_pham_vi = "Toàn CLB"
            else:
                dd = boi_canh["dept_data"]
                ds_chi_so = {
                    "members": dd.get("active_members_count", 0),
                    "tasks": dd.get("tasks", {}),
                    "events": dd.get("events", {}),
                    **({"evaluations_confirmed": dd["evaluations"]["confirmed"]} if dd.get("evaluations") else {}),
                }
                ten_pham_vi = boi_canh["selected_dept"].name if boi_canh.get("selected_dept") else "Ban chuyên môn"
            nhan_dinh, co_goi_ai, _ = analyze_club_operations(ds_chi_so, scope_label=ten_pham_vi)
            boi_canh["ai_insight"] = nhan_dinh
            boi_canh["ai_used"] = co_goi_ai

    return render(request, "evaluations/analytics.html", boi_canh)


@club_member_required
def analytics_csv(request):
    noi_dung = export_analytics_csv(request.user)
    phan_hoi_ngan = HttpResponse(noi_dung, content_type="text/csv; charset=utf-8")
    phan_hoi_ngan["Content-Disposition"] = 'attachment; filename="bao-cao-phan-tich-kmg.csv"'
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan
