"""
REST API `/api/v1/` — Chuẩn JSON Envelope thống nhất cho KMG Club Management Platform.

Mọi endpoint đều kiểm tra xác thực và phân quyền đa chiều qua `PermissionEngine` tại Backend.
"""
from __future__ import annotations

import json

from django.contrib.auth import login
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.forms import RegisterForm
from accounts.models import User, UserSession
from accounts.services import (
    OtpVerificationError,
    ensure_user_profile,
    issue_otp_challenge,
    mask_destination,
    record_login_session,
    resolve_post_login_url,
    revoke_user_session,
    verify_otp_challenge,
)
from core.security import is_rate_limited

from .models import (
    Appointment,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    LifecycleEventType,
    PermissionGrant,
    Position,
    ResourceAccessRule,
    Skill,
    SkillProficiency,
    UserSkill,
    serialize_member_contact_for_viewer,
)
from .permissions import PermissionEngine, api_login_required
from .services import (
    GovernanceError,
    appoint_officer,
    approve_club_member,
    declare_user_skill,
    end_appointment,
    grant_delegated_permissions,
    record_lifecycle_event,
    revoke_permission_grant,
    server_admin_assign_leadership,
    verify_user_skill,
)


def api_ok(data, status: int = 200) -> JsonResponse:
    return JsonResponse(
        {
            "ok": True,
            "data": data,
            "meta": {"timestamp": timezone.localtime().isoformat()},
        },
        status=status,
    )


def api_error(
    code: str,
    message: str,
    status: int = 400,
    details: dict | None = None,
) -> JsonResponse:
    """Dạng lỗi chung của mọi API tổ chức: ok=false, mã lỗi, lời giải thích và chi tiết."""
    return JsonResponse(
        {
            "ok": False,
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
            },
        },
        status=status,
    )


def _parse_json_body(request) -> dict:
    if not request.body:
        return {}
    try:
        du_lieu_gui = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise GovernanceError("Dữ liệu JSON gửi lên không hợp lệ.") from exc
    if not isinstance(du_lieu_gui, dict):
        raise GovernanceError("Body JSON phải là một object.")
    return du_lieu_gui


@require_GET
@api_login_required
def api_auth_me(request):
    """`GET /api/v1/auth/me/` — Hồ sơ, trạng thái kép, OTP, danh sách Ban, chức vụ và route điều hướng."""
    nguoi_dung = request.user
    boi_canh = PermissionEngine.summarize_actor_context(nguoi_dung)
    return api_ok(
        {
            "id": nguoi_dung.id,
            "username": nguoi_dung.username,
            "display_name": nguoi_dung.public_name,
            "full_name": nguoi_dung.full_name,
            "mssv": nguoi_dung.mssv,
            "email": nguoi_dung.email,
            "phone": nguoi_dung.phone,
            "email_verified": nguoi_dung.is_email_verified,
            "phone_verified": nguoi_dung.is_phone_verified,
            "otp_verified": nguoi_dung.is_otp_verified,
            "account_status": nguoi_dung.account_status,
            "has_active_club_access": nguoi_dung.has_active_club_access,
            "authz_version": nguoi_dung.authz_version,
            "post_login_url": resolve_post_login_url(nguoi_dung),
            **boi_canh,
        }
    )


@require_POST
def api_auth_register(request):
    """
    `POST /api/v1/auth/register/` — Đăng ký tài khoản qua Email hoặc SĐT:
    - Mặc định tài khoản ở chế độ Khách (`club_status == 'GUEST'`, `has_active_club_access == False`).
    - Tự động phát hành mã OTP 6 chữ số qua Email hoặc SMS.
    """
    if is_rate_limited(request, scope="api_auth_register", limit=10, window_seconds=600):
        return api_error(
            "RATE_LIMITED",
            "Bạn gửi yêu cầu đăng ký quá nhanh. Vui lòng thử lại sau.",
            status=429,
        )
    try:
        du_lieu_gui = _parse_json_body(request)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)

    pw = str(du_lieu_gui.get("password") or du_lieu_gui.get("password1") or "")
    pw2 = str(du_lieu_gui.get("password2") or pw)
    du_lieu_form = {
        "full_name": str(du_lieu_gui.get("full_name") or ""),
        "affiliation": str(du_lieu_gui.get("affiliation") or "KMA"),
        "school": str(du_lieu_gui.get("school") or ""),
        "email": str(du_lieu_gui.get("email") or ""),
        "phone": str(du_lieu_gui.get("phone") or ""),
        "otp_channel": str(du_lieu_gui.get("otp_channel") or "AUTO"),
        "username": str(du_lieu_gui.get("username") or ""),
        "mssv": str(du_lieu_gui.get("mssv") or ""),
        "password1": pw,
        "password2": pw2,
    }
    form = RegisterForm(data=du_lieu_form)
    if not form.is_valid():
        loi_gop = {k: [str(tin) for tin in v] for k, v in form.errors.items()}
        tin_dau_tien = next(iter(loi_gop.values()))[0] if loi_gop else "Dữ liệu không hợp lệ."
        return api_error("VALIDATION_ERROR", tin_dau_tien, status=400, details=loi_gop)

    from django.db import IntegrityError, transaction
    try:
        with transaction.atomic():
            nguoi_dung = form.save()
            ensure_user_profile(nguoi_dung)
    except IntegrityError:
        return api_error("VALIDATION_ERROR", "Không thể hoàn tất đăng ký với thông tin này.", status=400)
    record_lifecycle_event(
        user=nguoi_dung,
        event_type=LifecycleEventType.REGISTERED,
        actor=nguoi_dung,
        title="Đăng ký tài khoản qua API (Mặc định: Khách)",
        note=f"Username: {nguoi_dung.username}",
    )
    login(request, nguoi_dung)
    record_login_session(request, nguoi_dung)
    try:
        thu_thach, _ = issue_otp_challenge(
            user=nguoi_dung,
            channel=form.cleaned_data.get("resolved_otp_channel"),
            request=request,
        )
    except OtpVerificationError as exc:
        # Tài khoản đã được tạo. HTTP 5xx sẽ ngăn SessionMiddleware lưu phiên
        # đăng nhập mới, khiến người dùng không gọi được endpoint gửi lại OTP.
        return api_ok(
            {
                "user_id": nguoi_dung.id,
                "username": nguoi_dung.username,
                "account_status": nguoi_dung.account_status,
                "club_status": nguoi_dung.club_status,
                "has_active_club_access": nguoi_dung.has_active_club_access,
                "otp_sent": False,
                "delivery_error": {"code": exc.code, "message": str(exc)},
                "retry_url": "/api/v1/auth/otp/send/",
            },
            status=201,
        )
    return api_ok(
        {
            "user_id": nguoi_dung.id,
            "username": nguoi_dung.username,
            "account_status": nguoi_dung.account_status,
            "club_status": nguoi_dung.club_status,
            "has_active_club_access": nguoi_dung.has_active_club_access,
            "otp_sent": True,
            "otp_channel": thu_thach.channel,
            "masked_destination": mask_destination(thu_thach.channel, thu_thach.destination),
            "expires_at": thu_thach.expires_at.isoformat(),
        },
        status=201,
    )


@require_POST
@api_login_required
def api_auth_otp_send(request):
    """`POST /api/v1/auth/otp/send/` — Yêu cầu phát hành / gửi lại mã OTP 6 chữ số qua Email hoặc SMS."""
    if is_rate_limited(
        request,
        scope="api_auth_otp_send",
        limit=5,
        window_seconds=600,
        identifier=str(request.user.pk),
    ):
        return api_error(
            "RATE_LIMITED",
            "Bạn đã yêu cầu gửi mã OTP quá nhiều lần liên tiếp. Vui lòng thử lại sau ít phút.",
            status=429,
        )
    try:
        du_lieu_gui = _parse_json_body(request)
        kenh = str(du_lieu_gui.get("channel") or "").strip().upper() or None
        thu_thach, _ = issue_otp_challenge(
            user=request.user,
            channel=kenh,
            request=request,
        )
        return api_ok(
            {
                "otp_channel": thu_thach.channel,
                "masked_destination": mask_destination(
                    thu_thach.channel, thu_thach.destination
                ),
                "expires_at": thu_thach.expires_at.isoformat(),
            }
        )
    except OtpVerificationError as exc:
        return api_error(exc.code, str(exc), status=exc.status_code)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_POST
@api_login_required
def api_auth_otp_verify(request):
    """
    `POST /api/v1/auth/otp/verify/` — Xác minh mã OTP 6 chữ số qua SMS hoặc Email.
    Lưu ý: Sau khi xác minh OTP thành công, tài khoản kỹ thuật lên `ACTIVE`,
    nhưng tư cách CLB vẫn giữ mặc định là Khách (`club_status == 'GUEST'`) cho tới khi
    được Chủ nhiệm / Phó chủ nhiệm nâng role & phân Ban!
    """
    try:
        du_lieu_gui = _parse_json_body(request)
        ma_tho = str(du_lieu_gui.get("code") or "")
        kenh = str(du_lieu_gui.get("channel") or "").strip().upper() or None
        da_xac_minh = verify_otp_challenge(
            user=request.user,
            raw_code=ma_tho,
            channel=kenh,
        )
        request.user.refresh_from_db()
        return api_ok(
            {
                "verified_channel": da_xac_minh.channel,
                "account_status": request.user.account_status,
                "email_verified": request.user.is_email_verified,
                "phone_verified": request.user.is_phone_verified,
                "club_status": request.user.club_status,
                "has_active_club_access": request.user.has_active_club_access,
                "post_login_url": resolve_post_login_url(request.user),
            }
        )
    except OtpVerificationError as exc:
        ma_trang_thai = 429 if exc.code == "OTP_LOCKED" else 400
        return api_error(exc.code, str(exc), status=ma_trang_thai)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_GET
@api_login_required
def api_auth_sessions(request):
    """`GET /api/v1/auth/sessions/` — Danh sách phiên thiết bị của chính người dùng."""
    khoa_hien_tai = request.session.session_key
    ds_phien = [
        {
            "id": s.id,
            "device_label": s.device_label,
            "ip_address": s.ip_address,
            "last_seen_at": s.last_seen_at.isoformat(),
            "is_current": s.session_key == khoa_hien_tai,
            "is_active": s.is_active_session,
            "revoked_at": s.revoked_at.isoformat() if s.revoked_at else None,
        }
        for s in request.user.device_sessions.all()[:20]
    ]
    return api_ok({"sessions": ds_phien})


@require_POST
@api_login_required
def api_auth_session_revoke(request, pk: int):
    """`POST /api/v1/auth/sessions/<pk>/revoke/` — Thu hồi từ xa 1 thiết bị của chính mình."""
    doi_tuong_phien = UserSession.objects.filter(pk=pk, user=request.user).first()
    if doi_tuong_phien is None:
        return api_error("NOT_FOUND", "Không tìm thấy phiên thiết bị.", status=404)
    if doi_tuong_phien.session_key == request.session.session_key:
        return api_error(
            "VALIDATION_ERROR",
            "Không thể thu hồi phiên hiện tại qua API này; hãy gọi đăng xuất.",
            status=400,
        )
    revoke_user_session(request.user, doi_tuong_phien)
    return api_ok({"revoked_session_id": doi_tuong_phien.id})


@require_GET
@api_login_required
def api_departments_list(request):
    """`GET /api/v1/departments/` — Danh sách các Ban KMG kèm `access_mode` theo người gọi."""
    if not request.user.has_active_club_access:
        return api_error(
            "PERMISSION_DENIED",
            "Chỉ thành viên chính thức, cán bộ hoặc cố vấn CLB mới truy cập được danh sách nội bộ.",
            status=403,
        )
    ds_muc = []
    for d in Department.objects.filter(is_active=True):
        ds_muc.append(
            {
                "id": d.id,
                "code": d.code,
                "name": d.name,
                "slug": d.slug,
                "short_description": d.short_description,
                "is_demo": d.is_demo,
                "custom_categories": d.custom_categories,
                "access_mode": PermissionEngine.get_department_access_mode(
                    request.user, d
                ),
                "active_member_count": d.memberships.filter(
                    status=DeptMembershipStatus.ACTIVE
                ).count(),
            }
        )
    return api_ok({"departments": ds_muc})


@require_GET
@api_login_required
def api_department_detail(request, slug: str):
    """`GET /api/v1/departments/<slug>/` — Thông tin chi tiết Ban & quyền hạn trong ngữ cảnh Ban."""
    ban = Department.objects.filter(slug=slug, is_active=True).first()
    if ban is None:
        return api_error("NOT_FOUND", "Không tìm thấy Ban.", status=404)
    if not PermissionEngine.authorize(request.user, "dept.page.view", department=ban):
        return api_error(
            "PERMISSION_DENIED",
            f"Bạn không có quyền xem trang {ban.name}.",
            status=403,
        )
    che_do = PermissionEngine.get_department_access_mode(request.user, ban)
    ds_can_bo = [
        {
            "user_id": a.user_id,
            "display_name": a.user.public_name,
            "position_code": a.position.code,
            "position_name": a.position.name,
            "term_label": a.term_label,
        }
        for a in Appointment.objects.select_related("user", "position").filter(
            department=ban, is_active=True, ended_at__isnull=True
        )
    ]
    return api_ok(
        {
            "id": ban.id,
            "code": ban.code,
            "name": ban.name,
            "slug": ban.slug,
            "description": ban.description,
            "is_demo": ban.is_demo,
            "custom_categories": ban.custom_categories,
            "access_mode": che_do,
            "officers": ds_can_bo,
            "capabilities": {
                "can_assign_tasks": PermissionEngine.authorize(
                    request.user, "dept.task.assign", department=ban
                ),
                "can_approve_tasks": PermissionEngine.authorize(
                    request.user, "dept.task.approve", department=ban
                ),
                "can_manage_members": PermissionEngine.authorize(
                    request.user, "dept.member.manage", department=ban
                ),
                "can_appoint_deputy": PermissionEngine.authorize(
                    request.user, "dept.deputy.appoint", department=ban
                ),
                "can_verify_skills": PermissionEngine.authorize(
                    request.user, "dept.skill.verify", department=ban
                ),
            },
        }
    )


@require_GET
@api_login_required
def api_department_members(request, slug: str):
    """`GET /api/v1/departments/<slug>/members/` — Nhân sự Ban có che PII theo cài đặt riêng tư."""
    ban = Department.objects.filter(slug=slug, is_active=True).first()
    if ban is None:
        return api_error("NOT_FOUND", "Không tìm thấy Ban.", status=404)
    if not PermissionEngine.authorize(request.user, "dept.roster.view", department=ban):
        return api_error(
            "PERMISSION_DENIED",
            f"Bạn không có quyền xem nhân sự {ban.name}.",
            status=403,
        )
    duoc_quan_ly = PermissionEngine.authorize(
        request.user, "dept.member.manage", department=ban
    )
    ds_thanh_vien = []
    for dm in (
        DepartmentMembership.objects.select_related(
            "user", "user__profile", "user__club_membership"
        )
        .filter(department=ban, status=DeptMembershipStatus.ACTIVE)
        .order_by("user__full_name")
    ):
        lien_he = serialize_member_contact_for_viewer(
            request.user, dm.user, can_manage_target=duoc_quan_ly
        )
        cm = dm.user.club_membership_record
        ds_thanh_vien.append(
            {
                "user_id": dm.user_id,
                "member_code": cm.member_code if cm else None,
                "display_name": dm.user.public_name,
                "joined_at": dm.joined_at.isoformat(),
                **lien_he,
            }
        )
    return api_ok(
        {
            "department": ban.slug,
            "access_mode": PermissionEngine.get_department_access_mode(
                request.user, ban
            ),
            "members": ds_thanh_vien,
        }
    )


@require_POST
@api_login_required
def api_appointments_create(request):
    """`POST /api/v1/appointments/` — Bổ nhiệm chức vụ mới (kiểm tra singleton & phân quyền)."""
    try:
        du_lieu_gui = _parse_json_body(request)
        doi_tuong_nhan = get_object_or_404(User, pk=du_lieu_gui.get("user_id"))
        chuc_danh = Position.objects.filter(code=du_lieu_gui.get("position_code")).first()
        if chuc_danh is None:
            return api_error("VALIDATION_ERROR", "Mã chức vụ không hợp lệ.", status=400)
        ban = None
        if du_lieu_gui.get("department_id"):
            ban = get_object_or_404(Department, pk=du_lieu_gui["department_id"])

        bo_nhiem = appoint_officer(
            actor=request.user,
            target_user=doi_tuong_nhan,
            position=chuc_danh,
            department=ban,
            term_label=str(du_lieu_gui.get("term_label", "2026-2027")),
            title_note=str(du_lieu_gui.get("title_note", "")),
        )
        return api_ok(
            {
                "id": bo_nhiem.id,
                "user_id": bo_nhiem.user_id,
                "position_code": bo_nhiem.position.code,
                "department_id": bo_nhiem.department_id,
                "singleton_active_key": bo_nhiem.singleton_active_key,
            },
            status=201,
        )
    except PermissionDenied as exc:
        return api_error("PERMISSION_DENIED", str(exc), status=403)
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", "; ".join(exc.messages), status=400)
    except GovernanceError as exc:
        ma_trang_thai = 409 if exc.code == "CONFLICT_SINGLETON" else 400
        return api_error(exc.code, str(exc), status=ma_trang_thai)


@require_POST
@api_login_required
def api_appointment_end(request, pk: int):
    """`POST /api/v1/appointments/<pk>/end/` — Kết thúc nhiệm kỳ & thu hồi quyền tức thời."""
    bo_nhiem = Appointment.objects.select_related("user", "position", "department").filter(pk=pk).first()
    if bo_nhiem is None:
        return api_error("NOT_FOUND", "Không tìm thấy quyết định bổ nhiệm.", status=404)
    try:
        du_lieu_gui = _parse_json_body(request)
        end_appointment(
            actor=request.user,
            appointment=bo_nhiem,
            reason=str(du_lieu_gui.get("reason", "Kết thúc nhiệm kỳ")),
        )
        return api_ok(
            {
                "id": bo_nhiem.id,
                "is_active": bo_nhiem.is_active,
                "ended_at": bo_nhiem.ended_at.isoformat() if bo_nhiem.ended_at else None,
            }
        )
    except PermissionDenied as exc:
        return api_error("PERMISSION_DENIED", str(exc), status=403)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_http_methods(["GET", "POST"])
@api_login_required
def api_permission_grants(request):
    """`GET / POST /api/v1/permission-grants/` — Danh sách hoặc tạo gói quyền ủy quyền."""
    if request.method == "GET":
        ds_uy_quyen = PermissionEngine.get_active_grants(request.user)
        return api_ok(
            {
                "grants": [
                    {
                        "id": g.id,
                        "bundle_code": g.bundle_code,
                        "bundle_label": g.get_bundle_code_display(),
                        "department_id": g.department_id,
                        "expires_at": g.expires_at.isoformat() if g.expires_at else None,
                    }
                    for g in ds_uy_quyen
                ]
            }
        )
    try:
        du_lieu_gui = _parse_json_body(request)
        bo_nhiem = Appointment.objects.select_related(
            "user", "position", "department"
        ).filter(pk=du_lieu_gui.get("appointment_id")).first()
        if bo_nhiem is None:
            return api_error("NOT_FOUND", "Không tìm thấy quyết định bổ nhiệm.", status=404)
        ban = bo_nhiem.department
        if du_lieu_gui.get("department_id") and ban is None:
            ban = Department.objects.filter(pk=du_lieu_gui["department_id"]).first()
        uy_quyen = grant_delegated_permissions(
            actor=request.user,
            bound_appointment=bo_nhiem,
            bundle_code=str(du_lieu_gui.get("bundle_code", "")),
            department=ban,
            reason=str(du_lieu_gui.get("reason", "Ủy quyền qua API")),
            custom_permission_codes=du_lieu_gui.get("custom_permissions") or None,
        )
        return api_ok(
            {
                "id": uy_quyen.id,
                "grantee_id": uy_quyen.grantee_id,
                "bundle_code": uy_quyen.bundle_code,
            },
            status=201,
        )
    except PermissionDenied as exc:
        return api_error("PERMISSION_DENIED", str(exc), status=403)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_POST
@api_login_required
def api_permission_grant_revoke(request, pk: int):
    """`POST /api/v1/permission-grants/<pk>/revoke/` — Thu hồi gói quyền ủy quyền ngay lập tức."""
    uy_quyen = PermissionGrant.objects.select_related(
        "grantee", "bound_appointment__position", "department"
    ).filter(pk=pk).first()
    if uy_quyen is None:
        return api_error("NOT_FOUND", "Không tìm thấy bản ghi ủy quyền.", status=404)
    try:
        du_lieu_gui = _parse_json_body(request)
        revoke_permission_grant(
            actor=request.user,
            grant=uy_quyen,
            reason=str(du_lieu_gui.get("reason", "Thu hồi ủy quyền")),
        )
        return api_ok({"id": uy_quyen.id, "is_active": uy_quyen.is_active})
    except PermissionDenied as exc:
        return api_error("PERMISSION_DENIED", str(exc), status=403)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_http_methods(["GET", "POST"])
@api_login_required
def api_my_skills(request):
    """`GET / POST /api/v1/skills/me/` — Xem hoặc khai báo kỹ năng cá nhân."""
    if not request.user.has_active_club_access:
        return api_error(
            "PERMISSION_DENIED",
            "Chức năng hồ sơ kỹ năng dành cho thành viên CLB KMG.",
            status=403,
        )
    if request.method == "GET":
        ds_ky_nang = [
            {
                "id": us.id,
                "skill_code": us.skill.code,
                "skill_name": us.skill.name,
                "category": us.skill.category.name,
                "proficiency": us.proficiency,
                "verification_status": us.verification_status,
                "verified_by": us.verified_by.public_name if us.verified_by else None,
            }
            for us in request.user.user_skills.select_related(
                "skill__category", "verified_by"
            )
        ]
        return api_ok({"skills": ds_ky_nang})

    try:
        du_lieu_gui = _parse_json_body(request)
        ky_nang = Skill.objects.filter(code=du_lieu_gui.get("skill_code"), is_active=True).first()
        if ky_nang is None:
            return api_error("VALIDATION_ERROR", "Mã kỹ năng không tồn tại.", status=400)
        trinh_do = str(du_lieu_gui.get("proficiency", SkillProficiency.BEGINNER))
        if trinh_do not in SkillProficiency.values:
            return api_error("VALIDATION_ERROR", "Mức độ thành thạo không hợp lệ.", status=400)
        us = declare_user_skill(
            user=request.user,
            skill=ky_nang,
            proficiency=trinh_do,
            experience_note=str(du_lieu_gui.get("experience_note", "")),
            evidence_url=str(du_lieu_gui.get("evidence_url", "")),
        )
        return api_ok(
            {
                "id": us.id,
                "skill_code": ky_nang.code,
                "verification_status": us.verification_status,
            },
            status=201,
        )
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_POST
@api_login_required
def api_verify_user_skill(request, pk: int):
    """`POST /api/v1/skills/user-skills/<pk>/verify/` — Xác minh kỹ năng thành viên."""
    us = UserSkill.objects.select_related("user", "skill").filter(pk=pk).first()
    if us is None:
        return api_error("NOT_FOUND", "Không tìm thấy hồ sơ kỹ năng.", status=404)
    try:
        du_lieu_gui = _parse_json_body(request)
        ban = Department.objects.filter(pk=du_lieu_gui.get("department_id")).first()
        if ban is None:
            return api_error("VALIDATION_ERROR", "Phải chỉ định department_id.", status=400)
        verify_user_skill(
            actor=request.user,
            user_skill=us,
            department=ban,
            approved=bool(du_lieu_gui.get("approved", True)),
            review_note=str(du_lieu_gui.get("review_note", "")),
        )
        return api_ok(
            {
                "id": us.id,
                "verification_status": us.verification_status,
            }
        )
    except PermissionDenied as exc:
        return api_error("PERMISSION_DENIED", str(exc), status=403)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_GET
@api_login_required
def api_member_lifecycle(request, user_id: int):
    """`GET /api/v1/members/<user_id>/lifecycle/` — Dòng thời gian lịch sử bất biến."""
    doi_tuong_nhan = User.objects.filter(pk=user_id).first()
    if doi_tuong_nhan is None:
        return api_error("NOT_FOUND", "Không tìm thấy thành viên.", status=404)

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
        return api_error(
            "PERMISSION_DENIED",
            "Bạn không có quyền truy cập lịch sử thành viên này.",
            status=403,
        )

    ds_su_kien = [
        {
            "id": ev.id,
            "event_type": ev.event_type,
            "event_type_label": ev.get_event_type_display(),
            "title": ev.title,
            "department": ev.department.name if ev.department_id else None,
            "actor": ev.actor.public_name if ev.actor_id else None,
            "note": ev.note,
            "created_at": ev.created_at.isoformat(),
        }
        for ev in doi_tuong_nhan.lifecycle_events.select_related("department", "actor")
    ]
    return api_ok({"user_id": doi_tuong_nhan.id, "display_name": doi_tuong_nhan.public_name, "events": ds_su_kien})


@require_GET
@api_login_required
def api_resource_access_check(request, resource_code: str):
    """`GET /api/v1/resources/<resource_code>/access-check/` — Kiểm tra quyền truy cập tài liệu ACL."""
    quy_tac = ResourceAccessRule.objects.select_related("department", "recommended_skill").filter(
        resource_code=resource_code
    ).first()
    if quy_tac is None:
        return api_error("NOT_FOUND", "Không tìm thấy tài nguyên.", status=404)
    if not PermissionEngine.can_access_resource(request.user, quy_tac):
        return api_error(
            "PERMISSION_DENIED",
            f"Bạn không được cấp quyền xem tài liệu mật '{quy_tac.title}'. "
            f"(Lưu ý: Có kỹ năng chuyên môn không tự động mở khoá tài liệu mật).",
            status=403,
        )
    return api_ok(
        {
            "resource_code": quy_tac.resource_code,
            "title": quy_tac.title,
            "classification": quy_tac.classification,
            "access_granted": True,
        }
    )


@require_POST
@api_login_required
def api_members_promote(request):
    """
    `POST /api/v1/members/promote/` — Chủ nhiệm hoặc Phó chủ nhiệm nâng role tài khoản Khách (`Guest`)
    lên Thành viên chính thức (`ACTIVE`) VÀ phân vào >= 1 Ban (`department_ids`) để mở chức năng Thành viên.
    """
    try:
        du_lieu_gui = _parse_json_body(request)
        doi_tuong_nhan = User.objects.filter(pk=du_lieu_gui.get("user_id")).first()
        if doi_tuong_nhan is None:
            return api_error("NOT_FOUND", "Không tìm thấy tài khoản người dùng.", status=404)
        ds_ma_ban = du_lieu_gui.get("department_ids") or []
        if isinstance(ds_ma_ban, int):
            ds_ma_ban = [ds_ma_ban]
        if not ds_ma_ban and du_lieu_gui.get("department_id"):
            ds_ma_ban = [du_lieu_gui["department_id"]]
        ds_phong_ban = list(Department.objects.filter(pk__in=ds_ma_ban, is_active=True))
        cm = approve_club_member(
            actor=request.user,
            target_user=doi_tuong_nhan,
            departments=ds_phong_ban,
            note=str(du_lieu_gui.get("note") or "Nâng role Thành viên & phân Ban"),
        )
        return api_ok(
            {
                "user_id": doi_tuong_nhan.id,
                "member_code": cm.member_code,
                "club_status": cm.status,
                "has_active_club_access": doi_tuong_nhan.has_active_club_access,
                "departments": [
                    {"id": d.id, "code": d.code, "name": d.name, "slug": d.slug}
                    for d in ds_phong_ban
                ],
            },
            status=201,
        )
    except PermissionDenied as exc:
        return api_error("PERMISSION_DENIED", str(exc), status=403)
    except GovernanceError as exc:
        return api_error(exc.code, str(exc), status=400)


@require_POST
@api_login_required
def api_admin_assign_leadership(request):
    """
    `POST /api/v1/admin/leadership/` — ĐỘC QUYỀN Admin Server ("admin server là tôi"):
    Nâng cấp một tài khoản đã đăng ký lên `CHAIRMAN` (Chủ nhiệm), `VICE_CHAIRMAN` (Phó CN),
    `DEPT_HEAD` (Trưởng ban + `department_id`), hoặc `ADVISOR` (Cố vấn).
    Mọi vai trò khác (kể cả Chủ nhiệm CLB!) gọi endpoint này đều bị chặn `403 PERMISSION_DENIED`.
    """
    try:
        du_lieu_gui = _parse_json_body(request)
        doi_tuong_nhan = User.objects.filter(pk=du_lieu_gui.get("user_id")).first()
        if doi_tuong_nhan is None:
            return api_error("NOT_FOUND", "Không tìm thấy tài khoản người dùng.", status=404)
        ban = None
        if du_lieu_gui.get("department_id"):
            ban = Department.objects.filter(
                pk=du_lieu_gui["department_id"], is_active=True
            ).first()
            if ban is None:
                return api_error("NOT_FOUND", "Không tìm thấy Ban đã chọn.", status=404)
        bo_nhiem = server_admin_assign_leadership(
            actor=request.user,
            target_user=doi_tuong_nhan,
            position_code=str(du_lieu_gui.get("position_code") or "").strip(),
            department=ban,
            portfolios=du_lieu_gui.get("portfolios") or None,
            term_label=str(du_lieu_gui.get("term_label") or "2026-2027"),
            title_note=str(du_lieu_gui.get("title_note") or ""),
            replace_existing=bool(du_lieu_gui.get("replace_existing", False)),
        )
        return api_ok(
            {
                "appointment_id": bo_nhiem.id,
                "user_id": doi_tuong_nhan.id,
                "position_code": bo_nhiem.position.code,
                "position_name": bo_nhiem.position.name,
                "department_id": bo_nhiem.department_id,
                "club_status": doi_tuong_nhan.club_status,
                "has_active_club_access": doi_tuong_nhan.has_active_club_access,
            },
            status=201,
        )
    except PermissionDenied as exc:
        return api_error("PERMISSION_DENIED", str(exc), status=403)
    except ValidationError as exc:
        return api_error("VALIDATION_ERROR", "; ".join(exc.messages), status=400)
    except GovernanceError as exc:
        ma_trang_thai = 409 if exc.code == "CONFLICT_SINGLETON" else 400
        return api_error(exc.code, str(exc), status=ma_trang_thai)
