"""
Giao diện Web cho Vận hành Cốt lõi CLB KMG (`/workspace/cong-viec/`, `/workspace/su-kien/`, `/workspace/ky-luat/`).

Mọi view đều kiểm tra quyền thực tế tại Backend qua `PermissionEngine` và dịch vụ `operations.services`.
"""
from __future__ import annotations

import mimetypes
import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from accounts.models import User
from events.models import EventCategory
from organization.models import (
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    Skill,
)
from organization.permissions import PermissionEngine, club_member_required
from organization.services import GovernanceError

from .models import (
    Appeal,
    AppealStatus,
    AppealTargetType,
    CheckinStatus,
    ClubEventApprovalStatus,
    ClubEventProfile,
    ClubEventScope,
    ClubTask,
    DisciplineCase,
    DisciplineStatus,
    EventAttendance,
    EventDeptRoleType,
    TaskExtensionRequest,
    TaskPriority,
    TaskReview,
    TaskReviewDecision,
    TaskSubmission,
    TaskSubmissionMode,
    TaskWorkflowStatus,
)
from .approvals import queues
from .services import (
    adjudicate_appeal,
    can_access_task_submission_file,
    can_view_club_task,
    create_and_assign_task,
    create_club_event,
    finalize_task_review,
    freeze_event_rsvp,
    propose_manual_discipline_case,
    publish_club_event,
    reassign_club_task,
    recommend_assignees_for_task,
    record_member_event_checkin,
    request_task_extension,
    resolve_discipline_case,
    respond_event_rsvp,
    review_club_event,
    review_rsvp_exemption,
    review_task_extension,
    submit_appeal,
    submit_club_event_for_approval,
    submit_task_deliverable,
    update_task_progress,
)


def _parse_local_dt(raw: str):
    if not raw:
        return None
    dt = parse_datetime(raw.strip())
    if dt is None:
        return None
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


# ---------------------------------------------------------------------------
# 1. KHÔNG GIAN CÔNG VIỆC CLB (`/workspace/cong-viec/`)
# ---------------------------------------------------------------------------
@login_required
def approvals(request):
    """Mọi việc đang chờ người này quyết định, dẫn tới phân hệ gốc để xử lý."""
    dang_xep_hang = queues(request.user)
    return render(request, "operations/approvals.html", {
        "queues": dang_xep_hang, "total": sum(q.count for q in dang_xep_hang),
        "empty_labels": [q.label for q in dang_xep_hang if not q.count],
    })


@club_member_required
def task_list(request):
    """
    Bảng điều phối & theo dõi Công việc CLB Đa Ban:
    - Thành viên xem nhiệm vụ bản thân được giao.
    - Trưởng ban / Phó ban có gói `BUNDLE_TASK_OPS` / Phó CN `PORTFOLIO_OPS` / Chủ nhiệm xem & giao nhiệm vụ trong phạm vi quyền.
    - Cố vấn thuần tuý (`INV-04` / Ma trận dòng 2) không truy cập danh sách nhiệm vụ cá nhân mà dùng Cổng Giám sát tổng hợp.
    """
    from organizing.views import work_tabs

    nguoi_thuc_hien = request.user
    boi_canh = PermissionEngine.summarize_actor_context(nguoi_thuc_hien)
    if boi_canh["is_advisor"] and not boi_canh["departments"] and not boi_canh["can_access_club_governance"]:
        raise PermissionDenied(
            "Cố vấn chỉ được xem tiến độ tổng hợp tại Cổng Giám sát. Bạn không có quyền xem nhiệm vụ cá nhân."
        )

    da_nap_san = PermissionEngine.preload_actor_permissions(nguoi_thuc_hien)
    ban_giao_duoc = PermissionEngine.departments_where(nguoi_thuc_hien, "dept.task.assign", _preloaded=da_nap_san)
    ma_ban_xem_duoc = [d.id for d in PermissionEngine.departments_where(nguoi_thuc_hien, "dept.task.view_all", _preloaded=da_nap_san)]

    if request.method == "POST" and request.POST.get("action") == "create_task":
        ban = get_object_or_404(Department, pk=request.POST.get("department_id"), is_active=True)
        han_chot = _parse_local_dt(request.POST.get("deadline", ""))
        ma_nguoi_nhan_viec = request.POST.getlist("assignee_ids")
        ds_nguoi_nhan_viec = list(User.objects.filter(pk__in=ma_nguoi_nhan_viec))
        so_ky_nang = (request.POST.get("recommended_skill_id") or "").strip()
        ky_nang_de_xuat = Skill.objects.filter(pk=so_ky_nang).first() if so_ky_nang.isdigit() else None
        id_su_kien_clb = (request.POST.get("club_event_id") or "").strip()
        su_kien_clb_mau = (
            ClubEventProfile.objects.select_related("event").filter(pk=id_su_kien_clb).first()
            if id_su_kien_clb.isdigit()
            else None
        )
        try:
            if han_chot is None:
                raise GovernanceError("Định dạng thời hạn hoàn thành (deadline) không hợp lệ.")
            viec = create_and_assign_task(
                actor=nguoi_thuc_hien,
                department=ban,
                title=request.POST.get("title", ""),
                description=request.POST.get("description", ""),
                deadline=han_chot,
                assignees=ds_nguoi_nhan_viec,
                priority=request.POST.get("priority", TaskPriority.MEDIUM),
                submission_mode=request.POST.get("submission_mode", TaskSubmissionMode.ANY_ONE),
                recommended_skill=ky_nang_de_xuat,
                event=su_kien_clb_mau.event if su_kien_clb_mau else None,
                category_tag=request.POST.get("category_tag", ""),
            )
            messages.success(
                request,
                f"Đã giao nhiệm vụ '{viec.title}' cho {len(ds_nguoi_nhan_viec)} thành viên tại {ban.name}!",
            )
            return redirect("operations:task_detail", pk=viec.pk)
        except (GovernanceError, PermissionDenied) as exc:
            messages.error(request, str(exc))

    duong_dan_ban_duoc_chon = (request.GET.get("ban") or "").strip()
    ma_ky_nang_duoc_chon = (request.GET.get("skill") or "").strip()
    loc_trang_thai = (request.GET.get("status") or "").strip()

    truy_van_viec_cua_toi = (
        ClubTask.objects.select_related("department", "event", "recommended_skill", "created_by")
        .prefetch_related("assignees__user")
        .filter(assignees__user=nguoi_thuc_hien, assignees__is_active=True)
        .distinct()
    )
    truy_van_viec_phu_trach = (
        ClubTask.objects.select_related("department", "event", "recommended_skill", "created_by")
        .prefetch_related("assignees__user")
        .filter(department_id__in=ma_ban_xem_duoc)
        .distinct()
        if ma_ban_xem_duoc
        else ClubTask.objects.none()
    )

    if duong_dan_ban_duoc_chon:
        truy_van_viec_cua_toi = truy_van_viec_cua_toi.filter(department__slug=duong_dan_ban_duoc_chon)
        truy_van_viec_phu_trach = truy_van_viec_phu_trach.filter(department__slug=duong_dan_ban_duoc_chon)
    if loc_trang_thai in TaskWorkflowStatus.values:
        truy_van_viec_cua_toi = truy_van_viec_cua_toi.filter(workflow_status=loc_trang_thai)
        truy_van_viec_phu_trach = truy_van_viec_phu_trach.filter(workflow_status=loc_trang_thai)

    viec_cua_toi = list(truy_van_viec_cua_toi[:50])
    viec_phu_trach = list(truy_van_viec_phu_trach[:80])
    viec_can_giao_lai = [t for t in viec_phu_trach if t.reassignment_needed]

    # Gợi ý nhân sự theo Skill cho Ban đang chọn (INV-01)
    ban_xem_truoc = None
    if ban_giao_duoc:
        ban_xem_truoc = next(
            (d for d in ban_giao_duoc if d.slug == duong_dan_ban_duoc_chon),
            ban_giao_duoc[0],
        )
    ky_nang_xem_truoc = (
        Skill.objects.filter(pk=ma_ky_nang_duoc_chon).first()
        if ma_ky_nang_duoc_chon.isdigit()
        else None
    )
    ung_vien_de_xuat = (
        recommend_assignees_for_task(ban_xem_truoc, skill=ky_nang_xem_truoc)
        if ban_xem_truoc is not None
        else []
    )
    moi_nguoi_giao_duoc = (
        list(
            DepartmentMembership.objects.select_related("user", "department")
            .filter(
                department__in=ban_giao_duoc,
                status=DeptMembershipStatus.ACTIVE,
                user__club_membership__status=ClubMembershipStatus.ACTIVE,
            )
            .order_by("department__display_order", "user__full_name")
        )
        if ban_giao_duoc
        else []
    )
    ds_ky_nang = list(Skill.objects.select_related("category").filter(is_active=True))
    su_kien_clb_dang_mo = list(
        ClubEventProfile.objects.select_related("event", "lead_department")
        .exclude(
            approval_status__in=[
                ClubEventApprovalStatus.CANCELLED,
                ClubEventApprovalStatus.ARCHIVED,
                ClubEventApprovalStatus.REJECTED,
            ]
        )[:30]
    )

    return render(
        request,
        "operations/task_list.html",
        {
            "my_tasks": viec_cua_toi,
            "tabs": work_tabs(nguoi_thuc_hien, "department", preloaded=da_nap_san),
            "managed_tasks": viec_phu_trach,
            "reassignment_tasks": viec_can_giao_lai,
            "assignable_depts": ban_giao_duoc,
            "preview_dept": ban_xem_truoc,
            "preview_skill": ky_nang_xem_truoc,
            "recommended_candidates": ung_vien_de_xuat,
            "all_assignable_members": moi_nguoi_giao_duoc,
            "skills": ds_ky_nang,
            "active_club_events": su_kien_clb_dang_mo,
            "priority_choices": TaskPriority.choices,
            "submission_modes": TaskSubmissionMode.choices,
            "status_choices": TaskWorkflowStatus.choices,
            "selected_dept_slug": duong_dan_ban_duoc_chon,
            "filter_status": loc_trang_thai,
            "default_deadline": (timezone.localtime() + timezone.timedelta(days=3)).strftime(
                "%Y-%m-%dT%H:%M"
            ),
        },
    )


@club_member_required
def task_detail(request, pk: int):
    """Chi tiết 10 bước thực hiện, nộp tệp Private Vault, xin gia hạn & nghiệm thu bất biến (`WF13–WF15`)."""
    viec = get_object_or_404(
        ClubTask.objects.select_related(
            "department", "event", "recommended_skill", "created_by"
        ),
        pk=pk,
    )
    nguoi_thuc_hien = request.user
    if not can_view_club_task(nguoi_thuc_hien, viec):
        raise PermissionDenied("Bạn không có quyền truy cập nhiệm vụ nội bộ này.")

    ma_nguoi_nhan_viec = viec.assignee_user_ids
    la_nguoi_nhan_viec = nguoi_thuc_hien.id in ma_nguoi_nhan_viec
    co_quyen_duyet = PermissionEngine.authorize(
        nguoi_thuc_hien, "dept.task.approve", department=viec.department
    ) or PermissionEngine.authorize(nguoi_thuc_hien, "club.dept.supervise_ops")
    # PA-04: Kể cả Trưởng ban/Chủ nhiệm nếu đang là người thực hiện cũng KHÔNG được tự nghiệm thu
    duoc_nghiem_thu_viec_nay = co_quyen_duyet and not la_nguoi_nhan_viec
    duoc_giao_lai = PermissionEngine.authorize(
        nguoi_thuc_hien, "dept.task.assign", department=viec.department
    ) or PermissionEngine.authorize(nguoi_thuc_hien, "club.dept.supervise_ops")

    if request.method == "POST":
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "update_progress":
                phan_tram_tho = (request.POST.get("progress_percent") or "").strip()
                phan_tram = int(phan_tram_tho) if phan_tram_tho.isdigit() else None
                update_task_progress(
                    actor=nguoi_thuc_hien,
                    task=viec,
                    new_status=request.POST.get("new_status", TaskWorkflowStatus.IN_PROGRESS),
                    progress_percent=phan_tram,
                )
                messages.success(request, "Đã cập nhật trạng thái tiến độ thực hiện nhiệm vụ.")

            elif hanh_dong == "submit_deliverable":
                submit_task_deliverable(
                    actor=nguoi_thuc_hien,
                    task=viec,
                    submission_note=request.POST.get("submission_note", ""),
                    evidence_url=request.POST.get("evidence_url", ""),
                    attachment=request.FILES.get("attachment"),
                )
                messages.success(
                    request,
                    "Đã nộp kết quả nhiệm vụ thành công! Tệp đính kèm (nếu có) được lưu an toàn tại Private Vault.",
                )

            elif hanh_dong == "request_extension":
                han_yeu_cau = _parse_local_dt(request.POST.get("requested_deadline", ""))
                if han_yeu_cau is None:
                    raise GovernanceError("Thời hạn đề xuất không hợp lệ.")
                request_task_extension(
                    actor=nguoi_thuc_hien,
                    task=viec,
                    requested_deadline=han_yeu_cau,
                    reason=request.POST.get("reason", ""),
                )
                messages.success(request, "Đã gửi yêu cầu xin gia hạn deadline tới cán bộ phụ trách.")

            elif hanh_dong == "review_extension":
                duoi_tep = get_object_or_404(
                    TaskExtensionRequest, pk=request.POST.get("extension_id"), task=viec
                )
                da_duyet = request.POST.get("decision") == "approve"
                review_task_extension(
                    actor=nguoi_thuc_hien,
                    extension_request=duoi_tep,
                    approved=da_duyet,
                    review_note=request.POST.get("review_note", ""),
                )
                messages.success(
                    request,
                    "Đã đồng ý gia hạn deadline." if da_duyet else "Đã từ chối yêu cầu gia hạn.",
                )

            elif hanh_dong == "finalize_review":
                diem_tho = (request.POST.get("quality_score") or "5").strip()
                diem = int(diem_tho) if diem_tho.isdigit() else 5
                lan_sua = finalize_task_review(
                    actor=nguoi_thuc_hien,
                    task=viec,
                    decision=request.POST.get("decision", ""),
                    quality_score=diem,
                    feedback=request.POST.get("feedback", ""),
                )
                messages.success(
                    request,
                    f"Đã ghi biên bản nghiệm thu bất biến: {lan_sua.get_decision_display()} ({lan_sua.quality_score}/5).",
                )

            elif hanh_dong == "reassign_task":
                ds_ma_moi = request.POST.getlist("assignee_ids")
                nguoi_dung_moi = list(User.objects.filter(pk__in=ds_ma_moi))
                reassign_club_task(
                    actor=nguoi_thuc_hien,
                    task=viec,
                    new_assignees=nguoi_dung_moi,
                    note=request.POST.get("note", ""),
                )
                messages.success(request, "Đã phân công lại nhân sự thực hiện nhiệm vụ.")

            elif hanh_dong == "appeal_review":
                lan_sua = get_object_or_404(TaskReview, pk=request.POST.get("review_id"), task=viec)
                ap = submit_appeal(
                    appellant=nguoi_thuc_hien,
                    target_type=AppealTargetType.TASK_REVIEW,
                    task_review=lan_sua,
                    reason=request.POST.get("reason", ""),
                )
                messages.success(
                    request,
                    f"Đã gửi phản hồi/khiếu nại #{ap.pk} về kết quả nghiệm thu tới Ban Chủ nhiệm.",
                )

            return redirect("operations:task_detail", pk=viec.pk)
        except (GovernanceError, PermissionDenied) as exc:
            messages.error(request, str(exc))

    ds_nguoi_nhan_viec = list(viec.assignees.select_related("user", "assigned_by"))
    ds_bai_nop = list(viec.submissions.select_related("submitted_by"))
    ds_luot_xet = list(viec.reviews.select_related("reviewer", "submission"))
    ds_duoi_tep = list(viec.extension_requests.select_related("requested_by", "reviewed_by"))
    ung_vien_cua_ban = (
        recommend_assignees_for_task(viec.department, skill=viec.recommended_skill)
        if duoc_giao_lai
        else []
    )

    return render(
        request,
        "operations/task_detail.html",
        {
            "task": viec,
            "assignees": ds_nguoi_nhan_viec,
            "submissions": ds_bai_nop,
            "reviews": ds_luot_xet,
            "extensions": ds_duoi_tep,
            "is_assignee": la_nguoi_nhan_viec,
            "has_approve_perm": co_quyen_duyet,
            "can_review_this_task": duoc_nghiem_thu_viec_nay,
            "can_reassign": duoc_giao_lai,
            "dept_candidates": ung_vien_cua_ban,
            "review_decisions": TaskReviewDecision.choices,
        },
    )


@club_member_required
def download_task_submission_file(request, submission_id: int):
    """`SEC-01`: Tải tệp đính kèm bài nộp từ `PrivateVaultStorage` sau khi xác thực quyền Backend."""
    bai_nop_moi = get_object_or_404(
        TaskSubmission.objects.select_related("task__department", "submitted_by"),
        pk=submission_id,
    )
    if not can_access_task_submission_file(request.user, bai_nop_moi):
        raise PermissionDenied("Bạn không có quyền truy cập tệp đính kèm bảo mật của bài nộp này.")
    if not bai_nop_moi.attachment:
        raise Http404("Bài nộp này không có tệp đính kèm.")
    try:
        tep_dang_mo = bai_nop_moi.attachment.open("rb")
    except FileNotFoundError as exc:
        raise Http404("Không tìm thấy tệp trên kho lưu trữ.") from exc

    ten_tep = os.path.basename(bai_nop_moi.attachment.name)
    loai_noi_dung, _ = mimetypes.guess_type(ten_tep)
    phan_hoi_ngan = FileResponse(
        tep_dang_mo,
        as_attachment=True,
        filename=ten_tep,
        content_type=loai_noi_dung or "application/octet-stream",
    )
    phan_hoi_ngan["X-Content-Type-Options"] = "nosniff"
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan


# ---------------------------------------------------------------------------
# 2. TRUNG TÂM SỰ KIỆN KÉP, PHỐI HỢP LIÊN BAN & RSVP (`WF09–WF12`)
# ---------------------------------------------------------------------------
PUBLISHED_EVENTS = (ClubEventApprovalStatus.PUBLISHED, ClubEventApprovalStatus.ONGOING,
                    ClubEventApprovalStatus.COMPLETED)


@club_member_required
def event_hub(request):
    """Không gian Sự kiện Nội bộ Ban, Sự kiện Toàn CLB (RSVP) & Đề xuất Show Công khai."""
    nguoi_thuc_hien = request.user
    PermissionEngine.require(nguoi_thuc_hien, "club.event.view_internal")

    tat_ca_ban = list(Department.objects.filter(is_active=True))
    duoc_duyet_su_kien_clb = PermissionEngine.authorize(nguoi_thuc_hien, "club.event.approve")
    ban_de_xuat_duoc = [
        d
        for d in tat_ca_ban
        if PermissionEngine.authorize(nguoi_thuc_hien, "dept.event.manage_internal", department=d)
        or duoc_duyet_su_kien_clb
    ]

    if request.method == "POST" and request.POST.get("action") == "create_club_event":
        ban_chu_tri = get_object_or_404(
            Department, pk=request.POST.get("lead_department_id"), is_active=True
        )
        bat_dau_luc = _parse_local_dt(request.POST.get("starts_at", ""))
        khoa_xac_nhan_luc = _parse_local_dt(request.POST.get("rsvp_freeze_at", ""))
        pham_vi = request.POST.get("event_scope", ClubEventScope.DEPT_INTERNAL)
        ma_ban_ho_tro = request.POST.getlist("support_department_ids")
        ds_ban_ho_tro = [
            (d, EventDeptRoleType.CO_ORGANIZER, "Phối hợp chuyên môn / vận hành sự kiện")
            for d in Department.objects.filter(pk__in=ma_ban_ho_tro, is_active=True)
            if d.id != ban_chu_tri.id
        ]
        try:
            if bat_dau_luc is None:
                raise GovernanceError("Thời gian diễn ra sự kiện không hợp lệ.")
            ho_so = create_club_event(
                actor=nguoi_thuc_hien,
                lead_department=ban_chu_tri,
                name=request.POST.get("name", ""),
                location=request.POST.get("location", ""),
                starts_at=bat_dau_luc,
                rsvp_freeze_at=khoa_xac_nhan_luc,
                event_scope=pham_vi,
                category=request.POST.get("category", EventCategory.MUSIC),
                capacity=int(request.POST.get("capacity") or 100),
                budget=int(request.POST.get("budget") or 0),
                description=request.POST.get("description", ""),
                proposal_note=request.POST.get("proposal_note", ""),
                supporting_departments=ds_ban_ho_tro,
            )
            if request.POST.get("submit_immediately") == "1":
                submit_club_event_for_approval(nguoi_thuc_hien, ho_so)
            messages.success(
                request,
                f"Đã tạo kế hoạch sự kiện '{ho_so.event.name}' ({ho_so.get_event_scope_display()}).",
            )
            return redirect("operations:event_detail", pk=ho_so.pk)
        except (GovernanceError, PermissionDenied) as exc:
            messages.error(request, str(exc))

    ma_ban_dang_hoat_dong = PermissionEngine.get_active_department_ids(nguoi_thuc_hien)
    duoc_giam_sat_tat_ca = (
        duoc_duyet_su_kien_clb
        or PermissionEngine.authorize(nguoi_thuc_hien, "club.overview.supervise")
    )
    qs = (
        ClubEventProfile.objects.select_related(
            "event", "lead_department", "proposed_by", "approved_by", "policy_version"
        )
        .prefetch_related("department_roles__department")
        .order_by("-event__starts_at")
    )
    if not duoc_giam_sat_tat_ca:
        qs = qs.filter(
            Q(approval_status__in=PUBLISHED_EVENTS)
            | Q(lead_department_id__in=ma_ban_dang_hoat_dong)
            | Q(department_roles__department_id__in=ma_ban_dang_hoat_dong)
        ).distinct()

    ds_su_kien_clb = list(qs[:60])
    xac_nhan_cua_toi = {
        diem_danh.club_event_id: diem_danh
        for diem_danh in EventAttendance.objects.filter(
            user=nguoi_thuc_hien, club_event_id__in=[ce.id for ce in ds_su_kien_clb]
        )
    }
    for ce in ds_su_kien_clb:
        ce.my_attendance = xac_nhan_cua_toi.get(ce.id)

    su_kien_cho_bcn = [
        ce
        for ce in ds_su_kien_clb
        if ce.approval_status == ClubEventApprovalStatus.SUBMITTED
        and ce.event_scope in (ClubEventScope.CLUB_WIDE, ClubEventScope.PUBLIC_SHOW)
    ]

    return render(
        request,
        "operations/event_hub.html",
        {
            "club_events": ds_su_kien_clb,
            "pending_bcn_events": su_kien_cho_bcn,
            "departments": tat_ca_ban,
            "proposable_depts": ban_de_xuat_duoc,
            "can_approve_club_event": duoc_duyet_su_kien_clb,
            "scope_choices": ClubEventScope.choices,
            "category_choices": EventCategory.choices,
            "default_starts": (timezone.localtime() + timezone.timedelta(days=7)).strftime(
                "%Y-%m-%dT19:00"
            ),
            "default_freeze": (timezone.localtime() + timezone.timedelta(days=5)).strftime(
                "%Y-%m-%dT23:59"
            ),
        },
    )


@club_member_required
def event_detail(request, pk: int):
    """Chi tiết sự kiện nội bộ/kép, phê duyệt BCN, phản hồi RSVP & điểm danh tách rời quota vé."""
    su_kien_clb = get_object_or_404(
        ClubEventProfile.objects.select_related(
            "event", "lead_department", "proposed_by", "approved_by", "policy_version"
        ),
        pk=pk,
    )
    nguoi_thuc_hien = request.user
    PermissionEngine.require(nguoi_thuc_hien, "club.event.view_internal")

    duoc_quan_ly_ban_chu_tri = PermissionEngine.authorize(
        nguoi_thuc_hien, "dept.event.manage_internal", department=su_kien_clb.lead_department
    )
    duoc_duyet_cap_bcn = PermissionEngine.authorize(nguoi_thuc_hien, "club.event.approve")
    if su_kien_clb.approval_status not in PUBLISHED_EVENTS and not (
            duoc_quan_ly_ban_chu_tri or duoc_duyet_cap_bcn or PermissionEngine.authorize(nguoi_thuc_hien, "club.overview.supervise")
            or PermissionEngine.get_active_department_ids(nguoi_thuc_hien) & {
                su_kien_clb.lead_department_id, *su_kien_clb.department_roles.values_list("department_id", flat=True)}):
        raise Http404
    duoc_duyet_muc_nay = (
        duoc_duyet_cap_bcn
        if su_kien_clb.event_scope in (ClubEventScope.CLUB_WIDE, ClubEventScope.PUBLIC_SHOW)
        else (duoc_quan_ly_ban_chu_tri or duoc_duyet_cap_bcn)
    )
    duoc_quan_ly_xac_nhan = (
        duoc_duyet_cap_bcn
        or PermissionEngine.authorize(nguoi_thuc_hien, "club.event.configure_rsvp")
        or duoc_quan_ly_ban_chu_tri
    )
    la_thanh_vien_hieu_luc = nguoi_thuc_hien.club_status == ClubMembershipStatus.ACTIVE

    if request.method == "POST":
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "submit_proposal":
                submit_club_event_for_approval(nguoi_thuc_hien, su_kien_clb)
                messages.success(request, "Đã gửi tờ trình sự kiện lên cấp phê duyệt.")

            elif hanh_dong == "review_event":
                da_duyet = request.POST.get("decision") == "approve"
                tu_cong_bo = request.POST.get("auto_publish") == "1"
                review_club_event(
                    actor=nguoi_thuc_hien,
                    club_event=su_kien_clb,
                    approved=da_duyet,
                    review_note=request.POST.get("review_note", ""),
                    auto_publish=tu_cong_bo,
                )
                messages.success(
                    request,
                    "Đã phê duyệt kế hoạch sự kiện!"
                    if da_duyet
                    else "Đã từ chối đề xuất sự kiện.",
                )

            elif hanh_dong == "publish_event":
                publish_club_event(actor=nguoi_thuc_hien, club_event=su_kien_clb)
                messages.success(
                    request,
                    "Đã ban hành sự kiện và mở xác nhận tham gia.",
                )

            elif hanh_dong == "respond_rsvp":
                se_tham_du = request.POST.get("rsvp_choice") == "attending"
                diem_danh = respond_event_rsvp(
                    actor=nguoi_thuc_hien,
                    club_event=su_kien_clb,
                    attending=se_tham_du,
                    decline_reason=request.POST.get("decline_reason", ""),
                )
                messages.success(
                    request,
                    f"Đã ghi nhận phản hồi của bạn: {diem_danh.get_rsvp_status_display()}.",
                )

            elif hanh_dong == "review_exemption":
                diem_danh = get_object_or_404(
                    EventAttendance,
                    pk=request.POST.get("attendance_id"),
                    club_event=su_kien_clb,
                )
                duoc_mien = request.POST.get("decision") == "exempt"
                review_rsvp_exemption(
                    actor=nguoi_thuc_hien,
                    attendance=diem_danh,
                    exempted=duoc_mien,
                    note=request.POST.get("note", ""),
                )
                messages.success(
                    request,
                    f"Đã cập nhật đơn xin vắng của {diem_danh.user.public_name}: {diem_danh.get_rsvp_status_display()}.",
                )

            elif hanh_dong == "freeze_rsvp":
                so_dem = freeze_event_rsvp(su_kien_clb, actor=nguoi_thuc_hien)
                messages.info(
                    request,
                    f"Đã chốt danh sách tham gia ({so_dem} thành viên chưa phản hồi được chuyển sang Mặc định tham gia).",
                )

            elif hanh_dong == "checkin_member":
                diem_danh = get_object_or_404(
                    EventAttendance,
                    pk=request.POST.get("attendance_id"),
                    club_event=su_kien_clb,
                )
                record_member_event_checkin(
                    actor=nguoi_thuc_hien,
                    attendance=diem_danh,
                    checkin_status=request.POST.get("checkin_status", CheckinStatus.PRESENT),
                )
                messages.success(
                    request,
                    f"Đã điểm danh {diem_danh.user.public_name}: {diem_danh.get_checkin_status_display()}.",
                )

            return redirect("operations:event_detail", pk=su_kien_clb.pk)
        except (GovernanceError, PermissionDenied) as exc:
            messages.error(request, str(exc))

    vai_tro_o_ban = list(su_kien_clb.department_roles.select_related("department"))
    ds_diem_danh = list(
        su_kien_clb.attendances.select_related("user", "exemption_reviewed_by", "checked_in_by")
    )
    luot_diem_danh_cua_toi = next((a for a in ds_diem_danh if a.user_id == nguoi_thuc_hien.id), None)
    viec_cua_su_kien = [
        t
        for t in su_kien_clb.event.club_tasks.select_related("department").prefetch_related(
            "assignees__user"
        )
        if can_view_club_task(nguoi_thuc_hien, t)
    ]

    tom_tat_xac_nhan = {
        "total": len(ds_diem_danh),
        "confirmed": sum(
            1
            for a in ds_diem_danh
            if a.rsvp_status in ("CONFIRMED_ATTENDING", "AUTO_COMMITTED")
        ),
        "pending": sum(1 for a in ds_diem_danh if a.rsvp_status == "PENDING_RESPONSE"),
        "declined_pending": sum(
            1 for a in ds_diem_danh if a.rsvp_status == "DECLINED_PENDING"
        ),
        "exempted": sum(
            1
            for a in ds_diem_danh
            if a.rsvp_status in ("DECLINED_EXEMPTED", "EXEMPT_SUSPENDED")
        ),
    }

    return render(
        request,
        "operations/event_detail.html",
        {
            "club_event": su_kien_clb,
            "dept_roles": vai_tro_o_ban,
            "attendances": ds_diem_danh,
            "my_attendance": luot_diem_danh_cua_toi,
            "event_tasks": viec_cua_su_kien,
            "rsvp_summary": tom_tat_xac_nhan,
            "can_manage_lead": duoc_quan_ly_ban_chu_tri,
            "can_approve_this": duoc_duyet_muc_nay,
            "can_manage_rsvp": duoc_quan_ly_xac_nhan,
            "is_active_member": la_thanh_vien_hieu_luc,
            "checkin_choices": CheckinStatus.choices,
        },
    )


# ---------------------------------------------------------------------------
# 3. TRUNG TÂM CẢNH BÁO CHUYÊN CẦN & KHIẾU NẠI ĐỘC LẬP (`/workspace/ky-luat/`)
# ---------------------------------------------------------------------------
@club_member_required
def discipline_center(request):
    """
    Trung tâm Cảnh báo Chuyên cần Minh bạch (`> 3` lần vi phạm — Cấm tự khoá `R04`) & Khiếu nại Độc lập (`WF23–WF24`):
    - Thành viên xem cảnh báo của chính mình và gửi giải trình/khiếu nại.
    - Trưởng ban đề xuất xem xét thành viên trong Ban.
    - Chủ nhiệm / Phó CN Nhân sự xem xét thủ công hồ sơ `FLAGGED` và thụ lý độc lập `Appeal`.
    - Cố vấn chỉ xem ở chế độ `READ_ONLY` (0 nút chỉnh sửa — `INV-04`).
    """
    nguoi_thuc_hien = request.user
    duoc_phan_xu = PermissionEngine.authorize(nguoi_thuc_hien, "club.member.suspend_temporary")
    duoc_giam_sat = PermissionEngine.authorize(nguoi_thuc_hien, "club.overview.supervise")
    tat_ca_ban = list(Department.objects.filter(is_active=True))
    ban_de_xuat_duoc = [
        d
        for d in tat_ca_ban
        if PermissionEngine.authorize(nguoi_thuc_hien, "dept.evaluation.propose", department=d)
        or duoc_phan_xu
    ]

    if request.method == "POST":
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "propose_case":
                doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("target_user_id"))
                id_ban = (request.POST.get("department_id") or "").strip()
                ban = Department.objects.filter(pk=id_ban).first() if id_ban.isdigit() else None
                vu_viec = propose_manual_discipline_case(
                    actor=nguoi_thuc_hien,
                    target_user=doi_tuong_nhan,
                    department=ban,
                    summary=request.POST.get("summary", ""),
                    evidence_note=request.POST.get("evidence_note", ""),
                )
                messages.success(
                    request,
                    f"Đã lập hồ sơ đề xuất xem xét #{vu_viec.pk} trình Ban Chủ nhiệm.",
                )

            elif hanh_dong == "resolve_case":
                vu_viec = get_object_or_404(DisciplineCase, pk=request.POST.get("case_id"))
                resolve_discipline_case(
                    actor=nguoi_thuc_hien,
                    case=vu_viec,
                    new_status=request.POST.get("new_status", ""),
                    resolution_note=request.POST.get("resolution_note", ""),
                )
                messages.success(
                    request,
                    f"Đã cập nhật kết luận xem xét hồ sơ #{vu_viec.pk}: {vu_viec.get_status_display()}.",
                )

            elif hanh_dong == "submit_appeal":
                ma_vu_viec = (request.POST.get("discipline_case_id") or "").strip()
                vu_ky_luat = (
                    get_object_or_404(DisciplineCase, pk=ma_vu_viec)
                    if ma_vu_viec.isdigit()
                    else None
                )
                ap = submit_appeal(
                    appellant=nguoi_thuc_hien,
                    target_type=AppealTargetType.DISCIPLINE_CASE,
                    discipline_case=vu_ky_luat,
                    reason=request.POST.get("reason", ""),
                    evidence_url=request.POST.get("evidence_url", ""),
                )
                messages.success(
                    request,
                    f"Đã gửi đơn giải trình / khiếu nại #{ap.pk} thành công.",
                )

            elif hanh_dong == "adjudicate_appeal":
                ap = get_object_or_404(Appeal, pk=request.POST.get("appeal_id"))
                adjudicate_appeal(
                    actor=nguoi_thuc_hien,
                    appeal=ap,
                    decision_status=request.POST.get("decision_status", ""),
                    decision_note=request.POST.get("decision_note", ""),
                )
                messages.success(
                    request,
                    f"Đã ban hành phán quyết độc lập cho đơn khiếu nại #{ap.pk}.",
                )

            return redirect("operations:discipline_center")
        except (GovernanceError, PermissionDenied) as exc:
            messages.error(request, str(exc))

    vu_viec_cua_toi = list(
        DisciplineCase.objects.select_related("department", "reviewed_by", "policy_version")
        .filter(target_user=nguoi_thuc_hien)
        .order_by("-created_at")
    )
    khieu_nai_cua_toi = list(
        Appeal.objects.select_related("discipline_case", "task_review", "decided_by")
        .filter(appellant=nguoi_thuc_hien)
        .order_by("-created_at")
    )

    if duoc_phan_xu or duoc_giam_sat:
        vu_viec_phu_trach = list(
            DisciplineCase.objects.select_related(
                "target_user", "department", "created_by", "reviewed_by", "policy_version"
            ).order_by("-created_at")[:60]
        )
        khieu_nai_phu_trach = list(
            Appeal.objects.select_related(
                "appellant", "discipline_case", "task_review__task", "original_actor", "decided_by"
            ).order_by("-created_at")[:60]
        )
    elif ban_de_xuat_duoc:
        vu_viec_phu_trach = list(
            DisciplineCase.objects.select_related(
                "target_user", "department", "created_by", "reviewed_by"
            )
            .filter(department__in=ban_de_xuat_duoc)
            .order_by("-created_at")[:40]
        )
        khieu_nai_phu_trach = []
    else:
        vu_viec_phu_trach = []
        khieu_nai_phu_trach = []

    nguoi_du_dieu_kien = (
        list(
            ClubMembership.objects.select_related("user")
            .filter(status=ClubMembershipStatus.ACTIVE)
            .exclude(user=nguoi_thuc_hien)
            .order_by("member_code")
        )
        if ban_de_xuat_duoc
        else []
    )

    return render(
        request,
        "operations/discipline_center.html",
        {
            "my_cases": vu_viec_cua_toi,
            "my_appeals": khieu_nai_cua_toi,
            "managed_cases": vu_viec_phu_trach,
            "managed_appeals": khieu_nai_phu_trach,
            "proposable_depts": ban_de_xuat_duoc,
            "eligible_targets": nguoi_du_dieu_kien,
            "can_adjudicate": duoc_phan_xu,
            "can_supervise": duoc_giam_sat,
            "resolution_choices": [
                (DisciplineStatus.UNDER_REVIEW, "Đang xác minh & lắng nghe giải trình"),
                (DisciplineStatus.EXEMPTED_DISMISSED, "Miễn trừ / Đóng hồ sơ không kỷ luật"),
                (DisciplineStatus.WARNING_ISSUED, "Nhắc nhở / Cảnh cáo chính thức"),
                (DisciplineStatus.SUSPENSION_APPLIED, "Ra quyết định tạm khoá tư cách thành viên"),
            ],
            "appeal_decision_choices": [
                (AppealStatus.UNDER_REVIEW, "Tiếp nhận thụ lý độc lập"),
                (AppealStatus.UPHELD, "Giữ nguyên quyết định ban đầu"),
                (AppealStatus.OVERTURNED, "Chấp nhận khiếu nại và khôi phục hoặc hủy quyết định cũ"),
            ],
        },
    )
