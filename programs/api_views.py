"""
REST API `/api/v1/` — Phase 3 Department Management:
- Kho Tài liệu Mật & ACL (`/api/v1/documents/`, `download`, `acl`, `break-glass`).
- Quy trình Đề xuất (`/api/v1/proposals/`, `review`, `convert`).
- Đào tạo & Lịch tập Band (`/api/v1/training-courses/`, `/api/v1/practice-sessions/`).
"""
from __future__ import annotations

from functools import wraps
import os

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import User
from operations.models import ClubTask
from organization.api_views import _parse_json_body, api_error, api_ok
from organization.models import Department, Position, Skill
from organization.permissions import PermissionEngine, api_club_access_required, api_login_before_csrf, api_login_required
from organization.services import GovernanceError

from .models import (
    AclPermissionLevel,
    ConfidentialDocument,
    DepartmentProposal,
    DocumentACLEntry,
    DocumentAccessAction,
    DocumentClassification,
    DocumentVersion,
    PracticeParticipant,
    PracticeSession,
    ProposalScope,
    ProposalType,
    TrainingCourse,
)
from .services import (
    break_glass_document_access,
    can_access_document,
    can_view_proposal,
    convert_proposal_to_course,
    convert_proposal_to_event,
    create_confidential_document,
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
)


def _api_guard(view_func):
    """Bọc API chương trình: đổi lỗi nghiệp vụ, thiếu quyền, không tìm thấy thành JSON có mã lỗi."""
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
            return api_error(exc.code, str(exc), status=400)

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


def _serialize_document(doc: ConfidentialDocument, viewer: User, matched_skills=None) -> dict:
    """Đổi tài liệu sang JSON, kèm việc người xem có được tải hoặc quản lý tài liệu này hay không."""
    moi_nhat = doc.latest_version
    return {
        "id": doc.id,
        "code": doc.code,
        "title": doc.title,
        "classification": doc.classification,
        "department": {"id": doc.department_id, "name": doc.department.name}
        if doc.department_id
        else None,
        "custom_category_label": doc.custom_category_label,
        "recommended_skills": [s.code for s in doc.recommended_skills.all()],
        "is_skill_recommended": bool(matched_skills),
        "can_download": can_access_document(viewer, doc, AclPermissionLevel.DOWNLOAD),
        "can_manage": can_access_document(viewer, doc, AclPermissionLevel.MANAGE),
        "latest_version": {
            "id": moi_nhat.id,
            "version_number": moi_nhat.version_number,
            "original_filename": moi_nhat.original_filename,
            "file_size": moi_nhat.file_size,
            "checksum_sha256": moi_nhat.checksum_sha256,
        }
        if moi_nhat
        else None,
    }


def _serialize_proposal(p: DepartmentProposal) -> dict:
    """Đổi đề xuất sang JSON."""
    return {
        "id": p.id,
        "code": p.code,
        "title": p.title,
        "proposal_type": p.proposal_type,
        "scope": p.scope,
        "status": p.status,
        "is_escalated_to_bcn": p.is_escalated_to_bcn,
        "department": {"id": p.department_id, "name": p.department.name},
        "proposer_id": p.proposer_id,
        "proposer_name": p.proposer.public_name,
        "estimated_budget": str(p.estimated_budget),
        "linked_event_id": p.linked_event_id,
        "linked_course_id": p.linked_course_id,
        "created_at": p.created_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# 1. API tài liệu và quyền xem
# ---------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_documents(request):
    """API kho tài liệu: GET liệt kê tài liệu được phép xem, POST tạo tài liệu mới."""
    if request.method == "GET":
        duong_dan_ban = (request.GET.get("dept") or "").strip()
        ban = Department.objects.filter(slug=duong_dan_ban, is_active=True).first() if duong_dan_ban else None
        cls = (request.GET.get("classification") or "").strip()
        id_ky_nang = (request.GET.get("skill_id") or "").strip()
        sk = Skill.objects.filter(pk=id_ky_nang).first() if id_ky_nang.isdigit() else None
        q = (request.GET.get("q") or "").strip()
        ds_muc = filter_accessible_documents(
            request.user,
            department=ban,
            classification=cls,
            skill=sk,
            query_text=q,
        )
        return api_ok(
            [
                _serialize_document(it["document"], request.user, it["matched_user_skills"])
                for it in ds_muc
            ]
        )

    id_ban = request.POST.get("department_id") or ""
    ban = Department.objects.filter(pk=id_ban, is_active=True).first() if id_ban.isdigit() else None
    ds_ma_ky_nang = [s for s in request.POST.getlist("recommended_skills") if s]
    ds_ky_nang = list(Skill.objects.filter(code__in=ds_ma_ky_nang)) if ds_ma_ky_nang else []
    tai_lieu, _ = create_confidential_document(
        actor=request.user,
        title=request.POST.get("title", ""),
        classification=request.POST.get("classification", DocumentClassification.DEPT_INTERNAL),
        uploaded_file=request.FILES.get("file"),
        department=ban,
        description=request.POST.get("description", ""),
        custom_category_label=request.POST.get("custom_category_label", ""),
        recommended_skills=ds_ky_nang,
        request=request,
    )
    return api_ok(_serialize_document(tai_lieu, request.user), status=201)


@require_GET
@api_login_required
@_api_guard
def api_document_detail(request, pk: int):
    """API chi tiết tài liệu; mọi lần xem hoặc bị từ chối đều được ghi nhật ký."""
    tai_lieu = get_object_or_404(ConfidentialDocument, pk=pk)
    if not can_access_document(request.user, tai_lieu, AclPermissionLevel.VIEW):
        record_document_access(
            document=tai_lieu,
            version=tai_lieu.latest_version,
            actor=request.user,
            action=DocumentAccessAction.DENIED_ATTEMPT,
            request=request,
            reason="API detail permission denied",
        )
        raise PermissionDenied("Bạn không có quyền xem tài liệu mật này.")
    record_document_access(
        document=tai_lieu,
        version=tai_lieu.latest_version,
        actor=request.user,
        action=DocumentAccessAction.VIEW,
        request=request,
    )
    return api_ok(_serialize_document(tai_lieu, request.user))


@require_GET
@api_login_required
@_api_guard
def api_document_download(request, pk: int):
    """API tải tệp tài liệu; kiểm tra quyền ngay lúc tải, ghi nhật ký và cấm trình duyệt lưu bản sao."""
    tai_lieu = get_object_or_404(ConfidentialDocument, pk=pk)
    phien_ban = tai_lieu.latest_version
    if not can_access_document(request.user, tai_lieu, AclPermissionLevel.DOWNLOAD):
        record_document_access(
            document=tai_lieu,
            version=phien_ban,
            actor=request.user,
            action=DocumentAccessAction.DENIED_ATTEMPT,
            request=request,
            reason="API download permission denied",
        )
        raise PermissionDenied("Bạn không có quyền tải tệp tài liệu mật này.")
    if phien_ban is None or not phien_ban.file:
        raise Http404("Tệp không tồn tại.")
    record_document_access(
        document=tai_lieu,
        version=phien_ban,
        actor=request.user,
        action=DocumentAccessAction.DOWNLOAD,
        request=request,
        reason="API download",
    )
    phan_hoi_ngan = FileResponse(
        phien_ban.file.open("rb"),
        as_attachment=True,
        filename=os.path.basename(phien_ban.original_filename or f"{tai_lieu.code}.bin"),
        content_type=phien_ban.content_type or "application/octet-stream",
    )
    phan_hoi_ngan["X-Content-Type-Options"] = "nosniff"
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan


@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_document_acl(request, pk: int):
    """API xem, cấp và thu hồi quyền truy cập của một tài liệu; cần quyền quản lý tài liệu đó."""
    tai_lieu = get_object_or_404(ConfidentialDocument, pk=pk)
    if not can_access_document(request.user, tai_lieu, AclPermissionLevel.MANAGE):
        raise PermissionDenied("Bạn không có quyền quản lý quyền truy cập tài liệu này.")

    if request.method == "GET":
        cac_muc_ghi = tai_lieu.acl_entries.select_related("user", "position", "department", "task")
        return api_ok(
            [
                {
                    "id": e.id,
                    "subject_type": e.subject_type,
                    "user_id": e.user_id,
                    "position_id": e.position_id,
                    "department_id": e.department_id,
                    "task_id": e.task_id,
                    "permission_level": e.permission_level,
                    "is_active": e.is_active,
                    "is_currently_effective": e.is_currently_effective,
                    "reason": e.reason,
                }
                for e in cac_muc_ghi
            ]
        )

    du_lieu_gui = _parse_json_body(request)
    if du_lieu_gui.get("action") == "revoke":
        muc_ghi = get_object_or_404(DocumentACLEntry, pk=du_lieu_gui.get("entry_id"), document=tai_lieu)
        da_thu_hoi = revoke_document_acl(
            actor=request.user,
            acl_entry=muc_ghi,
            reason=du_lieu_gui.get("reason", "Thu hồi qua API"),
            request=request,
        )
        return api_ok({"id": da_thu_hoi.id, "is_active": da_thu_hoi.is_active})

    muc_ghi = grant_document_acl(
        actor=request.user,
        document=tai_lieu,
        subject_type=du_lieu_gui.get("subject_type", ""),
        permission_level=du_lieu_gui.get("permission_level", AclPermissionLevel.DOWNLOAD),
        target_user=User.objects.filter(pk=du_lieu_gui.get("user_id")).first()
        if du_lieu_gui.get("user_id")
        else None,
        position=Position.objects.filter(code=du_lieu_gui.get("position_code")).first()
        if du_lieu_gui.get("position_code")
        else None,
        position_department=tai_lieu.department,
        task=ClubTask.objects.filter(pk=du_lieu_gui.get("task_id")).first()
        if du_lieu_gui.get("task_id")
        else None,
        department=Department.objects.filter(pk=du_lieu_gui.get("department_id")).first()
        if du_lieu_gui.get("department_id")
        else None,
        reason=du_lieu_gui.get("reason", ""),
        expires_at=_parse_dt(du_lieu_gui.get("expires_at")),
        request=request,
    )
    return api_ok({"id": muc_ghi.id, "subject_type": muc_ghi.subject_type, "is_active": muc_ghi.is_active}, status=201)


@require_POST
@api_login_required
@_api_guard
def api_document_break_glass(request, pk: int):
    """API mở khẩn cấp một tài liệu mật: phải nêu lý do, có thời hạn và để lại nhật ký."""
    tai_lieu = get_object_or_404(ConfidentialDocument, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    muc_ghi = break_glass_document_access(
        actor=request.user,
        document=tai_lieu,
        reason=du_lieu_gui.get("reason", ""),
        duration_hours=int(du_lieu_gui.get("duration_hours", 24)),
        request=request,
    )
    return api_ok(
        {
            "acl_entry_id": muc_ghi.id,
            "expires_at": muc_ghi.expires_at.isoformat() if muc_ghi.expires_at else None,
            "is_break_glass": True,
        },
        status=201,
    )


# ---------------------------------------------------------------------------
# 2. API đề xuất
# ---------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_proposals(request):
    """API đề xuất: GET chỉ trả về đề xuất người dùng được xem, POST tạo đề xuất mới."""
    if request.method == "GET":
        cac_de_xuat = [
            _serialize_proposal(p)
            for p in DepartmentProposal.objects.select_related("department", "proposer")
            if can_view_proposal(request.user, p)
        ]
        return api_ok(cac_de_xuat)

    du_lieu_gui = _parse_json_body(request)
    ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"), is_active=True)
    de_xuat_moi = create_proposal(
        actor=request.user,
        department=ban,
        title=du_lieu_gui.get("title", ""),
        proposal_type=du_lieu_gui.get("proposal_type", ProposalType.EVENT),
        scope=du_lieu_gui.get("scope", ProposalScope.DEPARTMENT),
        summary=du_lieu_gui.get("summary", ""),
        objectives=du_lieu_gui.get("objectives", ""),
        estimated_budget=du_lieu_gui.get("estimated_budget", 0),
        proposed_start_at=_parse_dt(du_lieu_gui.get("proposed_start_at")),
        proposed_location=du_lieu_gui.get("proposed_location", ""),
        submit_immediately=bool(du_lieu_gui.get("submit_immediately", False)),
    )
    return api_ok(_serialize_proposal(de_xuat_moi), status=201)


@require_GET
@api_login_required
@_api_guard
def api_proposal_detail(request, pk: int):
    de_xuat_moi = get_object_or_404(DepartmentProposal.objects.select_related("department", "proposer"), pk=pk)
    if not can_view_proposal(request.user, de_xuat_moi):
        raise PermissionDenied("Bạn không có quyền xem đề xuất này.")
    return api_ok(_serialize_proposal(de_xuat_moi))


@require_POST
@api_login_required
@_api_guard
def api_proposal_review(request, pk: int):
    """API gửi duyệt hoặc quyết định một đề xuất."""
    de_xuat_moi = get_object_or_404(DepartmentProposal, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    if du_lieu_gui.get("action") == "submit":
        submit_proposal(actor=request.user, proposal=de_xuat_moi)
        return api_ok(_serialize_proposal(de_xuat_moi))
    luot_xet = review_proposal(
        actor=request.user,
        proposal=de_xuat_moi,
        decision=du_lieu_gui.get("decision", ""),
        feedback=du_lieu_gui.get("feedback", ""),
    )
    return api_ok(
        {
            "review_id": luot_xet.id,
            "decision": luot_xet.decision,
            "proposal_status": de_xuat_moi.status,
            "is_escalated_to_bcn": de_xuat_moi.is_escalated_to_bcn,
        }
    )


@require_POST
@api_login_required
@_api_guard
def api_proposal_convert(request, pk: int):
    de_xuat_moi = get_object_or_404(DepartmentProposal, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    loai_dich = du_lieu_gui.get("target", "event")
    if loai_dich == "course":
        khoa_hoc = convert_proposal_to_course(actor=request.user, proposal=de_xuat_moi)
        return api_ok({"course_id": khoa_hoc.id, "proposal_status": de_xuat_moi.status}, status=201)
    ce = convert_proposal_to_event(actor=request.user, proposal=de_xuat_moi)
    return api_ok({"club_event_id": ce.id, "proposal_status": de_xuat_moi.status}, status=201)


# ---------------------------------------------------------------------------
# 3. API đào tạo và buổi tập
# ---------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
@api_login_before_csrf
@_api_guard
@api_club_access_required
def api_training_courses(request):
    """API khóa đào tạo: liệt kê và mở khóa mới."""
    if request.method == "GET":
        ds_khoa_hoc = TrainingCourse.objects.select_related("department", "instructor")
        return api_ok(
            [
                {
                    "id": c.id,
                    "title": c.title,
                    "department": {"id": c.department_id, "name": c.department.name},
                    "location": c.location,
                    "starts_at": c.starts_at.isoformat(),
                    "capacity": c.capacity,
                    "active_enrollments": c.active_enrollments_count,
                    "status": c.status,
                }
                for c in ds_khoa_hoc
            ]
        )

    du_lieu_gui = _parse_json_body(request)
    ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"), is_active=True)
    khoa_hoc = create_training_course(
        actor=request.user,
        department=ban,
        title=du_lieu_gui.get("title", ""),
        description=du_lieu_gui.get("description", ""),
        location=du_lieu_gui.get("location", "Phòng Tập KMG"),
        starts_at=_parse_dt(du_lieu_gui.get("starts_at")),
        ends_at=_parse_dt(du_lieu_gui.get("ends_at")),
        capacity=int(du_lieu_gui.get("capacity", 25)),
    )
    return api_ok({"id": khoa_hoc.id, "title": khoa_hoc.title, "status": khoa_hoc.status}, status=201)


@require_POST
@api_login_before_csrf
@_api_guard
@api_club_access_required
def api_training_enroll(request, pk: int):
    khoa_hoc = get_object_or_404(TrainingCourse, pk=pk)
    ghi_danh = enroll_in_training(actor=request.user, course=khoa_hoc)
    return api_ok({"enrollment_id": ghi_danh.id, "status": ghi_danh.status}, status=201)


@require_http_methods(["GET", "POST"])
@api_login_before_csrf
@_api_guard
@api_club_access_required
def api_practice_sessions(request):
    """API lịch tập: liệt kê và đặt buổi tập mới."""
    if request.method == "GET":
        qs = PracticeSession.objects.select_related("department")
        return api_ok(
            [
                {
                    "id": s.id,
                    "title": s.title,
                    "department": {"id": s.department_id, "name": s.department.name},
                    "location": s.location,
                    "starts_at": s.starts_at.isoformat(),
                    "status": s.status,
                }
                for s in qs
            ]
        )

    du_lieu_gui = _parse_json_body(request)
    ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"), is_active=True)
    ds_dac_ta = []
    for muc in du_lieu_gui.get("participants") or []:
        u = User.objects.filter(pk=muc.get("user_id")).first()
        if u:
            ds_dac_ta.append((u, muc.get("assigned_role", "Thành viên tập luyện"), None))
    ps = create_practice_session(
        actor=request.user,
        department=ban,
        title=du_lieu_gui.get("title", ""),
        location=du_lieu_gui.get("location", "Phòng Studio B204"),
        starts_at=_parse_dt(du_lieu_gui.get("starts_at")),
        ends_at=_parse_dt(du_lieu_gui.get("ends_at")),
        repertoire_note=du_lieu_gui.get("repertoire_note", ""),
        participants_specs=ds_dac_ta,
    )
    return api_ok({"id": ps.id, "title": ps.title, "status": ps.status}, status=201)


@require_POST
@api_login_before_csrf
@_api_guard
@api_club_access_required
def api_practice_attendance(request, pk: int):
    ps = get_object_or_404(PracticeSession, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    id_nguoi_dung = du_lieu_gui.get("user_id") or request.user.id
    phan = get_object_or_404(PracticeParticipant, session=ps, user_id=id_nguoi_dung)
    da_cap_nhat = update_practice_participant_status(
        actor=request.user,
        participant=phan,
        new_status=du_lieu_gui.get("response_status", ""),
        note=du_lieu_gui.get("note", ""),
    )
    return api_ok({"participant_id": da_cap_nhat.id, "response_status": da_cap_nhat.response_status})
