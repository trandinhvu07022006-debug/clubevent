"""
Tuyển thành viên theo đợt.

Luồng: Khách xem trang Tuyển thành viên -> nộp đơn (chọn Ban) -> Ban chủ
nhiệm / Trưởng ban duyệt: hẹn casting, nhận hoặc chưa nhận -> nhận thì
tài khoản lên Thành viên và vào Ban. Ứng viên theo dõi ở "Đơn của tôi".
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import recruitment_manager_required, staff_required
from core import once
from core.pagination import paginate
from organizing.models import Department
from pages.club_content import CLUB_PROFILE, HIGHLIGHTS

from . import casting
from .forms import ApplicationForm, ReviewForm, RoundForm, SupplementForm
from .models import Application, ApplicationStatus, RecruitmentRound
from .services import (KMA_ONLY_REASON, RecruitmentError, applications_for_reviewer, can_review,
                       eligibility, record_casting_absence, review_application,
                       submit_application, supplement_application, withdraw_application)


def recruit_home(request):
    """Trang công khai: đợt tuyển đang mở, các Ban, quy trình, nút nộp đơn."""
    vong_moi = RecruitmentRound.current()
    don_cua_toi = None
    if request.user.is_authenticated and vong_moi:
        don_cua_toi = Application.objects.filter(round=vong_moi, user=request.user).first()
    return render(request, "recruitment/home.html", {
        "round": vong_moi,
        "upcoming": None if vong_moi else RecruitmentRound.next_upcoming(),
        "departments": vong_moi.open_departments() if vong_moi else None,
        "reason": eligibility(request.user, vong_moi),
        "kma_only_reason": KMA_ONLY_REASON,
        "my_app": don_cua_toi,
        "profile": CLUB_PROFILE,
        "profile_highlights": HIGHLIGHTS,
        "all_departments": Department.objects.active(),
    })


@login_required
def apply(request):
    """Trang nộp đơn ứng tuyển; gửi trùng chỉ tính một lần."""
    vong_moi = RecruitmentRound.current()
    ly_do = eligibility(request.user, vong_moi)
    if ly_do:
        messages.info(request, ly_do)
        return redirect("recruitment:home")
    form = ApplicationForm(request.POST or None, rnd=vong_moi)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("recruitment:my_application")
    if request.method == "POST" and form.is_valid():
        try:
            submit_application(request.user, vong_moi, form.save(commit=False))
        except RecruitmentError as e:
            messages.error(request, str(e))
            return redirect("recruitment:home")
        messages.success(request, "Đã nộp đơn! Bạn sẽ nhận thông báo và email khi có kết quả.")
        return redirect("recruitment:my_application")
    return render(request, "recruitment/apply.html", {"form": form, "round": vong_moi})


@login_required
def my_application(request):
    cac_don = list(Application.objects.filter(user=request.user)
                   .select_related("round", "department", "second_department", "reviewer"))
    for don in cac_don:
        if don.status == ApplicationStatus.NEED_INFO:
            don.supplement_form = SupplementForm(instance=don)
    return render(request, "recruitment/my_application.html", {
        "apps": cac_don, "round": RecruitmentRound.current()})


@require_POST
@login_required
def withdraw(request, pk):
    don = get_object_or_404(Application, pk=pk, user=request.user)
    try:
        withdraw_application(request.user, don)
        messages.success(request, "Đã rút đơn.")
    except RecruitmentError as e:
        messages.error(request, str(e))
    return redirect("recruitment:my_application")


# ---------------------------------------------------------------------------
# DUYỆT ĐƠN - Ban chủ nhiệm (mọi Ban) và Trưởng ban (Ban mình)
# ---------------------------------------------------------------------------
def _reviewer_or_403(user):
    if not can_review(user):
        raise PermissionDenied("Chỉ Ban chủ nhiệm hoặc Trưởng ban được duyệt đơn.")


@staff_required
def review_list(request):
    """Danh sách đơn cho người xét, lọc theo đợt tuyển và trạng thái, kèm số lượng từng loại."""
    _reviewer_or_403(request.user)
    ds_vong_xet = RecruitmentRound.objects.all()
    ma_vong = request.GET.get("dot", "")
    vong_moi = (ds_vong_xet.filter(pk=ma_vong).first() if ma_vong.isdigit() else None) \
        or RecruitmentRound.current() or ds_vong_xet.first()
    trang_thai = request.GET.get("status", "")

    goc = applications_for_reviewer(request.user)
    if vong_moi:
        goc = goc.filter(round=vong_moi)
    cac_so_luong = goc.aggregate(
        all=Count("id"),
        **{s.lower(): Count("id", filter=Q(status=s)) for s in ApplicationStatus.values})
    qs = goc.filter(status=trang_thai) if trang_thai in ApplicationStatus.values else goc
    if trang_thai not in ApplicationStatus.values:
        trang_thai = ""
    trang_hien_tai, chuoi_truy_van = paginate(request, qs.order_by("status", "-created_at"), per_page=20)
    return render(request, "recruitment/review_list.html", {
        "apps": trang_hien_tai, "page_obj": trang_hien_tai, "querystring": chuoi_truy_van,
        "rounds": ds_vong_xet, "round": vong_moi, "counts": cac_so_luong, "current_status": trang_thai,
        "statuses": ApplicationStatus.choices,
    })


@login_required
def review_detail(request, pk):
    """Người duyệt thấy toàn bộ đơn; giám khảo của Ban chỉ thấy phần cần để chấm."""
    don = get_object_or_404(Application.objects.select_related("user", "department", "second_department", "round"), pk=pk)
    duoc_quyet_dinh = don.can_be_reviewed_by(request.user)
    if not duoc_quyet_dinh and not casting.can_score(request.user, don):
        raise Http404("Không có đơn này trong phạm vi của bạn.")
    hanh_dong = request.POST.get("action", "")
    if hanh_dong in ("score", "absent"):
        try:
            if hanh_dong == "score":
                da_luu = casting.save_score(request.user, don, {
                    khoa.removeprefix("mark_"): gia_tri for khoa, gia_tri in request.POST.items() if khoa.startswith("mark_")},
                    request.POST.get("comment", ""))
                messages.success(request, f"Đã lưu phiếu chấm: {da_luu.total}/100.")
            else:
                record_casting_absence(request.user, don)
                messages.success(request, "Đã ghi ứng viên vắng casting. Bạn có thể đổi lịch hoặc kết luận.")
        except RecruitmentError as e:
            messages.error(request, str(e))
        return redirect("recruitment:review_detail", pk=don.pk)
    form = ReviewForm(request.POST or None, app=don, reviewer=request.user) if duoc_quyet_dinh and don.next_statuses() else None
    if request.method == "POST" and form and form.is_valid():
        try:
            review_application(request.user, don, form.cleaned_data["status"],
                               note=form.cleaned_data["note"],
                               departments=form.cleaned_data.get("departments"),
                               special_reason=form.cleaned_data.get("special_reason", ""),
                               interview_at=form.cleaned_data["interview_at"])
        except RecruitmentError as e:
            messages.error(request, str(e))
        else:
            don.refresh_from_db()
            messages.success(request, f"Đã cập nhật: {don.get_status_display()}. "
                                      f"Ứng viên đã được thông báo.")
            return redirect("recruitment:review_list")
    nguoi_khac = (Application.objects.filter(user=don.user).exclude(pk=don.pk)
                  .select_related("round", "department"))

    sang_loc_ai = None
    co_dung_ai = False
    if duoc_quyet_dinh and request.GET.get("ai") == "1":
        from aiassist.services import screen_application
        sang_loc_ai, co_dung_ai, loi_ai = screen_application(don)
        if not co_dung_ai and loi_ai:
            messages.warning(request, f"{loi_ai} Câu hỏi gợi ý dưới đây lấy từ mẫu có sẵn.")

    return render(request, "recruitment/review_detail.html", {
        "app": don, "form": form, "others": nguoi_khac if duoc_quyet_dinh else [], "can_decide": duoc_quyet_dinh,
        "casting": casting.summary(don), "score_form": _score_form(request.user, don),
        "can_mark_absent": duoc_quyet_dinh and don.status == ApplicationStatus.INTERVIEW
                           and don.interview_at and don.interview_at <= timezone.now(),
        "ai_screening": sang_loc_ai, "ai_used": co_dung_ai,
    })


def _score_form(user, app):
    if app.status not in (ApplicationStatus.INTERVIEW, ApplicationStatus.RESERVE) or not casting.can_score(user, app):
        return None
    cua_toi = app.current_scores.filter(judge=user).first()
    return {"comment": cua_toi.comment if cua_toi else "", "rows": [
        {**dong_du_lieu, "value": cua_toi.marks.get(dong_du_lieu["key"], "") if cua_toi else ""} for dong_du_lieu in casting.rubric_for(app)]}


@require_POST
@login_required
def supplement(request, pk):
    don = get_object_or_404(Application, pk=pk, user=request.user)
    form = SupplementForm(request.POST, instance=don)
    if not form.is_valid():
        messages.error(request, "Chưa gửi được: " + " ".join(e for ds_loi in form.errors.values() for e in ds_loi))
        return redirect("recruitment:my_application")
    try:
        supplement_application(request.user, don, form.cleaned_data)
        messages.success(request, "Đã gửi hồ sơ bổ sung. Đơn quay lại hàng chờ duyệt.")
    except RecruitmentError as e:
        messages.error(request, str(e))
    return redirect("recruitment:my_application")


@recruitment_manager_required
def round_form(request, pk=None):
    """Trang tạo hoặc sửa đợt tuyển."""
    vong_moi = get_object_or_404(RecruitmentRound, pk=pk) if pk else None
    form = RoundForm(request.POST or None, instance=vong_moi)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("recruitment:review_list")
    if request.method == "POST" and form.is_valid():
        doi_tuong = form.save(commit=False)
        if not doi_tuong.created_by_id:
            doi_tuong.created_by = request.user
        doi_tuong.save()
        form.save_m2m()
        cache.delete("recruit_open")      # menu "Đang mở" cập nhật ngay
        messages.success(request, f"Đã lưu đợt tuyển '{doi_tuong.name}'.")
        return redirect(reverse("recruitment:review_list") + f"?dot={doi_tuong.pk}")
    return render(request, "recruitment/round_form.html", {"form": form, "round": vong_moi})
