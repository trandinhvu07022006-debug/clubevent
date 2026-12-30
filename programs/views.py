"""
Giao diện Web Phase 3 (`programs.views`):
- Kho Tài liệu Mật & Phân quyền ACL (`/workspace/tai-lieu/`, `/workspace/tai-lieu/<pk>/`, tải tệp bảo mật `SEC-01`).
- Trung tâm Đề xuất Hoạt động & Thẩm định 2 cấp (`/workspace/de-xuat/`, `/workspace/de-xuat/<pk>/`).
- Trung tâm Đào tạo Chuyên môn & Lịch tập Band (`/workspace/dao-tao/`).
- Bổ sung mục Chuyên môn / Showcase vào Cổng Ban (`/workspace/ban/<slug>/showcase/them/`).
"""
from __future__ import annotations

import os

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_POST

from accounts.models import User
from operations.models import ClubEventApprovalStatus, ClubEventProfile, ClubTask
from organization.models import (
    ClubMembershipStatus,
    Department,
    DeptMembershipStatus,
    Position,
    PositionCode,
    ScopeType,
    Skill,
    UserSkill,
)
from organization.permissions import PermissionEngine, club_member_required
from organization.services import GovernanceError

from .models import (
    AclPermissionLevel,
    AclSubjectType,
    ConfidentialDocument,
    DepartmentProposal,
    DocumentACLEntry,
    DocumentAccessAction,
    DocumentCategory,
    DocumentClassification,
    DocumentVersion,
    PracticeParticipant,
    PracticeResponseStatus,
    PracticeSession,
    ProposalReviewDecision,
    ProposalScope,
    ProposalStatus,
    ProposalType,
    ShowcaseItemType,
    TrainingCourse,
    TrainingEnrollment,
    TrainingEnrollmentStatus,
)
from .services import (
    _has_position_in_club,
    _is_pure_advisor,
    add_proposal_comment,
    break_glass_document_access,
    can_access_document,
    can_view_proposal,
    convert_proposal_to_course,
    convert_proposal_to_event,
    create_confidential_document,
    create_department_showcase_item,
    create_practice_session,
    create_proposal,
    create_training_course,
    enroll_in_training,
    filter_accessible_documents,
    grant_document_acl,
    record_document_access,
    review_proposal,
    revoke_document_acl,
    submit_proposal,
    update_practice_participant_status,
    update_training_enrollment_status,
    upload_document_version,
)


def _parse_dt_input(raw: str):
    if not raw:
        return None
    dt = parse_datetime(raw.strip())
    if dt is None:
        return None
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


# ---------------------------------------------------------------------------
# 1. KHO TÀI LIỆU MẬT & RESOURCE-LEVEL ACL (`/workspace/tai-lieu/`)
# ---------------------------------------------------------------------------
@club_member_required
def document_vault(request):
    """Trang kho tài liệu: lọc, xem danh sách được phép và tạo tài liệu mới."""
    nguoi_thuc_hien = request.user
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    tat_ca_ban = list(Department.objects.filter(is_active=True))
    ban_quan_ly_duoc = [
        d
        for d in tat_ca_ban
        if not la_co_van
        and (
            PermissionEngine.authorize(nguoi_thuc_hien, "dept.document.manage", department=d)
            or PermissionEngine.authorize(nguoi_thuc_hien, "club.document.manage_confidential")
        )
    ]
    duoc_quan_ly_tai_lieu_clb = not la_co_van and PermissionEngine.authorize(
        nguoi_thuc_hien, "club.document.manage_confidential"
    )

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem, không được tạo tài liệu.")
        hanh_dong = request.POST.get("action", "")
        if hanh_dong == "create_document":
            id_ban = (request.POST.get("department_id") or "").strip()
            ban = Department.objects.filter(pk=id_ban, is_active=True).first() if id_ban.isdigit() else None
            id_hang_muc = (request.POST.get("category_id") or "").strip()
            hang_muc = DocumentCategory.objects.filter(pk=id_hang_muc, is_active=True).first() if id_hang_muc.isdigit() else None
            ds_id_ky_nang = [sid for sid in request.POST.getlist("recommended_skill_ids") if sid.isdigit()]
            ds_ky_nang = list(Skill.objects.filter(pk__in=ds_id_ky_nang, is_active=True))
            try:
                tai_lieu, phien_ban = create_confidential_document(
                    actor=nguoi_thuc_hien,
                    title=request.POST.get("title", ""),
                    classification=request.POST.get("classification", DocumentClassification.DEPT_INTERNAL),
                    uploaded_file=request.FILES.get("file"),
                    department=ban,
                    category=hang_muc,
                    custom_category_label=request.POST.get("custom_category_label", ""),
                    description=request.POST.get("description", ""),
                    recommended_skills=ds_ky_nang,
                    change_note=request.POST.get("change_note", "Phiên bản đầu tiên"),
                    request=request,
                )
                messages.success(request, f"Đã lưu tài liệu '{tai_lieu.title}' ({tai_lieu.code} v{phien_ban.version_number}) vào Kho tài liệu.")
                return redirect("programs:document_detail", pk=tai_lieu.pk)
            except GovernanceError as exc:
                messages.error(request, str(exc))

    duong_dan_ban = (request.GET.get("dept") or "").strip()
    ban_duoc_chon = Department.objects.filter(slug=duong_dan_ban, is_active=True).first() if duong_dan_ban else None
    cls_filter = (request.GET.get("classification") or "").strip()
    so_ky_nang = (request.GET.get("skill") or "").strip()
    ky_nang_duoc_chon = Skill.objects.filter(pk=so_ky_nang, is_active=True).first() if so_ky_nang.isdigit() else None
    q = (request.GET.get("q") or "").strip()

    # Hai Pha (PA-01): Lọc quyền bảo mật trước -> Lọc gợi ý kỹ năng sau
    muc_tai_lieu = filter_accessible_documents(
        nguoi_thuc_hien,
        department=ban_duoc_chon,
        classification=cls_filter,
        skill=ky_nang_duoc_chon,
        query_text=q,
    )

    return render(
        request,
        "programs/document_vault.html",
        {
            "doc_items": muc_tai_lieu,
            "departments": tat_ca_ban,
            "manageable_depts": ban_quan_ly_duoc,
            "can_manage_club_docs": duoc_quan_ly_tai_lieu_clb,
            "categories": list(DocumentCategory.objects.filter(is_active=True)),
            "skills": list(Skill.objects.select_related("category").filter(is_active=True)),
            "classifications": DocumentClassification.choices,
            "selected_dept": ban_duoc_chon,
            "selected_classification": cls_filter,
            "selected_skill": ky_nang_duoc_chon,
            "q": q,
            "is_advisor": la_co_van,
        },
    )


@club_member_required
def document_detail(request, pk: int):
    """Trang chi tiết tài liệu: xem, tải phiên bản mới, cấp hoặc thu hồi quyền, mở khẩn cấp; đều ghi nhật ký."""
    nguoi_thuc_hien = request.user
    tai_lieu = get_object_or_404(
        ConfidentialDocument.objects.select_related("department", "category", "owner").prefetch_related(
            "recommended_skills"
        ),
        pk=pk,
    )
    duoc_xem = can_access_document(nguoi_thuc_hien, tai_lieu, required_level=AclPermissionLevel.VIEW)
    la_ung_vien_chu_nhiem = _has_position_in_club(nguoi_thuc_hien, PositionCode.CHAIRMAN) or getattr(
        nguoi_thuc_hien, "is_server_admin", False
    )

    if request.method == "POST":
        if _is_pure_advisor(nguoi_thuc_hien):
            raise PermissionDenied("Cố vấn chỉ có quyền xem, không được thao tác.")
        hanh_dong = request.POST.get("action", "")
        if hanh_dong == "break_glass":
            try:
                break_glass_document_access(
                    actor=nguoi_thuc_hien,
                    document=tai_lieu,
                    reason=request.POST.get("reason", ""),
                    duration_hours=int(request.POST.get("duration_hours") or 24),
                    request=request,
                )
                messages.success(request, "Đã mở quyền khẩn cấp có thời hạn. Việc này được ghi nhật ký và báo cho người giữ tài liệu.")
                return redirect("programs:document_detail", pk=tai_lieu.pk)
            except (GovernanceError, ValueError) as exc:
                messages.error(request, str(exc))
        elif hanh_dong == "upload_version":
            try:
                phien_ban = upload_document_version(
                    actor=nguoi_thuc_hien,
                    document=tai_lieu,
                    uploaded_file=request.FILES.get("file"),
                    change_note=request.POST.get("change_note", ""),
                    request=request,
                )
                messages.success(request, f"Đã cập nhật phiên bản mới v{phien_ban.version_number}.")
                return redirect("programs:document_detail", pk=tai_lieu.pk)
            except GovernanceError as exc:
                messages.error(request, str(exc))
        elif hanh_dong == "grant_acl":
            try:
                tieu_de_thu = request.POST.get("subject_type", "")
                cap_do = request.POST.get("permission_level", AclPermissionLevel.DOWNLOAD)
                so_nguoi_dung = request.POST.get("user_id") or ""
                ma_bai_dang = request.POST.get("position_id") or ""
                ma_viec_ngan = request.POST.get("task_id") or ""
                ma_ban = request.POST.get("acl_department_id") or ""
                nguoi_dich = User.objects.filter(pk=so_nguoi_dung).first() if so_nguoi_dung.isdigit() else None
                chuc_vu = Position.objects.filter(pk=ma_bai_dang).first() if ma_bai_dang.isdigit() else None
                viec = ClubTask.objects.filter(pk=ma_viec_ngan).first() if ma_viec_ngan.isdigit() else None
                ban_duoc_xem = Department.objects.filter(pk=ma_ban).first() if ma_ban.isdigit() else None
                het_han = _parse_dt_input(request.POST.get("expires_at", ""))
                grant_document_acl(
                    actor=nguoi_thuc_hien,
                    document=tai_lieu,
                    subject_type=tieu_de_thu,
                    permission_level=cap_do,
                    target_user=nguoi_dich,
                    position=chuc_vu,
                    position_department=tai_lieu.department,
                    task=viec,
                    department=ban_duoc_xem,
                    reason=request.POST.get("reason", ""),
                    expires_at=het_han,
                    request=request,
                )
                messages.success(request, "Đã cập nhật quyền truy cập tài liệu.")
                return redirect("programs:document_detail", pk=tai_lieu.pk)
            except GovernanceError as exc:
                messages.error(request, str(exc))
        elif hanh_dong == "revoke_acl":
            muc_ghi = get_object_or_404(DocumentACLEntry, pk=request.POST.get("entry_id"), document=tai_lieu)
            try:
                revoke_document_acl(
                    actor=nguoi_thuc_hien,
                    acl_entry=muc_ghi,
                    reason=request.POST.get("reason", "Thu hồi quyền từ trang chi tiết"),
                    request=request,
                )
                messages.success(request, "Đã thu hồi quyền truy cập tài liệu.")
                return redirect("programs:document_detail", pk=tai_lieu.pk)
            except GovernanceError as exc:
                messages.error(request, str(exc))

    if not duoc_xem:
        # Ghi nhận vết truy cập trái phép TRƯỚC khi trả 403 (ngoài atomic block)
        record_document_access(
            document=tai_lieu,
            version=tai_lieu.latest_version,
            actor=nguoi_thuc_hien,
            action=DocumentAccessAction.DENIED_ATTEMPT,
            request=request,
            reason="Từ chối xem chi tiết tài liệu mật",
        )
        if la_ung_vien_chu_nhiem:
            return render(
                request,
                "programs/document_detail.html",
                {
                    "doc": tai_lieu,
                    "access_denied_can_break_glass": True,
                    "can_download": False,
                    "can_manage": False,
                    "versions": [],
                    "acl_entries": [],
                    "access_logs": [],
                },
                status=403,
            )
        raise PermissionDenied("Bạn không có quyền xem tài liệu mật này. Kỹ năng phù hợp không tự cấp quyền truy cập.")

    record_document_access(
        document=tai_lieu,
        version=tai_lieu.latest_version,
        actor=nguoi_thuc_hien,
        action=DocumentAccessAction.VIEW,
        request=request,
    )

    duoc_tai = can_access_document(nguoi_thuc_hien, tai_lieu, required_level=AclPermissionLevel.DOWNLOAD)
    duoc_quan_ly = can_access_document(nguoi_thuc_hien, tai_lieu, required_level=AclPermissionLevel.MANAGE)
    ds_phien_ban = list(tai_lieu.versions.select_related("uploaded_by"))
    ds_quyen_xem = (
        list(
            tai_lieu.acl_entries.select_related("user", "position", "department", "task", "granted_by")
        )
        if duoc_quan_ly
        else []
    )
    nhat_ky_truy_cap = (
        list(tai_lieu.access_logs.select_related("actor", "version")[:30])
        if duoc_quan_ly
        else []
    )

    thanh_vien_dang_sinh_hoat = (
        list(
            User.objects.filter(
                is_locked=False,
                club_membership__status=ClubMembershipStatus.ACTIVE,
            ).order_by("full_name", "username")
        )
        if duoc_quan_ly
        else []
    )
    viec_cua_ban = (
        list(ClubTask.objects.filter(department=tai_lieu.department).order_by("-created_at")[:30])
        if (duoc_quan_ly and tai_lieu.department_id)
        else []
    )

    return render(
        request,
        "programs/document_detail.html",
        {
            "doc": tai_lieu,
            "access_denied_can_break_glass": False,
            "can_download": duoc_tai,
            "can_manage": duoc_quan_ly,
            "versions": ds_phien_ban,
            "acl_entries": ds_quyen_xem,
            "access_logs": nhat_ky_truy_cap,
            "subject_types": AclSubjectType.choices,
            "permission_levels": AclPermissionLevel.choices,
            "active_members": thanh_vien_dang_sinh_hoat,
            "positions": list(Position.objects.all()) if duoc_quan_ly else [],
            "departments": list(Department.objects.filter(is_active=True)) if duoc_quan_ly else [],
            "dept_tasks": viec_cua_ban,
        },
    )


@club_member_required
def document_download(request, pk: int):
    """Tải tệp từ `PrivateVaultStorage` có kiểm tra quyền & ghi sổ cái `DocumentAccessLog`."""
    nguoi_thuc_hien = request.user
    tai_lieu = get_object_or_404(ConfidentialDocument, pk=pk)
    ma_phien_ban = request.GET.get("version")
    if ma_phien_ban and ma_phien_ban.isdigit():
        phien_ban = get_object_or_404(DocumentVersion, pk=ma_phien_ban, document=tai_lieu)
    else:
        phien_ban = tai_lieu.latest_version

    if not can_access_document(nguoi_thuc_hien, tai_lieu, required_level=AclPermissionLevel.DOWNLOAD):
        record_document_access(
            document=tai_lieu,
            version=phien_ban,
            actor=nguoi_thuc_hien,
            action=DocumentAccessAction.DENIED_ATTEMPT,
            request=request,
            reason="Cố tình tải trực tiếp tài liệu mật khi không có ACL",
        )
        raise PermissionDenied("Bạn không có quyền tải tệp tài liệu mật này.")

    if phien_ban is None or not phien_ban.file:
        raise Http404("Tài liệu chưa có tệp đính kèm.")
    try:
        fh = phien_ban.file.open("rb")
    except FileNotFoundError as exc:
        raise Http404("Không tìm thấy tệp vật lý trong Kho Lưu trữ.") from exc

    record_document_access(
        document=tai_lieu,
        version=phien_ban,
        actor=nguoi_thuc_hien,
        action=DocumentAccessAction.DOWNLOAD,
        request=request,
        reason=f"Tải v{phien_ban.version_number}",
    )
    phan_hoi = FileResponse(
        fh,
        as_attachment=True,
        filename=os.path.basename(phien_ban.original_filename or f"{tai_lieu.code}.bin"),
        content_type=phien_ban.content_type or "application/octet-stream",
    )
    phan_hoi["X-Content-Type-Options"] = "nosniff"
    phan_hoi["Cache-Control"] = "private, no-store"
    return phan_hoi


# ---------------------------------------------------------------------------
# 2. QUY TRÌNH ĐỀ XUẤT HOẠT ĐỘNG (`/workspace/de-xuat/`)
# ---------------------------------------------------------------------------
@club_member_required
def proposal_hub(request):
    """Trang đề xuất: danh sách theo quyền xem và biểu mẫu tạo đề xuất."""
    nguoi_thuc_hien = request.user
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    tat_ca_ban = list(Department.objects.filter(is_active=True))
    ban_tao_duoc = [
        d
        for d in tat_ca_ban
        if not la_co_van
        and (
            PermissionEngine.authorize(nguoi_thuc_hien, "dept.proposal.create_member", department=d)
            or PermissionEngine.authorize(nguoi_thuc_hien, "dept.proposal.submit_to_bcn", department=d)
            or PermissionEngine.authorize(nguoi_thuc_hien, "club.dept.supervise_ops")
        )
    ]

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem, không được tạo đề xuất.")
        if request.POST.get("action") == "create_proposal":
            ban = get_object_or_404(Department, pk=request.POST.get("department_id"), is_active=True)
            try:
                de_xuat_moi = create_proposal(
                    actor=nguoi_thuc_hien,
                    department=ban,
                    title=request.POST.get("title", ""),
                    proposal_type=request.POST.get("proposal_type", ProposalType.EVENT),
                    scope=request.POST.get("scope", ProposalScope.DEPARTMENT),
                    summary=request.POST.get("summary", ""),
                    objectives=request.POST.get("objectives", ""),
                    estimated_budget=request.POST.get("estimated_budget") or 0,
                    proposed_start_at=_parse_dt_input(request.POST.get("proposed_start_at", "")),
                    proposed_location=request.POST.get("proposed_location", ""),
                    attachment=request.FILES.get("attachment"),
                    submit_immediately=request.POST.get("submit_immediately") == "1",
                )
                messages.success(request, f"Đã tạo đề xuất '{de_xuat_moi.title}' ({de_xuat_moi.code}).")
                return redirect("programs:proposal_detail", pk=de_xuat_moi.pk)
            except GovernanceError as exc:
                messages.error(request, str(exc))

    tat_ca_de_xuat = DepartmentProposal.objects.select_related(
        "department", "proposer", "approved_by", "linked_event", "linked_course"
    )
    duong_dan_ban = (request.GET.get("dept") or "").strip()
    if duong_dan_ban:
        tat_ca_de_xuat = tat_ca_de_xuat.filter(department__slug=duong_dan_ban)
    bo_loc_trang_thai = (request.GET.get("status") or "").strip()
    if bo_loc_trang_thai in ProposalStatus.values:
        tat_ca_de_xuat = tat_ca_de_xuat.filter(status=bo_loc_trang_thai)

    de_xuat_nhin_thay = [p for p in tat_ca_de_xuat if can_view_proposal(nguoi_thuc_hien, p)]

    return render(
        request,
        "programs/proposal_hub.html",
        {
            "proposals": de_xuat_nhin_thay,
            "departments": tat_ca_ban,
            "creatable_depts": ban_tao_duoc,
            "proposal_types": ProposalType.choices,
            "proposal_scopes": ProposalScope.choices,
            "proposal_statuses": ProposalStatus.choices,
            "is_advisor": la_co_van,
            "selected_dept_slug": duong_dan_ban,
            "selected_status": bo_loc_trang_thai,
        },
    )


@club_member_required
def proposal_detail(request, pk: int):
    """Trang một đề xuất: gửi duyệt, góp ý, quyết định và nhờ AI nhận xét (có giới hạn số lần)."""
    nguoi_thuc_hien = request.user
    de_xuat_moi = get_object_or_404(
        DepartmentProposal.objects.select_related(
            "department", "proposer", "approved_by", "linked_event__event", "linked_course"
        ),
        pk=pk,
    )
    if not can_view_proposal(nguoi_thuc_hien, de_xuat_moi):
        raise PermissionDenied("Bạn không có quyền xem đề xuất này.")

    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    la_nguoi_duyet_bcn = not la_co_van and (
        PermissionEngine.authorize(nguoi_thuc_hien, "club.event.approve")
        or PermissionEngine.authorize(nguoi_thuc_hien, "club.dept.supervise_ops")
        or getattr(nguoi_thuc_hien, "is_server_admin", False)
    )
    la_nguoi_xet_cua_ban = not la_co_van and PermissionEngine.authorize(
        nguoi_thuc_hien, "dept.proposal.submit_to_bcn", department=de_xuat_moi.department
    )
    duoc_xet = (la_nguoi_duyet_bcn or la_nguoi_xet_cua_ban) and de_xuat_moi.status in (
        ProposalStatus.SUBMITTED,
        ProposalStatus.UNDER_REVIEW,
        ProposalStatus.REJECTED,
    )
    duoc_nop = (
        not la_co_van
        and (de_xuat_moi.proposer_id == nguoi_thuc_hien.id or la_nguoi_xet_cua_ban)
        and de_xuat_moi.status in (ProposalStatus.DRAFT, ProposalStatus.REJECTED)
    )
    duoc_chuyen_su_kien = (
        not la_co_van
        and de_xuat_moi.status == ProposalStatus.APPROVED
        and not de_xuat_moi.linked_event_id
        and (
            la_nguoi_duyet_bcn
            or PermissionEngine.authorize(nguoi_thuc_hien, "dept.event.manage_internal", department=de_xuat_moi.department)
        )
    )
    duoc_chuyen_khoa_hoc = (
        not la_co_van
        and de_xuat_moi.status == ProposalStatus.APPROVED
        and not de_xuat_moi.linked_course_id
        and (
            la_nguoi_duyet_bcn
            or PermissionEngine.authorize(nguoi_thuc_hien, "dept.training.manage", department=de_xuat_moi.department)
        )
    )
    duoc_chuyen_doi = duoc_chuyen_su_kien or duoc_chuyen_khoa_hoc

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem, không được thao tác.")
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "submit":
                submit_proposal(actor=nguoi_thuc_hien, proposal=de_xuat_moi)
                messages.success(request, f"Đã gửi đề xuất {de_xuat_moi.code} lên cấp xem xét.")
            elif hanh_dong == "comment":
                add_proposal_comment(
                    actor=nguoi_thuc_hien, proposal=de_xuat_moi, body=request.POST.get("body", "")
                )
                messages.success(request, "Đã ghi nhận góp ý thảo luận.")
            elif hanh_dong == "review":
                luot_xet = review_proposal(
                    actor=nguoi_thuc_hien,
                    proposal=de_xuat_moi,
                    decision=request.POST.get("decision", ""),
                    feedback=request.POST.get("feedback", ""),
                )
                messages.success(request, f"Đã ghi nhận thẩm định: {luot_xet.get_decision_display()}.")
            elif hanh_dong == "convert_event":
                ce = convert_proposal_to_event(actor=nguoi_thuc_hien, proposal=de_xuat_moi)
                messages.success(
                    request,
                    f"Đã chuyển đề xuất thành Dự thảo Sự kiện '{ce.event.name}'.",
                )
                return redirect("operations:event_detail", pk=ce.pk)
            elif hanh_dong == "convert_course":
                khoa_hoc = convert_proposal_to_course(actor=nguoi_thuc_hien, proposal=de_xuat_moi)
                messages.success(
                    request,
                    f"Đã chuyển đề xuất thành Khóa đào tạo '{khoa_hoc.title}'.",
                )
                return redirect("programs:training_practice_hub")
            return redirect("programs:proposal_detail", pk=de_xuat_moi.pk)
        except GovernanceError as exc:
            messages.error(request, str(exc))

    ds_luot_xet = list(de_xuat_moi.reviews.select_related("reviewer"))
    ds_binh_luan = list(de_xuat_moi.comments.select_related("author"))

    nhan_xet_ai, co_dung_ai = None, False
    if request.GET.get("ai") == "1":
        from aiassist.services import review_proposal_with_ai
        from core.security import is_rate_limited
        if not is_rate_limited(request, scope="kmg_ai_assist", limit=20, window_seconds=300):
            nhan_xet_ai, co_dung_ai, _ = review_proposal_with_ai(de_xuat_moi)

    return render(
        request,
        "programs/proposal_detail.html",
        {
            "proposal": de_xuat_moi,
            "reviews": ds_luot_xet,
            "comments": ds_binh_luan,
            "ai_review": nhan_xet_ai,
            "ai_used": co_dung_ai,
            "is_advisor": la_co_van,
            "is_bcn_approver": la_nguoi_duyet_bcn,
            "is_dept_reviewer": la_nguoi_xet_cua_ban,
            "can_review": duoc_xet,
            "can_submit": duoc_nop,
            "can_convert": duoc_chuyen_doi,
            "can_convert_event": duoc_chuyen_su_kien,
            "can_convert_course": duoc_chuyen_khoa_hoc,
            "decisions": ProposalReviewDecision.choices,
        },
    )


# ---------------------------------------------------------------------------
# 3. ĐÀO TẠO CHUYÊN MÔN & LỊCH TẬP BAND (`/workspace/dao-tao/`)
# ---------------------------------------------------------------------------
@club_member_required
def training_practice_hub(request):
    """Trang đào tạo và lịch tập: mở khóa, ghi danh, đặt buổi tập, xác nhận tham gia và điểm danh."""
    nguoi_thuc_hien = request.user
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    tat_ca_ban = list(Department.objects.filter(is_active=True))
    ban_quan_ly_dao_tao = [
        d
        for d in tat_ca_ban
        if not la_co_van
        and (
            PermissionEngine.authorize(nguoi_thuc_hien, "dept.training.manage", department=d)
            or PermissionEngine.authorize(nguoi_thuc_hien, "club.dept.supervise_ops")
        )
    ]

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem, không được thao tác.")
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "create_course":
                ban = get_object_or_404(Department, pk=request.POST.get("department_id"), is_active=True)
                st = _parse_dt_input(request.POST.get("starts_at", ""))
                en = _parse_dt_input(request.POST.get("ends_at", ""))
                if not st or not en:
                    raise GovernanceError("Vui lòng nhập đầy đủ thời gian bắt đầu và kết thúc.")
                id_ky_nang = request.POST.get("target_skill_id") or ""
                ky_nang_dich = Skill.objects.filter(pk=id_ky_nang).first() if id_ky_nang.isdigit() else None
                ma_nguoi_day = request.POST.get("instructor_id") or ""
                nguoi_day = User.objects.filter(pk=ma_nguoi_day).first() if ma_nguoi_day.isdigit() else nguoi_thuc_hien
                c = create_training_course(
                    actor=nguoi_thuc_hien,
                    department=ban,
                    title=request.POST.get("title", ""),
                    description=request.POST.get("description", ""),
                    custom_category=request.POST.get("custom_category", ""),
                    target_skill=ky_nang_dich,
                    instructor=nguoi_day,
                    location=request.POST.get("location", ""),
                    starts_at=st,
                    ends_at=en,
                    capacity=int(request.POST.get("capacity") or 25),
                )
                messages.success(request, f"Đã mở khóa đào tạo '{c.title}'.")
            elif hanh_dong == "enroll_course":
                khoa_hoc = get_object_or_404(TrainingCourse, pk=request.POST.get("course_id"))
                ghi_danh = enroll_in_training(actor=nguoi_thuc_hien, course=khoa_hoc)
                messages.success(
                    request,
                    f"Đã đăng ký '{khoa_hoc.title}' ({ghi_danh.get_status_display()}).",
                )
            elif hanh_dong == "drop_course":
                ghi_danh = get_object_or_404(TrainingEnrollment, pk=request.POST.get("enrollment_id"))
                update_training_enrollment_status(
                    actor=nguoi_thuc_hien, enrollment=ghi_danh, new_status=TrainingEnrollmentStatus.DROPPED
                )
                messages.info(request, "Đã huỷ ghi danh khóa đào tạo.")
            elif hanh_dong == "complete_enrollment":
                ghi_danh = get_object_or_404(TrainingEnrollment, pk=request.POST.get("enrollment_id"))
                update_training_enrollment_status(
                    actor=nguoi_thuc_hien,
                    enrollment=ghi_danh,
                    new_status=TrainingEnrollmentStatus.COMPLETED,
                    attendance_count=ghi_danh.attendance_count + 1,
                    completion_note=request.POST.get("completion_note", "Hoàn thành đạt yêu cầu"),
                )
                messages.success(request, f"Đã xác nhận hoàn thành đào tạo cho {ghi_danh.user.public_name}.")
            elif hanh_dong == "create_practice":
                ban = get_object_or_404(Department, pk=request.POST.get("department_id"), is_active=True)
                st = _parse_dt_input(request.POST.get("starts_at", ""))
                en = _parse_dt_input(request.POST.get("ends_at", ""))
                if not st or not en:
                    raise GovernanceError("Vui lòng nhập đầy đủ thời gian buổi tập.")
                id_su_kien_clb = request.POST.get("club_event_id") or ""
                ce = ClubEventProfile.objects.filter(pk=id_su_kien_clb).first() if id_su_kien_clb.isdigit() else None
                ds_so_nguoi_dung = [id_nguoi_dung for id_nguoi_dung in request.POST.getlist("participant_ids") if id_nguoi_dung.isdigit()]
                vai_tro_mac_dinh = request.POST.get("default_role", "Thành viên tập luyện")
                ds_dac_ta = [(u, vai_tro_mac_dinh, None) for u in User.objects.filter(pk__in=ds_so_nguoi_dung)]
                ps = create_practice_session(
                    actor=nguoi_thuc_hien,
                    department=ban,
                    title=request.POST.get("title", ""),
                    repertoire_note=request.POST.get("repertoire_note", ""),
                    location=request.POST.get("location", ""),
                    starts_at=st,
                    ends_at=en,
                    club_event=ce,
                    participants_specs=ds_dac_ta,
                )
                messages.success(request, f"Đã lên lịch tập luyện '{ps.title}'.")
            elif hanh_dong == "practice_rsvp":
                phan = get_object_or_404(PracticeParticipant, pk=request.POST.get("participant_id"))
                update_practice_participant_status(
                    actor=nguoi_thuc_hien,
                    participant=phan,
                    new_status=request.POST.get("response_status", PracticeResponseStatus.CONFIRMED),
                    note=request.POST.get("note", ""),
                )
                messages.success(request, "Đã cập nhật trạng thái tham gia buổi tập.")
            return redirect("programs:training_practice_hub")
        except (GovernanceError, ValueError) as exc:
            messages.error(request, str(exc))

    truy_van_khoa_hoc = TrainingCourse.objects.select_related(
        "department", "instructor", "target_skill"
    ).prefetch_related("enrollments__user")
    truy_van_phien = PracticeSession.objects.select_related(
        "department", "club_event__event", "lead_coordinator"
    ).prefetch_related("participants__user", "participants__skill")

    duong_dan_ban = (request.GET.get("dept") or "").strip()
    if duong_dan_ban:
        truy_van_khoa_hoc = truy_van_khoa_hoc.filter(department__slug=duong_dan_ban)
        truy_van_phien = truy_van_phien.filter(department__slug=duong_dan_ban)

    ds_khoa_hoc = []
    for c in truy_van_khoa_hoc:
        ghi_danh_cua_toi = next((e for e in c.enrollments.all() if e.user_id == nguoi_thuc_hien.id), None)
        duoc_quan_ly = any(d.id == c.department_id for d in ban_quan_ly_dao_tao)
        ds_khoa_hoc.append(
            {
                "course": c,
                "my_enrollment": ghi_danh_cua_toi,
                "active_count": sum(
                    1
                    for e in c.enrollments.all()
                    if e.status in (TrainingEnrollmentStatus.ENROLLED, TrainingEnrollmentStatus.COMPLETED)
                ),
                "can_manage": duoc_quan_ly,
                "enrollments": list(c.enrollments.all()) if duoc_quan_ly else [],
            }
        )

    ds_phien = []
    for s in truy_van_phien:
        phan_cua_toi = next((p for p in s.participants.all() if p.user_id == nguoi_thuc_hien.id), None)
        duoc_quan_ly = any(d.id == s.department_id for d in ban_quan_ly_dao_tao)
        ds_phien.append(
            {
                "session": s,
                "my_participation": phan_cua_toi,
                "can_manage": duoc_quan_ly,
                "participants": list(s.participants.all()),
            }
        )

    return render(
        request,
        "programs/training_practice_hub.html",
        {
            "courses": ds_khoa_hoc,
            "sessions": ds_phien,
            "departments": tat_ca_ban,
            "manage_training_depts": ban_quan_ly_dao_tao,
            "skills": list(Skill.objects.filter(is_active=True)),
            "active_members": list(
                User.objects.filter(
                    is_locked=False, club_membership__status=ClubMembershipStatus.ACTIVE
                ).order_by("full_name", "username")
            )
            if ban_quan_ly_dao_tao
            else [],
            "club_events": list(
                ClubEventProfile.objects.select_related("event").exclude(
                    approval_status=ClubEventApprovalStatus.CANCELLED
                )
            )
            if ban_quan_ly_dao_tao
            else [],
            "is_advisor": la_co_van,
            "selected_dept_slug": duong_dan_ban,
        },
    )


# ---------------------------------------------------------------------------
# 4. THÊM MỤC CHUYÊN MÔN / SHOWCASE TRÊN CỔNG BAN
# ---------------------------------------------------------------------------
@require_POST
@club_member_required
def department_add_showcase(request, slug: str):
    """Thêm một mục vào phần giới thiệu chuyên môn của Ban."""
    ban = get_object_or_404(Department, slug=slug, is_active=True)
    ma_tai_lieu = (request.POST.get("linked_document_id") or "").strip()
    tai_lieu = (
        ConfidentialDocument.objects.filter(pk=ma_tai_lieu, department=ban).first()
        if ma_tai_lieu.isdigit()
        else None
    )
    try:
        create_department_showcase_item(
            actor=request.user,
            department=ban,
            category_label=request.POST.get("category_label", ""),
            item_type=request.POST.get("item_type", ShowcaseItemType.SOP_GUIDE),
            title=request.POST.get("title", ""),
            summary=request.POST.get("summary", ""),
            external_url=request.POST.get("external_url", ""),
            linked_document=tai_lieu,
            is_pinned=request.POST.get("is_pinned") == "1",
        )
        messages.success(request, f"Đã bổ sung mục chuyên môn mới cho {ban.name}.")
    except GovernanceError as exc:
        messages.error(request, str(exc))
    return redirect("organization:department_detail", slug=ban.slug)
