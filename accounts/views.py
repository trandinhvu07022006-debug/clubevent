"""View cho M1 - Đăng ký Email/SĐT, Xác minh OTP 6 số, Quản trị Admin Server & Phiên Thiết bị."""
from __future__ import annotations

import math

from django.utils import timezone

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from urllib.parse import urlencode

from core.pagination import paginate
from core.security import is_rate_limited
from registrations.services import attended_events, user_stats

from .forms import (
    AppPasswordResetForm,
    validate_demo_email,
    ExtendedProfileForm,
    LoginForm,
    OTPVerifyForm,
    ProfileForm,
    RegisterForm,
    RoleForm,
)
from .models import AuditLog, OTPVerificationChallenge, OtpChannel, User, UserSession
from .permissions import admin_required
from .services import (
    OtpVerificationError,
    confirm_email_verification,
    ensure_user_profile,
    issue_otp_challenge,
    mask_destination,
    record_login_session,
    resolve_post_login_url,
    revoke_all_other_sessions,
    revoke_user_session,
    select_default_otp_channel,
    set_account_lock_state,
    verify_otp_challenge,
)
from .sms import sms_available
from .throttle import login_blocked


def _safe_next(request, default="pages:dashboard"):
    """Chỉ cho quay về URL trong site, chặn open redirect qua tham số next."""
    url = request.POST.get("next") or request.GET.get("next") or ""
    if url and url_has_allowed_host_and_scheme(url, {request.get_host()},
                                               request.is_secure()):
        return url
    return reverse(default)


class AppLoginView(LoginView):
    """F1.2 - Đăng nhập bằng Email / SĐT / Username có chống brute-force + Smart Post-Login Router."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        if login_blocked(request):
            so_giay = request.login_retry_after
            form = self.authentication_form(request, initial={"username": request.POST.get("username", "")[:254]})
            return self.render_to_response(
                self.get_context_data(form=form, wait_minutes=so_giay // 60), status=429,
                headers={"Retry-After": str(so_giay), "Cache-Control": "no-store"})
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        phan_hoi = super().form_valid(form)
        record_login_session(self.request, self.request.user)
        return phan_hoi

    def get_default_redirect_url(self):
        return resolve_post_login_url(self.request.user)


class AppLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.session.session_key:
            UserSession.objects.filter(
                user=request.user,
                session_key=request.session.session_key,
                revoked_at__isnull=True,
            ).update(revoked_reason="Người dùng chủ động đăng xuất")
        return super().post(request, *args, **kwargs)


def register(request):
    """
    F1.1 - Đăng ký tài khoản qua Email hoặc SĐT:
    - Tạo tài khoản mặc định ở chế độ Khách (`club_status == 'GUEST'`).
    - Tự động phát hành mã OTP 6 chữ số qua SMS hoặc Email.
    - Chuyển hướng sang màn hình xác minh OTP `/taikhoan/xacminh-otp/`.
    """
    if request.user.is_authenticated:
        return redirect(resolve_post_login_url(request.user))
    if request.method == "POST" and is_rate_limited(
        request,
        scope="auth_register",
        limit=40 if getattr(settings, "KMG_EMAIL_MODE", "") == "public" else 10,
        window_seconds=600,
    ):
        form = RegisterForm()
        messages.error(request, "Bạn gửi yêu cầu đăng ký quá nhanh. Vui lòng thử lại sau.")
        return render(request, "accounts/register.html", {"form": form}, status=429)
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        from django.db import IntegrityError, transaction
        try:
            with transaction.atomic():
                nguoi_dung = form.save()
                ensure_user_profile(nguoi_dung)
        except IntegrityError:
            form.add_error(None, "Không thể hoàn tất đăng ký với thông tin này. Kiểm tra lại hoặc đăng nhập.")
            return render(request, "accounts/register.html", {"form": form})
        kenh_da_chon = form.cleaned_data.get("resolved_otp_channel")
        try:
            from organization.models import LifecycleEventType
            from organization.services import record_lifecycle_event

            tom_tat_lien_he = ", ".join(
                phan
                for phan in (
                    f"Email: {nguoi_dung.email}" if nguoi_dung.email else "",
                    f"SĐT: {nguoi_dung.phone}" if nguoi_dung.phone else "",
                )
                if phan
            )
            record_lifecycle_event(
                user=nguoi_dung,
                event_type=LifecycleEventType.REGISTERED,
                actor=nguoi_dung,
                title="Đăng ký tài khoản trên hệ thống KMG (Mặc định: Khách)",
                note=f"Username: {nguoi_dung.username} ({tom_tat_lien_he})",
            )
        except Exception:
            pass

        login(request, nguoi_dung)
        record_login_session(request, nguoi_dung)
        if nguoi_dung.email and getattr(settings, "REQUIRE_EMAIL_OTP", True) and nguoi_dung.needs_email_verification:
            try:
                from .services import OTPError, send_email_otp
                send_email_otp(nguoi_dung)
                messages.info(
                    request,
                    f"Đã gửi mã xác minh tới {mask_destination(OtpChannel.EMAIL, nguoi_dung.email)}. Nhập mã để hoàn tất đăng ký."
                )
            except OTPError as e:
                messages.warning(request, str(e))
            return redirect("accounts:verify_email")

        try:
            thu_thach, _ = issue_otp_challenge(
                user=nguoi_dung, channel=kenh_da_chon, request=request,
            )
        except OtpVerificationError as exc:
            request.session["last_otp_channel"] = kenh_da_chon
            messages.warning(request, f"Tài khoản Khách đã được tạo. {exc}")
            return redirect("accounts:verify_otp")
        request.session["last_otp_channel"] = thu_thach.channel
        da_che = mask_destination(thu_thach.channel, thu_thach.destination)
        messages.success(
            request,
            f"Đăng ký tài khoản thành công (chế độ mặc định: Khách)! "
            f"Mã OTP 6 chữ số đã được gửi qua {thu_thach.get_channel_display()} tới {da_che}.",
        )
        return redirect("accounts:verify_otp")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def verify_otp_view(request):
    """
    Trang nhập mã xác minh OTP 6 chữ số qua SMS hoặc Email (`/taikhoan/xacminh-otp/`).
    Sau khi xác minh OTP thành công, tài khoản vẫn giữ mặc định là Khách (`GUEST`) cho đến khi
    được Chủ nhiệm / Phó chủ nhiệm nâng role & phân Ban (hoặc Admin Server nâng cấp lãnh đạo).
    """
    nguoi_dung = request.user
    kenh_duoc_yeu_cau = (
        request.POST.get("channel")
        or request.GET.get("channel")
        or request.session.get("last_otp_channel")
        or ""
    ).upper()

    thu_thach_hien_tai = (
        OTPVerificationChallenge.objects.filter(
            user=nguoi_dung,
            used_at__isnull=True,
            invalidated_at__isnull=True,
        )
        .order_by("-created_at", "-id")
        .first()
    )

    try:
        kenh_thuc_te = (
            kenh_duoc_yeu_cau
            if kenh_duoc_yeu_cau in (OtpChannel.EMAIL, OtpChannel.SMS)
            else (
                thu_thach_hien_tai.channel
                if thu_thach_hien_tai is not None
                else select_default_otp_channel(nguoi_dung)
            )
        )
    except OtpVerificationError:
        kenh_thuc_te = ""

    form = OTPVerifyForm(
        request.POST if request.method == "POST" else None,
        initial={"channel": kenh_thuc_te},
    )
    if request.method == "POST" and form.is_valid():
        try:
            da_xac_minh = verify_otp_challenge(
                user=nguoi_dung,
                raw_code=form.cleaned_data["code"],
                channel=form.cleaned_data.get("channel") or None,
            )
            request.session.pop("dev_otp_hint", None)
            nguoi_dung.refresh_from_db()
            if nguoi_dung.club_status == "GUEST" and not nguoi_dung.is_server_admin:
                messages.success(
                    request,
                    f"Xác minh OTP qua {da_xac_minh.get_channel_display()} thành công! "
                    "Bạn đặt được vé và dùng KMG AI ngay. Muốn vào câu lạc bộ, hãy mở mục Ứng tuyển thành viên.",
                )
            else:
                messages.success(
                    request,
                    f"Đã xác minh thành công mã OTP qua {da_xac_minh.get_channel_display()}!",
                )
            return redirect(resolve_post_login_url(nguoi_dung))
        except OtpVerificationError as exc:
            form.add_error("code", str(exc))

    dich_den = (
        nguoi_dung.normalized_email
        if kenh_thuc_te == OtpChannel.EMAIL
        else nguoi_dung.normalized_phone
    )
    from .services import resend_wait_seconds
    return render(
        request,
        "accounts/verify_otp.html",
        {
            "form": form,
            "effective_channel": kenh_thuc_te,
            "channel_label": dict(OtpChannel.choices).get(kenh_thuc_te, "OTP"),
            "masked_destination": mask_destination(kenh_thuc_te, dich_den or ""),
            "active_challenge": thu_thach_hien_tai,
            "can_use_email": bool(nguoi_dung.normalized_email),
            "can_use_sms": bool(nguoi_dung.normalized_phone) and sms_available(),
            "otp_ttl_seconds": settings.OTP_TTL_SECONDS,
            "remaining": max(0, math.ceil((min(thu_thach_hien_tai.expires_at, thu_thach_hien_tai.created_at + timezone.timedelta(seconds=settings.OTP_TTL_SECONDS)) - timezone.now()).total_seconds())) if thu_thach_hien_tai else 0,
            "wait": resend_wait_seconds(nguoi_dung),
        },
    )


@require_POST
@login_required
def resend_otp_view(request):
    """Gửi mới / gửi lại mã OTP 6 chữ số qua Email hoặc SMS (có Rate-Limit chống spam)."""
    if is_rate_limited(
        request,
        scope="auth_resend_otp",
        limit=5,
        window_seconds=600,
        identifier=str(request.user.pk),
    ):
        messages.warning(
            request,
            "Bạn đã yêu cầu gửi mã OTP quá nhiều lần liên tiếp. Vui lòng chờ vài phút.",
        )
        return redirect("accounts:verify_otp")

    kenh_uu_tien = (request.POST.get("channel") or "").strip().upper() or None
    try:
        thu_thach, _ = issue_otp_challenge(
            user=request.user,
            channel=kenh_uu_tien,
            request=request,
        )
        request.session["last_otp_channel"] = thu_thach.channel
        da_che = mask_destination(thu_thach.channel, thu_thach.destination)
        messages.success(
            request,
            f"Đã gửi mã OTP 6 chữ số mới qua {thu_thach.get_channel_display()} tới {da_che}.",
        )
    except OtpVerificationError as exc:
        messages.error(request, str(exc))
    return redirect("accounts:verify_otp")


def verify_email(request, token: str = ""):
    """Xác minh địa chỉ email qua mã OTP (khi token rỗng) hoặc liên kết token 1 lần."""
    if not token:
        return verify_email_view(request)
    nguoi_da_xac_minh = confirm_email_verification(token)
    if nguoi_da_xac_minh is None:
        messages.error(
            request,
            "Liên kết xác minh email không hợp lệ hoặc đã hết hạn.",
        )
    else:
        messages.success(
            request,
            f"Đã xác minh thành công địa chỉ email {nguoi_da_xac_minh.email}!",
        )
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    return redirect("accounts:login")


@require_POST
@login_required
def resend_verification_email(request):
    """Gửi lại email xác minh (có giới hạn tần suất chống spam)."""
    if request.user.is_email_verified:
        messages.info(request, "Email của bạn đã được xác minh trước đó.")
        return redirect("accounts:profile")
    if is_rate_limited(
        request,
        scope="auth_resend_verify",
        limit=3,
        window_seconds=600,
        identifier=str(request.user.pk),
    ):
        messages.warning(
            request,
            "Bạn vừa yêu cầu gửi mã xác minh. Vui lòng chờ ít phút trước khi gửi lại.",
        )
        return redirect("accounts:profile")
    from .services import OTPError, send_email_otp
    try:
        send_email_otp(request.user, resend=True)
        messages.success(request, "Đã gửi mã xác minh tới hộp thư của bạn.")
    except OTPError as exc:
        messages.warning(request, str(exc))
    return redirect("accounts:verify_email")


@login_required
def profile(request):
    """F1.3 - Cập nhật hồ sơ, xác minh OTP, cài đặt quyền riêng tư PII và xem lịch sử tham gia."""
    ho_so_nguoi_ngoai = ensure_user_profile(request.user)
    hanh_dong = request.POST.get("form_type", "basic")
    form = ProfileForm(
        request.POST if (request.method == "POST" and hanh_dong == "basic") else None,
        request.FILES if (request.method == "POST" and hanh_dong == "basic") else None,
        instance=request.user,
    )
    form_nguoi_ngoai = ExtendedProfileForm(
        request.POST if (request.method == "POST" and hanh_dong == "extended") else None,
        instance=ho_so_nguoi_ngoai,
    )
    if request.method == "POST":
        if hanh_dong == "extended" and form_nguoi_ngoai.is_valid():
            form_nguoi_ngoai.save()
            messages.success(request, "Đã cập nhật hồ sơ mở rộng & cài đặt quyền riêng tư.")
            return redirect("accounts:profile")
        if hanh_dong == "basic" and form.is_valid():
            form.save()
            messages.success(request, "Đã cập nhật hồ sơ.")
            return redirect("accounts:profile")

    da_tham_du = list(attended_events(request.user))
    phien_dang_mo = list(
        request.user.device_sessions.filter(revoked_at__isnull=True)[:10]
    )
    playlist_cua_toi = []
    if request.user.has_active_club_access:
        from social.models import MusicPlaylist

        playlist_cua_toi = list(MusicPlaylist.objects.filter(owner=request.user).prefetch_related("items")[:4])
    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "ext_form": form_nguoi_ngoai,
            "attended": da_tham_du,
            "stats": user_stats(request.user),
            "active_sessions": phien_dang_mo,
            "current_session_key": request.session.session_key,
            "my_playlists": playlist_cua_toi,
        },
    )


@login_required
def session_list(request):
    """Trang quản lý các thiết bị đã đăng nhập."""
    ds_phien = request.user.device_sessions.all()[:30]
    return render(
        request,
        "accounts/sessions.html",
        {
            "sessions": ds_phien,
            "current_session_key": request.session.session_key,
        },
    )


@require_POST
@login_required
def session_revoke(request, pk):
    """Đăng xuất từ xa một phiên thiết bị của chính người dùng."""
    doi_tuong_phien = get_object_or_404(UserSession, pk=pk, user=request.user)
    if doi_tuong_phien.session_key == request.session.session_key:
        messages.warning(
            request,
            "Đây là thiết bị hiện tại. Hãy dùng nút Đăng xuất nếu muốn thoát phiên này.",
        )
        return redirect("accounts:sessions")
    revoke_user_session(request.user, doi_tuong_phien)
    messages.success(request, f"Đã thu hồi phiên trên {doi_tuong_phien.device_label}.", extra_tags="kmg-security-saved")
    return redirect("accounts:sessions")


@require_POST
@login_required
def session_revoke_others(request):
    """Đăng xuất toàn bộ thiết bị khác trừ thiết bị hiện tại."""
    so_luong = revoke_all_other_sessions(request.user, request.session.session_key or "")
    messages.success(request, f"Đã đăng xuất {so_luong} thiết bị khác.", extra_tags="kmg-security-saved")
    return redirect("accounts:sessions")


@login_required
def membership_status_portal(request):
    """
    Cổng thông tin hạn chế (Restricted Portal) dành cho thành viên đang bị tạm khoá
    (`ClubMembership.status == SUSPENDED`) hoặc ứng viên theo dõi trạng thái hồ sơ.
    Cho phép thành viên đang `SUSPENDED` gửi đơn khiếu nại / giải trình độc lập (`WF24`).
    """
    from operations.models import Appeal, AppealTargetType, DisciplineCase
    from operations.services import submit_appeal
    from organization.services import GovernanceError

    cm = request.user.club_membership_record
    if request.method == "POST" and request.POST.get("action") == "submit_appeal":
        ma_vu_viec = (request.POST.get("discipline_case_id") or "").strip()
        vu_ky_luat = (
            DisciplineCase.objects.filter(pk=ma_vu_viec, target_user=request.user).first()
            if ma_vu_viec.isdigit()
            else None
        )
        try:
            khieu_nai = submit_appeal(
                appellant=request.user,
                target_type=AppealTargetType.MEMBERSHIP_SUSPENSION,
                reason=request.POST.get("reason", ""),
                discipline_case=vu_ky_luat,
                evidence_url=request.POST.get("evidence_url", ""),
            )
            messages.success(
                request,
                f"Đã gửi đơn khiếu nại / giải trình #{khieu_nai.pk} tới Ban Chủ nhiệm xem xét độc lập.",
            )
            return redirect("accounts:membership_status")
        except (GovernanceError, PermissionDenied) as exc:
            messages.error(request, str(exc))

    vong_doi = []
    ds_don = []
    if hasattr(request.user, "lifecycle_events"):
        vong_doi = list(request.user.lifecycle_events.select_related("department", "actor")[:20])
    if hasattr(request.user, "membership_applications"):
        ds_don = list(
            request.user.membership_applications.select_related(
                "primary_department", "secondary_department"
            )
        )
    vu_viec_cua_toi = list(
        DisciplineCase.objects.select_related("reviewed_by")
        .filter(target_user=request.user)
        .order_by("-created_at")[:10]
    )
    khieu_nai_cua_toi = list(
        Appeal.objects.select_related("decided_by", "original_actor")
        .filter(appellant=request.user)
        .order_by("-created_at")[:10]
    )
    dong_gop_cua_toi = []
    danh_gia_cua_toi = []
    if hasattr(request.user, "member_contributions"):
        dong_gop_cua_toi = list(
            request.user.member_contributions.select_related("ledger_transaction", "department")[:10]
        )
    if hasattr(request.user, "evaluations_received"):
        danh_gia_cua_toi = list(
            request.user.evaluations_received.select_related("cycle", "department")
            .filter(status="CONFIRMED")[:10]
        )
    return render(
        request,
        "accounts/membership_status.html",
        {
            "club_membership": cm,
            "lifecycle": vong_doi,
            "applications": ds_don,
            "my_cases": vu_viec_cua_toi,
            "my_appeals": khieu_nai_cua_toi,
            "my_contributions": dong_gop_cua_toi,
            "my_evaluations": danh_gia_cua_toi,
        },
    )


class AppPasswordChangeView(PasswordChangeView):
    """F1.3 - Đổi mật khẩu, thu hồi các thiết bị khác để bảo vệ tài khoản."""

    template_name = "accounts/password_change.html"
    form_class = PasswordChangeForm
    success_url = reverse_lazy("accounts:profile")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for truong_du_lieu in form.fields.values():
            truong_du_lieu.widget.attrs.update({"class": "form-control"})
        return form

    def form_valid(self, form):
        phan_hoi = super().form_valid(form)
        self.request.user.bump_authz_version()
        revoke_all_other_sessions(
            self.request.user, self.request.session.session_key or ""
        )
        messages.success(self.request, "Đã đổi mật khẩu thành công.")
        AuditLog.write(self.request.user, "Đổi mật khẩu", self.request.user)
        return phan_hoi


class AppPasswordResetView(PasswordResetView):
    """SEC-06 - Đặt lại mật khẩu giới hạn 5 yêu cầu/giờ theo IP trong Cache."""

    template_name = "accounts/password_reset_form.html"
    email_template_name = "emails/password_reset.txt"
    html_email_template_name = "emails/password_reset.html"
    subject_template_name = "emails/password_reset_subject.txt"
    form_class = AppPasswordResetForm
    success_url = reverse_lazy("accounts:password_reset_done")

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and is_rate_limited(
            request,
            scope="auth_password_reset",
            limit=5,
            window_seconds=3600,
        ):
            return redirect(self.success_url)
        return super().dispatch(request, *args, **kwargs)


class AppPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")

    def form_valid(self, form):
        phan_hoi = super().form_valid(form)
        self.user.bump_authz_version()
        AuditLog.write(self.user, "Đặt lại mật khẩu", self.user.username)
        return phan_hoi


@admin_required
def user_list(request):
    """
    F1.4 - Bảng Điều khiển Admin Server (`/taikhoan/quanly/`):
    Xem danh sách tài khoản mới đăng ký (Khách / Thành viên / Lãnh đạo), trạng thái OTP,
    và nâng cấp trực tiếp các chức vụ Chủ nhiệm, Phó chủ nhiệm, Trưởng ban, Cố vấn.
    """
    tu_khoa = request.GET.get("q", "").strip()
    hang = request.GET.get("tier", "all").strip()
    ds_nguoi_dung = (
        User.objects.select_related("club_membership")
        .prefetch_related(
            "appointments__position",
            "appointments__department",
            "department_memberships__department",
        )
        .order_by("-created_at")
    )
    if tu_khoa:
        ds_nguoi_dung = ds_nguoi_dung.filter(
            Q(full_name__icontains=tu_khoa)
            | Q(display_name__icontains=tu_khoa)
            | Q(mssv__icontains=tu_khoa)
            | Q(username__icontains=tu_khoa)
            | Q(email__icontains=tu_khoa)
            | Q(phone__icontains=tu_khoa)
            | Q(normalized_phone__icontains=tu_khoa)
        )
    if hang == "guest":
        ds_nguoi_dung = ds_nguoi_dung.filter(club_membership__isnull=True)
    elif hang == "member":
        ds_nguoi_dung = ds_nguoi_dung.filter(club_membership__status="ACTIVE")
    elif hang == "leadership":
        ds_nguoi_dung = ds_nguoi_dung.filter(
            appointments__is_active=True,
            appointments__ended_at__isnull=True,
        ).distinct()

    trang_hien_tai, chuoi_truy_van = paginate(request, ds_nguoi_dung, per_page=20)
    return render(
        request,
        "accounts/user_list.html",
        {
            "users": trang_hien_tai,
            "page_obj": trang_hien_tai,
            "querystring": chuoi_truy_van,
            "keyword": tu_khoa,
            "tier": hang,
        },
    )


@admin_required
def user_set_role(request, pk):
    """
    F1.4 - Trang Quản trị Tài khoản & Nâng cấp Chức vụ Lãnh đạo CLB dành riêng cho Admin Server:
    1. Đổi vai trò BTC sự kiện / Admin Server (`RoleForm`).
    2. Nâng cấp tài khoản đã đăng ký lên `Chủ nhiệm`, `Phó chủ nhiệm`, `Trưởng ban` (chọn Ban), `Cố vấn`.
    3. Kết thúc nhiệm kỳ lãnh đạo hiện có.
    """
    from organization.models import Appointment, Department, GrantBundleCode, Position
    from organization.permissions import (
        CLUB_DUTY_PERMISSIONS,
        RETIRED_BUNDLES,
        VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS,
    )
    from organization.services import ensure_organization_catalog

    ensure_organization_catalog()
    doi_tuong_nhan = get_object_or_404(User, pk=pk)
    if request.method == "POST" and doi_tuong_nhan == request.user:
        messages.error(request, "Không thể tự đổi vai trò hệ thống của chính mình.")
        return redirect("accounts:user_list")

    form = RoleForm(request.POST or None, instance=doi_tuong_nhan)
    if request.method == "POST" and form.is_valid():
        vai_tro_cu = doi_tuong_nhan.get_role_display()
        form.save()
        doi_tuong_nhan.bump_authz_version()
        AuditLog.write(
            request.user,
            "Gán role",
            doi_tuong_nhan,
            f"{vai_tro_cu} -> {doi_tuong_nhan.get_role_display()}",
        )
        messages.success(request, f"Đã đổi vai trò hệ thống của {doi_tuong_nhan.public_name}.")
        return redirect("accounts:user_list")

    bo_nhiem_hieu_luc = list(
        Appointment.objects.select_related("position", "department")
        .prefetch_related("permission_grants")
        .filter(user=doi_tuong_nhan, is_active=True, ended_at__isnull=True)
        .order_by("position__rank_order")
    )
    ds_phong_ban = list(Department.objects.filter(is_active=True))
    ds_chuc_danh = list(Position.objects.all().order_by("rank_order"))
    mang_pho_chu_nhiem = [
        (ma, GrantBundleCode(ma).label)
        for ma in (*VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS, *CLUB_DUTY_PERMISSIONS)
        if ma not in RETIRED_BUNDLES
    ]
    return render(
        request,
        "accounts/user_role.html",
        {
            "form": form,
            "target": doi_tuong_nhan,
            "departments": ds_phong_ban,
            "positions": ds_chuc_danh,
            "vc_portfolios": mang_pho_chu_nhiem,
            "active_appointments": bo_nhiem_hieu_luc,
        },
    )


@require_POST
@admin_required
def user_assign_leadership(request, pk):
    """Admin Server nâng cấp trực tiếp tài khoản đã đăng ký lên Chủ nhiệm, Phó CN, Trưởng ban, Cố vấn."""
    from organization.models import Department
    from organization.services import GovernanceError, server_admin_assign_leadership

    doi_tuong_nhan = get_object_or_404(User, pk=pk)
    ma_chuc_danh = (request.POST.get("position_code") or "").strip()
    id_ban = (request.POST.get("department_id") or "").strip()
    phong_ban = Department.objects.filter(pk=id_ban, is_active=True).first() if id_ban else None
    ds_mang_phu_trach = request.POST.getlist("portfolios")
    ten_nhiem_ky = (request.POST.get("term_label") or "2026-2027").strip()
    ghi_chu_tieu_de = (request.POST.get("title_note") or "").strip()
    thay_cai_da_co = request.POST.get("replace_existing") == "1"

    try:
        bo_nhiem = server_admin_assign_leadership(
            actor=request.user,
            target_user=doi_tuong_nhan,
            position_code=ma_chuc_danh,
            department=phong_ban,
            portfolios=ds_mang_phu_trach,
            term_label=ten_nhiem_ky,
            title_note=ghi_chu_tieu_de,
            replace_existing=thay_cai_da_co,
        )
        chu_pham_vi = f" ({bo_nhiem.department.name})" if bo_nhiem.department_id else " (Toàn CLB)"
        messages.success(
            request,
            f"Đã bổ nhiệm {doi_tuong_nhan.public_name} làm {bo_nhiem.position.name}{chu_pham_vi}.",
        )
    except (GovernanceError, PermissionDenied) as exc:
        messages.error(request, str(exc))
    return redirect("accounts:user_role", pk=doi_tuong_nhan.pk)


@require_POST
@admin_required
def user_end_leadership(request, pk, appt_pk):
    """Admin Server kết thúc nhiệm kỳ / thu hồi chức vụ lãnh đạo CLB."""
    from organization.models import Appointment
    from organization.services import GovernanceError, end_appointment

    doi_tuong_nhan = get_object_or_404(User, pk=pk)
    bo_nhiem = get_object_or_404(
        Appointment.objects.select_related("user", "position", "department"),
        pk=appt_pk,
        user=doi_tuong_nhan,
    )
    ly_do = (request.POST.get("reason") or "Admin Server thu hồi / kết thúc nhiệm kỳ").strip()
    try:
        end_appointment(actor=request.user, appointment=bo_nhiem, reason=ly_do)
        messages.success(
            request,
            f"Đã kết thúc chức vụ {bo_nhiem.position.name} của {doi_tuong_nhan.public_name} và thu hồi quyền tức thời.",
        )
    except (GovernanceError, PermissionDenied) as exc:
        messages.error(request, str(exc))
    return redirect("accounts:user_role", pk=doi_tuong_nhan.pk)


@require_POST
@admin_required
def user_toggle_lock(request, pk):
    """F1.4 - Khoá hoặc mở khoá tài khoản, thu hồi phiên và ghi lịch sử."""
    doi_tuong_nhan = get_object_or_404(User, pk=pk)
    if doi_tuong_nhan == request.user:
        messages.error(request, "Không thể tự khoá tài khoản của mình.")
        return redirect("accounts:user_list")
    ly_do = request.POST.get("reason", "").strip()
    set_account_lock_state(
        actor=request.user,
        target=doi_tuong_nhan,
        locked=not doi_tuong_nhan.is_locked,
        reason=ly_do,
    )
    messages.success(request, "Đã cập nhật trạng thái tài khoản.")
    return redirect("accounts:user_list")


@admin_required
def audit_log(request):
    """F0.2 - Xem nhật ký thao tác, 200 dòng gần nhất."""
    return render(
        request,
        "accounts/audit_log.html",
        {"logs": AuditLog.objects.select_related("user")[:200]},
    )


@require_POST
@login_required
def correct_pending_email(request):
    """Correct the mailbox of a pending guest after confirming their password."""
    from django import forms
    from django.db import IntegrityError, transaction
    from .models import AccountStatus, EmailOTP, EmailVerificationToken, Role, User, canonical_email
    from .services import OTPError, send_email_otp

    if is_rate_limited(request, "otp_correct_email", 5, 900, identifier=str(request.user.pk), per_ip=False):
        return HttpResponse("Vui lòng thử lại sau.", status=429)
    try:
        email = forms.EmailField(max_length=254).clean(request.POST.get("email", "")).lower()
        validate_demo_email(email)
        with transaction.atomic():
            nguoi_dung = User.objects.select_for_update().get(pk=request.user.pk)
            if (nguoi_dung.role != Role.GUEST or nguoi_dung.account_status != AccountStatus.UNVERIFIED
                    or nguoi_dung.is_otp_verified or not nguoi_dung.check_password(request.POST.get("current_password", ""))):
                raise forms.ValidationError("Không thể cập nhật địa chỉ. Hãy kiểm tra thông tin xác nhận.")
            if User.objects.exclude(pk=nguoi_dung.pk).filter(email_canonical=canonical_email(email)).exists():
                raise forms.ValidationError("Không thể dùng địa chỉ này.")
            if email == nguoi_dung.normalized_email:
                raise forms.ValidationError("Địa chỉ chưa thay đổi.")
            bay_gio = timezone.now()
            nguoi_dung.email = email
            nguoi_dung.save(update_fields=["email"])
            EmailOTP.objects.filter(user=nguoi_dung, used_at__isnull=True).update(used_at=bay_gio)
            OTPVerificationChallenge.objects.filter(user=nguoi_dung, invalidated_at__isnull=True).update(invalidated_at=bay_gio)
            EmailVerificationToken.objects.filter(user=nguoi_dung, used_at__isnull=True).update(used_at=bay_gio)
        messages.info(request, "Đã cập nhật địa chỉ nhận mã.")
        send_email_otp(nguoi_dung)
        messages.success(request, "Đã gửi mã tới địa chỉ mới.")
    except forms.ValidationError as exc:
        messages.error(request, exc.messages[0])
    except IntegrityError:
        messages.error(request, "Không thể dùng địa chỉ này.")
    except OTPError as exc:
        messages.warning(request, str(exc))
    return redirect("accounts:verify_email")


@login_required
def verify_email_view(request):
    """
    F1.7 - Nhập mã OTP xác minh email cho tài khoản Khách đặt vé.
    """
    nguoi_dung = request.user
    dia_chi_tiep_theo = _safe_next(request)
    if not nguoi_dung.needs_email_verification:
        if nguoi_dung.email_verified_at:
            messages.info(request, "Email của bạn đã được xác minh, không cần nhập mã nữa.")
        return redirect(dia_chi_tiep_theo)

    if request.method == "POST":
        try:
            from .services import OTPError, send_email_otp, verify_email_otp
            if request.POST.get("action") == "send":
                send_email_otp(nguoi_dung)
                messages.success(request, f"Đã gửi mã xác minh tới {mask_destination(OtpChannel.EMAIL, nguoi_dung.email)}.")
            else:
                verify_email_otp(nguoi_dung, request.POST.get("code", ""))
                messages.success(request, "Xác minh email thành công. Bạn đã có thể đặt vé.")
                return redirect(dia_chi_tiep_theo)
        except OTPError as e:
            messages.error(request, str(e))
        # PRG: tránh F5 gửi lại POST
        url = request.path
        if request.POST.get("next"):
            url += "?" + urlencode({"next": request.POST["next"]})
        return redirect(url)

    from .services import resend_wait_seconds
    da_cap = nguoi_dung.email_otps.filter(used_at__isnull=True).values_list("created_at", flat=True).first()
    het_han = da_cap + timezone.timedelta(seconds=settings.OTP_TTL_SECONDS) if da_cap else None
    so_con_lai = max(0, math.ceil((het_han - timezone.now()).total_seconds())) if het_han else 0
    return render(request, "accounts/verify_email.html", {
        "user": nguoi_dung,
        "next": dia_chi_tiep_theo,
        "has_code": so_con_lai > 0,
        "remaining": so_con_lai,
        "ttl": settings.OTP_TTL_SECONDS,
        "masked_email": mask_destination(OtpChannel.EMAIL, nguoi_dung.email),
        "wait": resend_wait_seconds(nguoi_dung),
    })
