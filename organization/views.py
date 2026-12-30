"""
Giao diện Web cho Không gian Nội bộ Nền tảng (`/workspace/`) — Phase 1 Core Foundation.

Bao gồm:
1. Không gian thành viên/cán bộ đa ban (`/workspace/`) — hiển thị thẻ chọn Ban (không tự ép vào 1 Ban),
   hồ sơ kỹ năng cá nhân, lịch sử vòng đời cá nhân.
2. Cổng ứng tuyển từ Guest lên Thành viên CLB (`/workspace/ung-tuyen/`).
3. Trang Ban chuyên trách (`/workspace/ban/<slug>/`) — tự động chuyển giữa `MANAGE`, `MEMBER`
   và `READ_ONLY` (khi xem chéo ban hoặc Cố vấn ghé xem).
4. Trung tâm Quản trị Tổ chức & Phân quyền (`/workspace/quan-tri/`).
5. Cổng Giám sát Độc lập cho Cố vấn (`/workspace/giam-sat/`).
6. Sổ cái Lịch sử Thành viên Bất biến (`/workspace/thanh-vien/<id>/lich-su/`).
"""
from __future__ import annotations

from datetime import datetime, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from accounts.models import User
from accounts.services import resolve_post_login_url

from . import transfers
from .forms import MembershipApplicationForm, UserSkillDeclareForm
from .models import (
    DepartmentTransferRequest,
    ApplicationStatus,
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    GrantBundleCode,
    MemberLifecycleEvent,
    MembershipApplication,
    PermissionGrant,
    PolicyVersion,
    Position,
    PositionCode,
    ResourceAccessRule,
    UserSkill,
    serialize_member_contact_for_viewer,
)
from .permissions import (
    CLUB_DUTY_PERMISSIONS,
    DEPUTY_HEAD_BUNDLE_PERMISSIONS,
    PermissionEngine,
    RETIRED_BUNDLES,
    VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS,
    club_member_required,
)
from .services import (
    GovernanceError,
    add_member_to_department,
    appoint_officer,
    appointing_permission,
    approve_club_member,
    declare_user_skill,
    default_term_end,
    end_appointment,
    extend_appointment,
    grant_delegated_permissions,
    restore_club_member,
    revoke_permission_grant,
    screen_membership_application,
    submit_membership_application,
    mark_member_left_club,
    suspend_club_member,
    transfer_member_department,
    verify_user_skill,
)


def _end_of_day(raw: str):
    """Cuối ngày đã chọn theo giờ Việt Nam, hoặc None khi bỏ trống / sai định dạng."""
    try:
        ngay = parse_date(raw or "")
    except ValueError:
        ngay = None
    return timezone.make_aware(datetime.combine(ngay, time(23, 59, 59))) if ngay else None


@club_member_required
def workspace_home(request):
    """
    Trang Câu lạc bộ: thẻ thành viên, Ban, chức vụ, kỹ năng, chuyển Ban và lịch sử sinh hoạt.
    Công việc, lịch và thông báo nằm ở Tổng quan (`pages:dashboard`).
    - Nếu là Cố vấn thuần túy (không có thẻ thành viên ACTIVE và không giữ chức điều hành),
      chuyển thẳng sang Cổng Giám sát `/workspace/giam-sat/`.
    - Nếu thuộc >= 2 Ban: hiển thị toàn bộ danh sách Ban để thành viên tự chọn ngữ cảnh làm việc.
    """
    nguoi_thuc_hien = request.user
    dau_vao_quyen = PermissionEngine.preload_actor_permissions(nguoi_thuc_hien)
    boi_canh = PermissionEngine.summarize_actor_context(nguoi_thuc_hien, _preloaded=dau_vao_quyen)
    if boi_canh["is_advisor"] and not boi_canh["departments"] and not boi_canh["can_access_club_governance"]:
        return redirect("organization:advisor_overview")

    tat_ca_ban = list(
        Department.objects.filter(is_active=True).annotate(
            active_member_count=Count(
                "memberships",
                filter=Q(memberships__status=DeptMembershipStatus.ACTIVE),
            )
        )
    )
    che_do_ban_cua_toi = {d["id"]: d["access_mode"] for d in boi_canh["departments"]}
    ma_ban_cua_toi = set(che_do_ban_cua_toi.keys())
    ma_bo_nhiem_o_ban = {
        a["department_id"]
        for a in boi_canh["appointments"]
        if a["scope_type"] == "DEPARTMENT" and a["department_id"]
    }
    ban_cua_toi = []
    cac_ban_khac = []
    for ban in tat_ca_ban:
        if ban.id in che_do_ban_cua_toi:
            che_do = che_do_ban_cua_toi[ban.id]
        elif boi_canh["club_status"] == ClubMembershipStatus.SUSPENDED:
            che_do = "DENIED"
        elif boi_canh["is_server_admin"] or boi_canh["is_chairman"]:
            che_do = "MANAGE"
        elif boi_canh["is_vice_chairman"] or ban.id in ma_bo_nhiem_o_ban:
            che_do = PermissionEngine.get_department_access_mode(nguoi_thuc_hien, ban)
        elif (
            boi_canh["club_status"] == ClubMembershipStatus.ACTIVE and ma_ban_cua_toi
        ) or boi_canh["appointments"]:
            che_do = "READ_ONLY"
        else:
            che_do = "DENIED"
        muc = {
            "dept": ban,
            "access_mode": che_do,
            "member_count": ban.active_member_count,
        }
        if ban.id in ma_ban_cua_toi or che_do == "MANAGE":
            ban_cua_toi.append(muc)
        else:
            cac_ban_khac.append(muc)

    form_ky_nang = UserSkillDeclareForm(request.POST or None)
    if request.method == "POST" and request.POST.get("action") == "declare_skill":
        if not boi_canh["departments"] and not boi_canh["is_chairman"]:
            raise PermissionDenied("Chức năng khai báo kỹ năng dành cho thành viên CLB.")
        if form_ky_nang.is_valid():
            us = declare_user_skill(
                user=nguoi_thuc_hien,
                skill=form_ky_nang.cleaned_data["skill"],
                proficiency=form_ky_nang.cleaned_data["proficiency"],
                experience_note=form_ky_nang.cleaned_data["experience_note"],
                evidence_url=form_ky_nang.cleaned_data["evidence_url"],
            )
            messages.success(
                request,
                f"Đã lưu kỹ năng '{us.skill.name}' (trạng thái: Chờ Ban xác minh).",
            )
            return redirect("organization:workspace_home")

    ky_nang_cua_toi = list(nguoi_thuc_hien.user_skills.select_related("skill__category", "verified_by"))
    vong_doi_cua_toi = list(nguoi_thuc_hien.lifecycle_events.select_related("department", "actor")[:8])

    return render(
        request,
        "organization/workspace_home.html",
        {
            "actor_ctx": boi_canh,
            "actor_permission_inputs": dau_vao_quyen,
            "my_depts": ban_cua_toi,
            "other_depts": cac_ban_khac,
            "my_skills": ky_nang_cua_toi,
            "skill_form": form_ky_nang,
            "my_lifecycle": vong_doi_cua_toi,
            "my_transfers": list(nguoi_thuc_hien.transfer_requests.select_related("from_department", "to_department")[:3]),
            "transfer_to": transfers.destinations(nguoi_thuc_hien) if boi_canh["club_status"] == ClubMembershipStatus.ACTIVE else [],
        },
    )


@login_required
def apply_membership(request):
    """Trang dành cho tài khoản Guest nộp đơn xin gia nhập CLB KMG (`WF01`)."""
    if request.user.club_status == ClubMembershipStatus.ACTIVE:
        messages.info(request, "Bạn đã là thành viên chính thức của CLB KMG.")
        return redirect("organization:workspace_home")

    don_da_co = list(
        request.user.membership_applications.select_related(
            "primary_department", "secondary_department", "screened_by", "reviewed_by"
        )
    )
    co_muc_cho = any(
        a.status in (ApplicationStatus.SUBMITTED, ApplicationStatus.DEPT_SCREENED)
        for a in don_da_co
    )
    form = MembershipApplicationForm(request.POST or None)
    if request.method == "POST" and not co_muc_cho and form.is_valid():
        try:
            submit_membership_application(
                user=request.user,
                primary_department=form.cleaned_data["primary_department"],
                secondary_department=form.cleaned_data["secondary_department"],
                declared_skills_text=form.cleaned_data["declared_skills_text"],
                portfolio_url=form.cleaned_data["portfolio_url"],
                motivation=form.cleaned_data["motivation"],
            )
            messages.success(
                request,
                "Đã gửi đơn ứng tuyển gia nhập CLB KMG! Ban chuyên môn sẽ sơ duyệt hồ sơ của bạn.",
            )
            return redirect("organization:apply_membership")
        except GovernanceError as exc:
            messages.error(request, str(exc))

    return render(
        request,
        "organization/apply_membership.html",
        {
            "form": form,
            "existing_apps": don_da_co,
            "has_pending": co_muc_cho,
        },
    )


@club_member_required
def department_detail(request, slug: str):
    """
    Trang không gian của từng Ban (`/workspace/ban/<slug>/`).
    - Tự động hiển thị và khóa quyền theo `access_mode` (`MANAGE` | `MEMBER` | `READ_ONLY`).
    - Khi ở chế độ `READ_ONLY` chéo ban: chỉ xem thông tin chung, nhân sự (ẩn PII riêng tư),
      tiến độ tổng hợp; ẩn toàn bộ thao tác quản trị & tài liệu mật.
    """
    ban = get_object_or_404(Department, slug=slug, is_active=True)
    PermissionEngine.require(request.user, "dept.page.view", department=ban)
    che_do_truy_cap = PermissionEngine.get_department_access_mode(request.user, ban)

    duoc_quan_ly_thanh_vien = PermissionEngine.authorize(
        request.user, "dept.member.manage", department=ban
    )
    duoc_sang_loc_don = PermissionEngine.authorize(
        request.user, "dept.member.screen", department=ban
    )
    duoc_xac_nhan_ky_nang = PermissionEngine.authorize(
        request.user, "dept.skill.verify", department=ban
    )
    duoc_bo_nhiem_pho = PermissionEngine.authorize(
        request.user, "dept.deputy.appoint", department=ban
    )
    duoc_uy_quyen = PermissionEngine.authorize(
        request.user, "dept.permission.delegate", department=ban
    )
    duoc_giao_viec = PermissionEngine.authorize(
        request.user, "dept.task.assign", department=ban
    )

    bay_gio = timezone.now()
    ds_can_bo = list(
        Appointment.objects.select_related("user", "position")
        .prefetch_related("permission_grants")
        .filter(department=ban, is_active=True, ended_at__isnull=True)
        .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=bay_gio))
        .order_by("position__rank_order", "started_at")
    )

    tu_cach_tho = list(
        DepartmentMembership.objects.select_related(
            "user", "user__profile", "user__club_membership"
        )
        .prefetch_related("user__user_skills__skill")
        .filter(department=ban, status=DeptMembershipStatus.ACTIVE)
        .order_by("user__full_name", "user__username")
    )
    danh_sach_lop = []
    for dm in tu_cach_tho:
        lien_he = serialize_member_contact_for_viewer(
            request.user, dm.user, can_manage_target=duoc_quan_ly_thanh_vien
        )
        danh_sach_lop.append(
            {
                "membership": dm,
                "user": dm.user,
                "contact": lien_he,
                "verified_skills": [
                    us
                    for us in dm.user.user_skills.all()
                    if us.verification_status == "VERIFIED"
                ],
            }
        )

    ky_nang_cho = []
    if duoc_xac_nhan_ky_nang:
        ds_id_thanh_vien = [dm.user_id for dm in tu_cach_tho]
        ky_nang_cho = list(
            UserSkill.objects.select_related("user", "skill__category")
            .filter(user_id__in=ds_id_thanh_vien, verification_status="SELF_DECLARED")
            .order_by("-created_at")
        )

    ds_don_cho = []
    if duoc_sang_loc_don:
        ds_don_cho = list(
            MembershipApplication.objects.select_related("user")
            .filter(primary_department=ban, status=ApplicationStatus.SUBMITTED)
            .order_by("created_at")
        )

    # Danh sách tài nguyên / tài liệu mẫu của Ban để minh họa Resource ACL (`Skill != Permission`)
    ds_tai_nguyen = []
    for quy_tac in ban.resource_rules.select_related("recommended_skill").all():
        ds_tai_nguyen.append(
            {
                "rule": quy_tac,
                "can_access": PermissionEngine.can_access_resource(request.user, quy_tac),
            }
        )

    goi_quyen_cho_pho = [
        (ma, GrantBundleCode(ma).label)
        for ma in DEPUTY_HEAD_BUNDLE_PERMISSIONS.keys()
    ]
    pho_ban_duong_nhiem = [a for a in ds_can_bo if a.position.code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER)]

    # Phase 2 — Tiến độ công việc & sự kiện của Ban (khoá cứng READ_ONLY chéo Ban)
    from operations.models import (
        ClubEventApprovalStatus,
        ClubEventProfile,
        ClubTask,
        TaskWorkflowStatus,
    )

    trang_thai_da_chot = [
        TaskWorkflowStatus.APPROVED,
        TaskWorkflowStatus.REJECTED,
        TaskWorkflowStatus.CANCELLED,
    ]
    truy_van_viec_ban = ClubTask.objects.filter(department=ban)
    tong_viec = truy_van_viec_ban.count()
    viec_da_duyet = truy_van_viec_ban.filter(workflow_status=TaskWorkflowStatus.APPROVED).count()
    so_viec_dang_mo = truy_van_viec_ban.exclude(workflow_status__in=trang_thai_da_chot).count()
    viec_qua_han = (
        truy_van_viec_ban.exclude(workflow_status__in=trang_thai_da_chot)
        .filter(deadline__lt=bay_gio)
        .count()
    )
    viec_can_giao_lai = truy_van_viec_ban.filter(reassignment_needed=True).count()
    thong_ke_viec_ban = {
        "total": tong_viec,
        "approved": viec_da_duyet,
        "open": so_viec_dang_mo,
        "overdue": viec_qua_han,
        "reassignment": viec_can_giao_lai,
        "completion_rate": round((viec_da_duyet / tong_viec) * 100) if tong_viec else 0,
    }

    duoc_xem_moi_viec = PermissionEngine.authorize(
        request.user, "dept.task.view_all", department=ban
    ) or PermissionEngine.authorize(request.user, "club.dept.supervise_ops")
    duoc_xem_viec_ca_nhan = PermissionEngine.authorize(
        request.user, "dept.task.view_personal_self", department=ban
    )
    if duoc_xem_moi_viec:
        pham_vi_xem_viec = "DEPT_ALL"
        viec_cua_ban = list(
            truy_van_viec_ban.select_related("recommended_skill")
            .prefetch_related("assignees__user")
            .exclude(workflow_status=TaskWorkflowStatus.CANCELLED)
            .order_by("deadline")[:8]
        )
    elif duoc_xem_viec_ca_nhan:
        pham_vi_xem_viec = "PERSONAL_SELF"
        viec_cua_ban = list(
            truy_van_viec_ban.select_related("recommended_skill")
            .prefetch_related("assignees__user")
            .filter(assignees__user=request.user, assignees__is_active=True)
            .exclude(workflow_status=TaskWorkflowStatus.CANCELLED)
            .distinct()
            .order_by("deadline")[:8]
        )
    else:
        pham_vi_xem_viec = "AGGREGATE_ONLY"
        viec_cua_ban = []

    truy_van_su_kien_ban = (
        ClubEventProfile.objects.select_related("event", "lead_department")
        .filter(Q(lead_department=ban) | Q(department_roles__department=ban))
        .distinct()
    )
    duoc_quan_ly_su_kien_ban = PermissionEngine.authorize(
        request.user, "dept.event.manage_internal", department=ban
    ) or PermissionEngine.authorize(request.user, "club.event.approve")
    if not (che_do_truy_cap == "MANAGE" or duoc_quan_ly_su_kien_ban):
        truy_van_su_kien_ban = truy_van_su_kien_ban.filter(
            approval_status__in=[
                ClubEventApprovalStatus.PUBLISHED,
                ClubEventApprovalStatus.ONGOING,
                ClubEventApprovalStatus.COMPLETED,
            ]
        )
    su_kien_cua_ban = list(truy_van_su_kien_ban.order_by("-event__starts_at")[:6])

    # Phase 3 — Cổng Ban Chuyên biệt (Showcase, Đào tạo, Lịch tập, Đề xuất & Kho Tài liệu Mật)
    from programs.models import (
        DepartmentProposal,
        DepartmentShowcaseItem,
        PracticeSession,
        ShowcaseItemType,
        TrainingCourse,
    )
    from programs.services import (
        _is_pure_advisor,
        can_access_document,
        can_view_proposal,
        filter_accessible_documents,
    )

    nguoi_lam_la_co_van = _is_pure_advisor(request.user)
    tiet_muc_tho = list(
        DepartmentShowcaseItem.objects.select_related("linked_document", "created_by").filter(
            department=ban
        )
    )
    ds_tiet_muc = [
        {
            "item": sc,
            "can_access_doc": (
                sc.linked_document_id is not None
                and can_access_document(request.user, sc.linked_document)
            ),
        }
        for sc in tiet_muc_tho
    ]
    duoc_them_tiet_muc = (not nguoi_lam_la_co_van) and (
        PermissionEngine.authorize(request.user, "dept.event.manage_internal", department=ban)
        or PermissionEngine.authorize(request.user, "dept.training.manage", department=ban)
        or PermissionEngine.authorize(request.user, "dept.document.manage", department=ban)
        or PermissionEngine.authorize(request.user, "club.dept.supervise_ops")
    )
    khoa_hoc_cua_ban = list(
        TrainingCourse.objects.select_related("instructor", "target_skill")
        .prefetch_related("enrollments")
        .filter(department=ban)[:8]
    )
    truy_van_buoi_tap_ban = PracticeSession.objects.select_related(
        "lead_coordinator", "club_event__event"
    ).prefetch_related("participants__user").filter(department=ban)
    so_buoi_tap_cua_ban = truy_van_buoi_tap_ban.count()
    buoi_tap_cua_ban = [] if che_do_truy_cap == "READ_ONLY" else list(truy_van_buoi_tap_ban[:8])
    de_xuat_cua_ban = [
        p
        for p in DepartmentProposal.objects.select_related("proposer", "department").filter(
            department=ban
        )
        if can_view_proposal(request.user, p)
    ][:8]
    tai_lieu_kho_ban = filter_accessible_documents(request.user, department=ban)[:10]
    the_dang_mo = (request.GET.get("tab") or "overview").strip()
    if the_dang_mo not in ("overview", "ops", "specialty", "training", "proposals", "vault"):
        the_dang_mo = "overview"

    return render(
        request,
        "organization/department_detail.html",
        {
            "dept": ban,
            "access_mode": che_do_truy_cap,
            "active_tab": the_dang_mo,
            "officers": ds_can_bo,
            "active_deputies": pho_ban_duong_nhiem,
            "roster": danh_sach_lop,
            "pending_skills": ky_nang_cho,
            "pending_applications": ds_don_cho,
            "resources": ds_tai_nguyen,
            "deputy_bundle_choices": goi_quyen_cho_pho,
            "dept_task_stats": thong_ke_viec_ban,
            "dept_tasks": viec_cua_ban,
            "task_scope_mode": pham_vi_xem_viec,
            "dept_events": su_kien_cua_ban,
            "showcase_entries": ds_tiet_muc,
            "showcase_types": ShowcaseItemType.choices,
            "can_add_showcase": duoc_them_tiet_muc,
            "dept_courses": khoa_hoc_cua_ban,
            "dept_practices": buoi_tap_cua_ban,
            "dept_practices_count": so_buoi_tap_cua_ban,
            "dept_proposals": de_xuat_cua_ban,
            "dept_vault_docs": tai_lieu_kho_ban,
            "perms": {
                "can_manage_members": duoc_quan_ly_thanh_vien,
                "can_screen_apps": duoc_sang_loc_don,
                "can_verify_skills": duoc_xac_nhan_ky_nang,
                "can_appoint_deputy": duoc_bo_nhiem_pho,
                "can_delegate": duoc_uy_quyen,
                "can_assign_tasks": duoc_giao_viec,
                "can_manage_dept_events": duoc_quan_ly_su_kien_ban,
            },
        },
    )


@require_POST
@club_member_required
def department_verify_skill_view(request, slug: str, pk: int):
    """Người điều hành Ban xác nhận hoặc từ chối một kỹ năng mà thành viên tự khai."""
    ban = get_object_or_404(Department, slug=slug, is_active=True)
    us = get_object_or_404(UserSkill.objects.select_related("user", "skill"), pk=pk)
    da_duyet = request.POST.get("decision") != "reject"
    ghi_chu = request.POST.get("review_note", "")
    try:
        verify_user_skill(
            actor=request.user,
            user_skill=us,
            department=ban,
            approved=da_duyet,
            review_note=ghi_chu,
        )
        messages.success(
            request,
            f"Đã {'xác minh' if da_duyet else 'từ chối'} kỹ năng {us.skill.name} của {us.user.public_name}.",
        )
    except GovernanceError as exc:
        messages.error(request, str(exc))
    return redirect("organization:department_detail", slug=ban.slug)


@require_POST
@club_member_required
def department_screen_application_view(request, slug: str, pk: int):
    """Ban sơ duyệt đơn gia nhập trước khi chuyển lên Ban Chủ nhiệm."""
    ban = get_object_or_404(Department, slug=slug, is_active=True)
    don = get_object_or_404(
        MembershipApplication.objects.select_related("user", "primary_department"),
        pk=pk,
        primary_department=ban,
    )
    try:
        screen_membership_application(
            actor=request.user,
            application=don,
            note=request.POST.get("screening_note", "Đạt sơ duyệt chuyên môn Ban"),
        )
        messages.success(
            request,
            f"Đã sơ duyệt hồ sơ của {don.user.public_name} và chuyển lên Ban Chủ nhiệm.",
        )
    except GovernanceError as exc:
        messages.error(request, str(exc))
    return redirect("organization:department_detail", slug=ban.slug)


@require_POST
@club_member_required
def department_appoint_deputy_view(request, slug: str):
    """Bổ nhiệm Phó ban ngay tại trang của Ban."""
    ban = get_object_or_404(Department, slug=slug, is_active=True)
    doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("user_id"))
    can_tim = PositionCode.CORE_MEMBER if request.POST.get("position") == PositionCode.CORE_MEMBER else PositionCode.DEPUTY_HEAD
    chuc_vu = get_object_or_404(Position, code=can_tim)
    try:
        appoint_officer(
            actor=request.user,
            target_user=doi_tuong_nhan,
            position=chuc_vu,
            department=ban,
            term_label=request.POST.get("term_label", "2026-2027"),
            title_note=request.POST.get("title_note", ""),
        )
        messages.success(
            request, f"Đã bổ nhiệm {doi_tuong_nhan.public_name} làm {chuc_vu.name} {ban.name}."
        )
    except GovernanceError as exc:
        messages.error(request, str(exc))
    return redirect("organization:department_detail", slug=ban.slug)


@require_POST
@club_member_required
def department_grant_bundle_view(request, slug: str):
    """Giao một gói quyền cho người đang giữ chức vụ trong Ban; quyền gắn với chức vụ đó."""
    ban = get_object_or_404(Department, slug=slug, is_active=True)
    bo_nhiem = get_object_or_404(
        Appointment.objects.select_related("position", "department", "user"),
        pk=request.POST.get("appointment_id"),
        department=ban,
    )
    ma_goi_quyen = request.POST.get("bundle_code", "")
    ly_do = request.POST.get("reason", "Ủy quyền điều hành trong Ban")
    try:
        uy_quyen = grant_delegated_permissions(
            actor=request.user,
            bound_appointment=bo_nhiem,
            bundle_code=ma_goi_quyen,
            department=ban,
            reason=ly_do,
        )
        messages.success(
            request,
            f"Đã cấp '{uy_quyen.get_bundle_code_display()}' cho {bo_nhiem.user.public_name}.",
        )
    except GovernanceError as exc:
        messages.error(request, str(exc))
    return redirect("organization:department_detail", slug=ban.slug)


@club_member_required
def governance_center(request):
    """
    Trung tâm Quản trị Tổ chức & Phân quyền cấp CLB (`/workspace/quan-tri/`).
    Chỉ Chủ nhiệm và Phó chủ nhiệm có mảng phụ trách phù hợp mới truy cập được;
    mọi thao tác POST đều kiểm tra lại từng mã quyền nguyên tử ở Backend!
    """
    nguoi_thuc_hien = request.user
    boi_canh = PermissionEngine.summarize_actor_context(nguoi_thuc_hien)
    if not boi_canh["can_access_club_governance"]:
        raise PermissionDenied("Bạn không có quyền truy cập Trung tâm Quản trị cấp CLB.")

    if request.method == "POST":
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "approve_application":
                don = get_object_or_404(
                    MembershipApplication.objects.select_related(
                        "user", "primary_department", "secondary_department"
                    ),
                    pk=request.POST.get("application_id"),
                )
                ds_ban = [don.primary_department]
                if don.secondary_department and request.POST.get("include_secondary") == "1":
                    ds_ban.append(don.secondary_department)
                cm = approve_club_member(
                    actor=nguoi_thuc_hien,
                    target_user=don.user,
                    departments=ds_ban,
                    application=don,
                    note=request.POST.get("decision_note", "Chào mừng gia nhập KMG!"),
                )
                messages.success(
                    request,
                    f"Đã duyệt {don.user.public_name} vào CLB với mã {cm.member_code}!",
                )

            elif hanh_dong == "promote_guest_member":
                doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("user_id"))
                ds_ma_ban = request.POST.getlist("department_ids")
                if not ds_ma_ban and request.POST.get("department_id"):
                    ds_ma_ban = [request.POST.get("department_id")]
                cac_ban_duoc_chon = list(
                    Department.objects.filter(pk__in=ds_ma_ban, is_active=True)
                )
                cm = approve_club_member(
                    actor=nguoi_thuc_hien,
                    target_user=doi_tuong_nhan,
                    departments=cac_ban_duoc_chon,
                    note=request.POST.get(
                        "note", "Ban Chủ nhiệm nâng role từ Khách lên Thành viên & phân Ban"
                    ),
                )
                messages.success(
                    request,
                    f"Đã nâng tài khoản {doi_tuong_nhan.public_name} từ Khách lên Thành viên chính thức ({cm.member_code}) "
                    f"và phân vào {', '.join(d.name for d in cac_ban_duoc_chon)}!",
                )

            elif hanh_dong == "add_dept_member":
                doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("user_id"))
                ban = get_object_or_404(Department, pk=request.POST.get("department_id"))
                add_member_to_department(
                    actor=nguoi_thuc_hien,
                    target_user=doi_tuong_nhan,
                    department=ban,
                    note=request.POST.get("note", "Bổ sung sinh hoạt đa ban"),
                )
                messages.success(
                    request, f"Đã thêm {doi_tuong_nhan.public_name} vào {ban.name}."
                )

            elif hanh_dong == "transfer_dept":
                doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("user_id"))
                tu_ban = get_object_or_404(Department, pk=request.POST.get("from_department_id"))
                sang_ban = get_object_or_404(Department, pk=request.POST.get("to_department_id"))
                transfer_member_department(
                    actor=nguoi_thuc_hien,
                    target_user=doi_tuong_nhan,
                    from_department=tu_ban,
                    to_department=sang_ban,
                    note=request.POST.get("note", ""),
                )
                messages.success(
                    request,
                    f"Đã chuyển {doi_tuong_nhan.public_name} từ {tu_ban.name} sang {sang_ban.name}.",
                )

            elif hanh_dong == "appoint_officer":
                doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("user_id"))
                chuc_vu = get_object_or_404(Position, code=request.POST.get("position_code"))
                id_ban = request.POST.get("department_id")
                ban = Department.objects.filter(pk=id_ban).first() if id_ban else None
                appoint_officer(
                    actor=nguoi_thuc_hien,
                    target_user=doi_tuong_nhan,
                    position=chuc_vu,
                    department=ban,
                    title_note=request.POST.get("title_note", ""),
                    ends_at=_end_of_day(request.POST.get("ends_on", "")),
                )
                messages.success(
                    request, f"Đã bổ nhiệm {doi_tuong_nhan.public_name} giữ chức {chuc_vu.name}."
                )

            elif hanh_dong == "end_appointment":
                bo_nhiem = get_object_or_404(
                    Appointment.objects.select_related("user", "position", "department"),
                    pk=request.POST.get("appointment_id"),
                )
                end_appointment(
                    actor=nguoi_thuc_hien,
                    appointment=bo_nhiem,
                    reason=request.POST.get("reason", "Kết thúc nhiệm kỳ"),
                )
                messages.success(
                    request,
                    f"Đã kết thúc nhiệm kỳ {bo_nhiem.position.name} của {bo_nhiem.user.public_name} và thu hồi quyền tức thời.",
                )

            elif hanh_dong == "grant_portfolio":
                bo_nhiem = get_object_or_404(
                    Appointment.objects.select_related("user", "position", "department"),
                    pk=request.POST.get("appointment_id"),
                )
                uy_quyen = grant_delegated_permissions(
                    actor=nguoi_thuc_hien,
                    bound_appointment=bo_nhiem,
                    bundle_code=request.POST.get("bundle_code", ""),
                    department=bo_nhiem.department,
                    reason=request.POST.get("reason", "Phân công mảng phụ trách BCN"),
                )
                messages.success(
                    request,
                    f"Đã cấp '{uy_quyen.get_bundle_code_display()}' cho {bo_nhiem.user.public_name}.",
                )

            elif hanh_dong == "revoke_grant":
                uy_quyen = get_object_or_404(
                    PermissionGrant.objects.select_related(
                        "grantee", "bound_appointment__position", "department"
                    ),
                    pk=request.POST.get("grant_id"),
                )
                revoke_permission_grant(
                    actor=nguoi_thuc_hien,
                    grant=uy_quyen,
                    reason=request.POST.get("reason", "Thu hồi phân công"),
                )
                messages.success(
                    request,
                    f"Đã thu hồi '{uy_quyen.get_bundle_code_display()}' của {uy_quyen.grantee.public_name}.",
                )

            elif hanh_dong == "extend_appointment":
                bo_nhiem = get_object_or_404(Appointment, pk=request.POST.get("appointment_id"))
                bo_nhiem = extend_appointment(
                    nguoi_thuc_hien,
                    bo_nhiem,
                    _end_of_day(request.POST.get("ends_on", "")),
                    request.POST.get("reason", ""),
                )
                messages.success(
                    request,
                    f"Đã gia hạn nhiệm kỳ {bo_nhiem.position.name} của {bo_nhiem.user.public_name}.",
                )

            elif hanh_dong == "change_standing":
                doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("user_id"))
                kieu, ly_do = request.POST.get("kind", ""), request.POST.get("reason", "")
                if kieu in ("LEAVE", "DISCIPLINE"):
                    cm = suspend_club_member(nguoi_thuc_hien, doi_tuong_nhan, ly_do, on_leave=kieu == "LEAVE",
                                             suspended_until=_end_of_day(request.POST.get("until", "")))
                elif kieu in ("ALUMNI", "LEFT", "EXPELLED"):
                    cm = mark_member_left_club(nguoi_thuc_hien, doi_tuong_nhan, as_alumni=kieu == "ALUMNI", reason=ly_do,
                                               expelled=kieu == "EXPELLED")
                else:
                    raise GovernanceError("Hãy chọn quyết định.")
                messages.success(request, f"{doi_tuong_nhan.public_name}: {cm.state_label}.")

            elif hanh_dong == "restore_member":
                doi_tuong_nhan = get_object_or_404(User, pk=request.POST.get("user_id"))
                restore_club_member(
                    actor=nguoi_thuc_hien,
                    target_user=doi_tuong_nhan,
                    reason=request.POST.get("reason", "Khôi phục hoạt động"),
                )
                messages.success(
                    request, f"Đã khôi phục tư cách thành viên CLB cho {doi_tuong_nhan.public_name}."
                )

            elif hanh_dong == "broadcast_announcement":
                from operations.services import broadcast_announcement

                id_ban = (request.POST.get("department_id") or "").strip()
                ban = (
                    Department.objects.filter(pk=id_ban, is_active=True).first()
                    if id_ban.isdigit()
                    else None
                )
                thong_bao_chung = broadcast_announcement(
                    actor=nguoi_thuc_hien,
                    title=request.POST.get("title", ""),
                    content=request.POST.get("content", ""),
                    department=ban,
                    is_pinned=request.POST.get("is_pinned") == "1",
                    send_email=request.POST.get("send_email") == "1",
                )
                messages.success(
                    request,
                    f"Đã phát thông báo '{thong_bao_chung.title}' tới {thong_bao_chung.recipient_count} thành viên.",
                )

            return redirect("organization:governance_center")
        except (GovernanceError, PermissionDenied) as exc:
            messages.error(request, str(exc))

    ds_phong_ban = list(Department.objects.filter(is_active=True))
    ds_chuc_danh = [
        p for p in Position.objects.all()
        if p.code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER)
        or PermissionEngine.authorize(nguoi_thuc_hien, appointing_permission(p.code))
    ]
    chuc_vu_pho = [
        p
        for p in ds_chuc_danh
        if p.code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER)
    ]
    don_cho = list(
        MembershipApplication.objects.select_related(
            "user", "primary_department", "secondary_department", "screened_by"
        )
        .filter(status__in=[ApplicationStatus.SUBMITTED, ApplicationStatus.DEPT_SCREENED])
        .order_by("-status", "created_at")
    )
    nguoi_dung_khach = list(
        User.objects.filter(is_locked=False, is_superuser=False)
        .exclude(role="ADMIN")
        .exclude(
            club_membership__status__in=[
                ClubMembershipStatus.ACTIVE,
                ClubMembershipStatus.SUSPENDED,
            ]
        )
        .exclude(
            appointments__is_active=True,
            appointments__ended_at__isnull=True,
        )
        .distinct()
        .order_by("-created_at")[:100]
    )
    ds_thanh_vien_clb = list(
        ClubMembership.objects.select_related("user")
        .prefetch_related("user__department_memberships__department")
        .order_by("member_code")
    )
    bo_nhiem_hieu_luc = list(
        Appointment.objects.select_related("user", "position", "department")
        .filter(is_active=True, ended_at__isnull=True)
        .order_by("position__rank_order", "department__display_order")
    )
    for bo_nhiem in bo_nhiem_hieu_luc:
        cap_duoi = bo_nhiem.position.code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER)
        bo_nhiem.can_manage = PermissionEngine.authorize(
            nguoi_thuc_hien,
            "club.officer.appoint_deputy" if cap_duoi else appointing_permission(bo_nhiem.position.code),
            target_user=bo_nhiem.user,
        )
    bo_nhiem_truoc_day = list(
        Appointment.objects.select_related("user", "position", "department")
        .filter(Q(is_active=False) | Q(ended_at__isnull=False))
        .order_by("-ended_at")[:15]
    )
    uy_quyen_hieu_luc = list(
        PermissionGrant.objects.select_related(
            "grantee", "bound_appointment__position", "department", "granted_by"
        ).filter(is_active=True, revoked_at__isnull=True)
    )
    bo_nhiem_uy_quyen_duoc = [
        a
        for a in bo_nhiem_hieu_luc
        if a.position.code not in (PositionCode.CHAIRMAN, PositionCode.ADVISOR)
    ]
    lua_chon_goi_quyen = [
        (ma, GrantBundleCode(ma).label)
        for ma in (
            list(VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS)
            + list(DEPUTY_HEAD_BUNDLE_PERMISSIONS)
            + list(CLUB_DUTY_PERMISSIONS)
        )
        if ma not in RETIRED_BUNDLES
    ]
    ds_chinh_sach = list(PolicyVersion.objects.filter(is_current=True))

    from operations.models import (
        Appeal,
        AppealStatus,
        ClubAnnouncement,
        ClubEventApprovalStatus,
        ClubEventProfile,
        ClubTask,
        DisciplineCase,
        DisciplineStatus,
    )

    tom_tat_van_hanh = {
        "pending_events": ClubEventProfile.objects.filter(
            approval_status=ClubEventApprovalStatus.SUBMITTED
        ).count(),
        "flagged_cases": DisciplineCase.objects.filter(
            status__in=[DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW]
        ).count(),
        "open_appeals": Appeal.objects.filter(
            status__in=[AppealStatus.SUBMITTED, AppealStatus.UNDER_REVIEW]
        ).count(),
        "reassignment_tasks": ClubTask.objects.filter(reassignment_needed=True).count(),
    }
    thong_bao_gan_day = list(
        ClubAnnouncement.objects.select_related("department", "published_by")[:5]
    )
    duoc_dang_thong_bao_clb = PermissionEngine.authorize(nguoi_thuc_hien, "club.announcement.publish")
    ban_nhan_thong_bao = [
        d
        for d in ds_phong_ban
        if duoc_dang_thong_bao_clb
        or PermissionEngine.authorize(nguoi_thuc_hien, "dept.event.manage_internal", department=d)
    ]

    return render(
        request,
        "organization/governance_center.html",
        {
            "actor_ctx": boi_canh,
            "ops_summary": tom_tat_van_hanh,
            "recent_announcements": thong_bao_gan_day,
            "can_publish_club_announcement": duoc_dang_thong_bao_clb,
            "announce_depts": ban_nhan_thong_bao,
            "departments": ds_phong_ban,
            "positions": ds_chuc_danh,
            "deputy_positions": chuc_vu_pho,
            "pending_apps": don_cho,
            "guest_users": nguoi_dung_khach,
            "club_members": ds_thanh_vien_clb,
            "active_appointments": bo_nhiem_hieu_luc,
            "historical_appointments": bo_nhiem_truoc_day,
            "active_grants": uy_quyen_hieu_luc,
            "delegable_appointments": bo_nhiem_uy_quyen_duoc,
            "bundle_choices": lua_chon_goi_quyen,
            "default_term_end": default_term_end(),
            "policies": ds_chinh_sach,
            "can_appoint_head": PermissionEngine.authorize(nguoi_thuc_hien, "club.officer.appoint_head"),
            "can_appoint_deputy_club": PermissionEngine.authorize(nguoi_thuc_hien, "club.officer.appoint_deputy"),
            "can_approve_member": PermissionEngine.authorize(nguoi_thuc_hien, "club.member.approve"),
            "can_delegate_club": PermissionEngine.authorize(nguoi_thuc_hien, "club.permission.delegate"),
            "can_suspend_member": PermissionEngine.authorize(nguoi_thuc_hien, "club.member.suspend_temporary"),
            "can_end_membership": PermissionEngine.authorize(nguoi_thuc_hien, "club.member.expel_permanent"),
        },
    )


@club_member_required
def advisor_overview(request):
    """
    Cổng Giám sát Tổng quan Độc lập (Hard Read-Only — `INV-04`) dành cho Cố vấn & Ban Chủ nhiệm.
    Tuyệt đối không chứa bất kỳ form chỉnh sửa/phê duyệt nào.
    """
    PermissionEngine.require(request.user, "club.overview.supervise")

    ds_phong_ban = list(
        Department.objects.filter(is_active=True).annotate(
            active_members_count=Count(
                "memberships",
                filter=Q(memberships__status=DeptMembershipStatus.ACTIVE),
            )
        )
    )
    bo_nhiem_hieu_luc = list(
        Appointment.objects.select_related("user", "position", "department")
        .filter(is_active=True, ended_at__isnull=True)
        .order_by("position__rank_order", "department__display_order")
    )
    vong_doi_gan_day = list(
        MemberLifecycleEvent.objects.select_related("user", "department", "actor")[:25]
    )
    ds_chinh_sach = list(PolicyVersion.objects.filter(is_current=True))
    thong_ke = {
        "active_members": ClubMembership.objects.filter(
            status=ClubMembershipStatus.ACTIVE
        ).count(),
        "suspended_members": ClubMembership.objects.filter(
            status=ClubMembershipStatus.SUSPENDED
        ).count(),
        "verified_skills": UserSkill.objects.filter(verification_status="VERIFIED").count(),
    }

    # Phase 2 — KPI vận hành theo Ban & Nhật ký điều hành đã che PII (PA-07). Không có nút thao tác (INV-04).
    from accounts.models import AuditLog
    from operations.models import ClubTask, DisciplineCase, DisciplineStatus, TaskWorkflowStatus
    from operations.services import redact_pii_for_advisor

    da_chot = [
        TaskWorkflowStatus.APPROVED,
        TaskWorkflowStatus.REJECTED,
        TaskWorkflowStatus.CANCELLED,
    ]
    bay_gio = timezone.now()
    hau_can_cua_ban = []
    for d in ds_phong_ban:
        viec_cua_ban = ClubTask.objects.filter(department=d)
        hau_can_cua_ban.append(
            {
                "dept": d,
                "open": viec_cua_ban.exclude(workflow_status__in=da_chot).count(),
                "overdue": viec_cua_ban.exclude(workflow_status__in=da_chot)
                .filter(deadline__lt=bay_gio)
                .count(),
                "approved": viec_cua_ban.filter(workflow_status=TaskWorkflowStatus.APPROVED).count(),
            }
        )
    thong_ke["flagged_cases"] = DisciplineCase.objects.filter(
        status__in=[DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW]
    ).count()
    ds_nhat_ky = [
        {
            "created_at": nhat_ky.created_at,
            "actor": nhat_ky.user.public_name if nhat_ky.user_id else "Hệ thống",
            "action": nhat_ky.action,
            "target": redact_pii_for_advisor(nhat_ky.target),
            "note": redact_pii_for_advisor(nhat_ky.note),
        }
        for nhat_ky in AuditLog.objects.select_related("user")[:30]
    ]

    # Phase 3 — Giám sát chỉ đọc Đề xuất cấp CLB, Đào tạo & Kho Tài liệu Mật (`INV-04`)
    from programs.models import (
        ConfidentialDocument,
        DepartmentProposal,
        DocumentAccessAction,
        DocumentAccessLog,
        ProposalScope,
        ProposalStatus,
        TrainingCourse,
    )

    de_xuat_chuyen_cap = list(
        DepartmentProposal.objects.select_related("department", "proposer")
        .filter(
            Q(scope=ProposalScope.CLUB)
            | Q(is_escalated_to_bcn=True)
            | Q(status__in=[ProposalStatus.APPROVED, ProposalStatus.IN_PROGRESS, ProposalStatus.COMPLETED])
        )[:10]
    )
    thong_ke_cac_chuong_trinh = {
        "training_courses": TrainingCourse.objects.count(),
        "vault_docs": ConfidentialDocument.objects.filter(is_archived=False).count(),
        "security_alerts": DocumentAccessLog.objects.filter(
            action__in=[DocumentAccessAction.BREAK_GLASS, DocumentAccessAction.DENIED_ATTEMPT]
        ).count(),
    }

    # Phase 5 — Quỹ CLB tổng quan & Vinh danh (Hard Read-Only — INV-04)
    from evaluations.services import public_recognitions
    from finance.services import compute_club_fund_summary

    tom_tat_quy = compute_club_fund_summary()
    ghi_nhan_co_van = public_recognitions(limit=6)

    return render(
        request,
        "organization/advisor_overview.html",
        {
            "departments": ds_phong_ban,
            "active_appointments": bo_nhiem_hieu_luc,
            "recent_lifecycle": vong_doi_gan_day,
            "policies": ds_chinh_sach,
            "stats": thong_ke,
            "dept_ops": hau_can_cua_ban,
            "audit_entries": ds_nhat_ky,
            "escalated_proposals": de_xuat_chuyen_cap,
            "programs_stats": thong_ke_cac_chuong_trinh,
            "fund_summary": tom_tat_quy,
            "advisor_recognitions": ghi_nhan_co_van,
        },
    )


@club_member_required
def member_lifecycle_view(request, user_id: int):
    """
    Xem dòng thời gian Lịch sử Vòng đời Bất biến của một thành viên (Chỉ thị 3.2).
    Được phép: Chính chủ, Trưởng ban cùng Ban với thành viên đó, Phó CN, Chủ nhiệm, Cố vấn.
    """
    doi_tuong_nhan = get_object_or_404(User, pk=user_id)
    nguoi_thuc_hien = request.user

    duoc_phep = nguoi_thuc_hien.pk == doi_tuong_nhan.pk or PermissionEngine.authorize(
        nguoi_thuc_hien, "club.member.view_lifecycle"
    )
    if not duoc_phep:
        ma_ban_dich = PermissionEngine.get_active_department_ids(doi_tuong_nhan)
        for ban in Department.objects.filter(id__in=ma_ban_dich):
            if PermissionEngine.authorize(nguoi_thuc_hien, "dept.member.manage", department=ban):
                duoc_phep = True
                break
    if not duoc_phep:
        raise PermissionDenied("Bạn không có quyền xem sổ cái lịch sử của thành viên này.")

    ds_su_kien = list(
        doi_tuong_nhan.lifecycle_events.select_related("department", "actor").order_by(
            "-created_at", "-id"
        )
    )
    ds_bo_nhiem = list(
        doi_tuong_nhan.appointments.select_related("position", "department").order_by(
            "-started_at"
        )
    )
    return render(
        request,
        "organization/member_lifecycle.html",
        {
            "target": doi_tuong_nhan,
            "club_membership": doi_tuong_nhan.club_membership_record,
            "events": ds_su_kien,
            "appointments": ds_bo_nhiem,
        },
    )


@club_member_required
def transfer_requests(request):
    """Yêu cầu chuyển Ban đang chờ người này xử lý ở đúng bước của mình."""
    if request.method == "POST":
        muc = get_object_or_404(DepartmentTransferRequest, pk=request.POST.get("transfer_id"))
        try:
            muc = transfers.advance_transfer(
                request.user, muc, expected=request.POST.get("expected", ""),
                approve=request.POST.get("decision") == "approve", note=request.POST.get("note", ""))
            messages.success(request, f"{muc.member.public_name}: {muc.get_status_display()}.")
        except GovernanceError as exc:
            messages.error(request, str(exc))
        return redirect("organization:transfer_requests")
    phieu_cho_duyet = transfers.waiting_for(request.user)
    lich_su = []
    if PermissionEngine.authorize(request.user, transfers.APPROVE):
        lich_su = DepartmentTransferRequest.objects.exclude(status__in=transfers.OPEN).select_related(
            "member", "from_department", "to_department").order_by("-updated_at")[:10]
    return render(request, "organization/transfer_requests.html", {
        "items": [{"transfer": t, "handover": transfers.handover(t), "step": transfers.STEP_LABELS[t.status]}
                  for t in phieu_cho_duyet],
        "history": lich_su,
    })


@require_POST
@club_member_required
def transfer_request_create(request):
    phong_ban = get_object_or_404(Department, pk=request.POST.get("to_department"), is_active=True)
    try:
        transfers.request_transfer(request.user, phong_ban, reason=request.POST.get("reason", ""),
                                   keep_old=request.POST.get("keep_old") == "1")
        messages.success(request, "Đã gửi yêu cầu chuyển Ban. Bạn sẽ nhận thông báo ở từng bước.")
    except GovernanceError as exc:
        messages.error(request, str(exc))
    return redirect(reverse("organization:workspace_home") + "#chuyen-ban")


@require_POST
@club_member_required
def transfer_request_withdraw(request, pk: int):
    try:
        transfers.withdraw_transfer(request.user, get_object_or_404(
            DepartmentTransferRequest, pk=pk, member=request.user))
        messages.success(request, "Đã rút yêu cầu chuyển Ban.")
    except GovernanceError as exc:
        messages.error(request, str(exc))
    return redirect(reverse("organization:workspace_home") + "#chuyen-ban")
