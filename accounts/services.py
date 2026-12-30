"""
Tầng Service cho M1 - Xác thực Đa Định danh (Email / SĐT / Username),
Xác minh OTP 6 số qua SMS hoặc Email, Quản lý Phiên Thiết bị &
Bộ định tuyến Thông minh sau Đăng nhập (Smart Post-Login Router).
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import math
import secrets

from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F, Q, Sum
from django.urls import reverse
from django.utils import timezone

from core.security import get_client_ip

from .models import (
    AccountStatus,
    AccountStatusHistory,
    AuditLog,
    EmailOTP,
    EmailVerificationToken,
    OTPVerificationChallenge,
    OtpChannel,
    Role,
    User,
    UserProfile,
    UserSession,
    is_valid_phone_number,
    normalize_phone_number,
)
from .sms import send_sms_otp, sms_available

EMAIL_VERIFY_TTL_HOURS = 24
logger = logging.getLogger(__name__)


class OtpVerificationError(ValueError):
    """Lỗi nghiệp vụ khi phát hành hoặc xác minh mã OTP 6 chữ số."""

    def __init__(self, message: str, code: str = "OTP_INVALID"):
        super().__init__(message)
        self.code = code

    @property
    def status_code(self) -> int:
        if self.code in ("OTP_RATE_LIMIT", "OTP_COOLDOWN"):
            return 429
        return 503 if self.code == "OTP_DELIVERY_FAILED" else 400


def ensure_user_profile(user: User) -> UserProfile:
    ho_so, _ = UserProfile.objects.get_or_create(user=user)
    return ho_so


def find_user_by_login_identifier(identifier: str) -> User | None:
    """
    Cho phép người dùng đăng nhập bằng:
    1. Tên đăng nhập (`username`), HOẶC
    2. Địa chỉ Email (`normalized_email`, không phân biệt hoa/thường), HOẶC
    3. Số điện thoại (`normalized_phone`, tự chuẩn hoá `+84...` / `09...`).
    """
    tho = (identifier or "").strip()
    if not tho:
        return None

    theo_ten_dang_nhap = User.objects.filter(username__iexact=tho).first()
    if theo_ten_dang_nhap is not None:
        return theo_ten_dang_nhap

    if "@" in tho:
        return User.objects.filter(normalized_email=tho.lower()).first()

    so_da_chuan_hoa = normalize_phone_number(tho)
    if so_da_chuan_hoa and is_valid_phone_number(tho):
        return User.objects.filter(normalized_phone=so_da_chuan_hoa).first()

    return None


def mask_destination(channel: str, destination: str) -> str:
    """Che bớt Email hoặc SĐT khi hiển thị trên màn hình xác minh OTP."""
    noi_den = (destination or "").strip()
    if not noi_den:
        return "Chưa có"
    if channel == OtpChannel.EMAIL and "@" in noi_den:
        ten_hop_thu, ten_mien = noi_den.split("@", 1)
        phan_dau = ten_hop_thu[:2] if len(ten_hop_thu) >= 2 else ten_hop_thu[:1]
        return f"{phan_dau}***@{ten_mien}"
    if len(noi_den) >= 7:
        return f"{noi_den[:3]}***{noi_den[-4:]}"
    return "***"


def _hash_otp_code(
    user_id: int,
    channel: str,
    destination: str,
    raw_code: str,
) -> str:
    """Băm mã OTP 6 chữ số bằng HMAC-SHA256 gắn chặt với user_id, kênh và đích nhận."""
    bi_mat = settings.SECRET_KEY.encode("utf-8")
    tin = f"kmg-otp-v1:{user_id}:{channel}:{destination}:{raw_code}".encode("utf-8")
    return hmac.new(bi_mat, tin, hashlib.sha256).hexdigest()


def select_default_otp_channel(
    user: User,
    preferred_channel: str | None = None,
) -> str:
    """Chọn kênh gửi OTP phù hợp với thông tin liên hệ của tài khoản."""
    tuy_chon = (preferred_channel or "").strip().upper()
    if tuy_chon == OtpChannel.SMS and user.normalized_phone and sms_available():
        return OtpChannel.SMS
    if tuy_chon == OtpChannel.EMAIL and user.normalized_email:
        return OtpChannel.EMAIL

    if user.normalized_email and not user.is_email_verified:
        return OtpChannel.EMAIL
    if user.normalized_phone and not user.is_phone_verified and sms_available():
        return OtpChannel.SMS
    if user.normalized_email:
        return OtpChannel.EMAIL
    if user.normalized_phone:
        return OtpChannel.SMS
    raise OtpVerificationError(
        "Tài khoản chưa có Email hoặc Số điện thoại để nhận mã xác minh OTP.",
        code="OTP_MISSING_CONTACT",
    )


def _recent_otp_rows(user, seconds):
    tu_luc = timezone.now() - timezone.timedelta(seconds=seconds)
    return [mo_hinh.objects.filter(user=user, created_at__gt=tu_luc)
            for mo_hinh in (EmailOTP, OTPVerificationChallenge)]


def otp_ttl_text() -> str:
    return f"{settings.OTP_TTL_SECONDS // 60} phút"


def resend_wait_seconds(user: User) -> int:
    """Số giây còn phải chờ. Gửi nhiều lần thì chờ lâu dần, không khoá hẳn."""
    da_cap = [dau_thoi_gian for qs in _recent_otp_rows(user, 3600)
              for dau_thoi_gian in qs.values_list("created_at", flat=True)]
    if not da_cap:
        return 0
    bo_sung = max(0, len(da_cap) - settings.OTP_FREE_SENDS_PER_HOUR + 1)
    thoi_gian_cho = min(settings.OTP_RESEND_COOLDOWN_SECONDS * 2 ** min(bo_sung, 10),
                        max(settings.OTP_RESEND_COOLDOWN_MAX_SECONDS, settings.OTP_RESEND_COOLDOWN_SECONDS))
    return max(0, math.ceil(thoi_gian_cho - (timezone.now() - max(da_cap)).total_seconds()))


def _failure_budget_spent(user, additional=0):
    # Giữ mọi lần nhập sai ít nhất hết khung thời gian, kể cả sau khi đã xác minh.
    ds_dong_du_lieu = _recent_otp_rows(user, settings.OTP_FAILURE_WINDOW_SECONDS + settings.OTP_TTL_SECONDS)
    return additional + sum(qs.aggregate(n=Sum("attempts"))["n"] or 0 for qs in ds_dong_du_lieu) >= settings.OTP_FAILURE_LIMIT


def _check_issue_limits(user):
    thoi_gian_doi = resend_wait_seconds(user)
    if thoi_gian_doi:
        raise OtpVerificationError(f"Vui lòng chờ {thoi_gian_doi} giây rồi gửi lại mã.", "OTP_COOLDOWN")
    nguong = timezone.now() - timezone.timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS)
    if (EmailOTP.objects.filter(user=user, used_at__gt=nguong, attempts__gte=settings.OTP_MAX_ATTEMPTS).exists()
            or OTPVerificationChallenge.objects.filter(user=user, invalidated_at__gt=nguong, attempts__gte=F("max_attempts")).exists()):
        raise OtpVerificationError("Mã vừa bị khóa. Vui lòng chờ trước khi yêu cầu mã mới.", "OTP_COOLDOWN")
    if _failure_budget_spent(user):
        raise OtpVerificationError("Tạm dừng xác minh do nhập sai nhiều lần. Vui lòng thử lại sau.", "OTP_RATE_LIMIT")


def _fresh_code(user):
    """Sinh mã OTP 6 số bằng bộ sinh ngẫu nhiên an toàn, không trùng với mã nào của người này còn hiệu lực."""
    # Trong thời gian còn hiệu lực, hai thử thách khác nhau không được trùng mã số.
    email_gan_day, nhieu_muc_gan_day = _recent_otp_rows(user, settings.OTP_TTL_SECONDS)
    ma_bam_email = set(email_gan_day.values_list("code_hash", flat=True))
    ds_dich_den = list(nhieu_muc_gan_day.values_list("channel", "destination", "code_hash"))
    for _ in range(12):
        ma = f"{secrets.randbelow(1_000_000):06d}"
        if _otp_hash(user, ma) in ma_bam_email:
            continue
        if all(_hash_otp_code(user.pk, kenh, noi_den, ma) != ma_bam
               for kenh, noi_den, ma_bam in ds_dich_den):
            return ma
    raise OtpVerificationError("Chưa thể cấp mã. Vui lòng thử lại.", "OTP_DELIVERY_FAILED")


@transaction.atomic
def issue_otp_challenge(
    user: User,
    channel: str | None = None,
    request=None,
) -> tuple[OTPVerificationChallenge, str]:
    """
    Phát hành mã OTP 6 chữ số qua Email hoặc SMS:
    - Chỉ thay thế mã cũ khi provider xác nhận nhận mã mới.
    - Sinh mã 6 chữ số từ CSPRNG (`secrets.randbelow`), chỉ lưu HMAC-SHA256 vào DB.
    - Gửi qua Email (`send_mail`) hoặc SMS Gateway (`send_sms_otp`).
    """
    # Tuần tự hóa các lần gửi lại trên cùng tài khoản (kể cả khi chưa có mã cũ).
    user = User.objects.select_for_update().get(pk=user.pk)
    _check_issue_limits(user)
    kenh_da_chon = select_default_otp_channel(user, channel)
    dich_den = (
        user.normalized_email
        if kenh_da_chon == OtpChannel.EMAIL
        else user.normalized_phone
    )
    if not dich_den:
        raise OtpVerificationError(
            "Tài khoản chưa khai báo thông tin cho kênh nhận OTP đã chọn.",
            code="OTP_MISSING_CONTACT",
        )

    bay_gio = timezone.now()
    OTPVerificationChallenge.objects.filter(
        user=user,
        used_at__isnull=True,
        invalidated_at__isnull=True,
    ).update(invalidated_at=bay_gio)

    EmailOTP.objects.filter(user=user, used_at__isnull=True).update(used_at=bay_gio)
    ma_tho = _fresh_code(user)
    han_dung_giay = settings.OTP_TTL_SECONDS
    so_lan_thu_toi_da = int(getattr(settings, "OTP_MAX_ATTEMPTS", 5))
    ma_bam_otp = _hash_otp_code(user.pk, kenh_da_chon, dich_den, ma_tho)

    thu_thach = OTPVerificationChallenge.objects.create(
        user=user,
        channel=kenh_da_chon,
        destination=dich_den,
        code_hash=ma_bam_otp,
        max_attempts=so_lan_thu_toi_da,
        expires_at=bay_gio + timezone.timedelta(seconds=han_dung_giay),
    )

    try:
        if kenh_da_chon == OtpChannel.EMAIL:
            if getattr(settings, "KMG_EMAIL_MODE", "") == "public":
                from deployment.access_c.public_mail import send_account
                da_gui_toi = send_account(user, otp=ma_tho)
            else:
                da_gui_toi = send_mail(
                    subject="[KMG Club] Mã xác minh tài khoản",
                    message=(
                        f"Xin chào {user.public_name},\n\n"
                        f"Mã xác minh OTP tài khoản KMG Club của bạn là: {ma_tho}\n"
                        f"Mã có hiệu lực trong {otp_ttl_text()}. Tuyệt đối không chia sẻ mã này.\n\n"
                        "Lưu ý: Sau khi xác minh OTP, tài khoản mặc định ở chế độ Khách (Guest). "
                        "Các chức năng Thành viên nội bộ sẽ mở khi được Chủ nhiệm / Phó chủ nhiệm nâng role và phân Ban."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email or dich_den],
                    fail_silently=False,
                ) == 1
        else:
            da_gui_toi = send_sms_otp(user.phone or dich_den, ma_tho, user=user)
    except Exception as exc:
        # Không ghi payload/OTP hoặc nội dung lỗi provider có thể chứa bí mật.
        logger.warning("OTP delivery failed: channel=%s user=%s error=%s",
                       kenh_da_chon, user.pk, type(exc).__name__)
        da_gui_toi = False
    if not da_gui_toi:
        # atomic rollback giữ nguyên mã cũ và loại bỏ mã mới chưa gửi được.
        raise OtpVerificationError(
            "Hiện chưa gửi được mã xác minh. Vui lòng thử Gửi lại mã sau ít phút. "
            "Nếu bạn đã nhận mã trước đó, mã đó vẫn có hiệu lực đến khi hết hạn.",
            code="OTP_DELIVERY_FAILED",
        )

    ip = get_client_ip(request) if request is not None else ""
    AuditLog.write(
        user,
        f"Phát hành OTP ({kenh_da_chon})",
        mask_destination(kenh_da_chon, dich_den),
        ip_address=ip,
    )
    return thu_thach, ma_tho


def verify_otp_challenge(
    user: User,
    raw_code: str,
    channel: str | None = None,
) -> OTPVerificationChallenge:
    """
    Xác thực mã OTP 6 chữ số (an toàn chống race-condition & chống dò mã brute-force):
    - Lưu ý: Số lần thử sai (`attempts += 1`) được commit bền vững vào CSDL trước khi
      ném `OtpVerificationError` để kẻ tấn công không lợi dụng rollback né khoá 5 lần thử.
    - Xác minh thành công kích hoạt `AccountStatus.ACTIVE` và cập nhật `email_verified_at` /
      `phone_verified_at`, NHƯNG giữ nguyên `user.club_status == 'GUEST'` (mặc định là Khách).
    """
    ma_da_chuan_hoa = (raw_code or "").strip().replace(" ", "")
    if not ma_da_chuan_hoa.isascii() or not ma_da_chuan_hoa.isdecimal() or len(ma_da_chuan_hoa) != 6:
        raise OtpVerificationError(
            "Mã OTP phải gồm đúng 6 chữ số.",
            code="OTP_FORMAT_INVALID",
        )

    kenh_uu_tien_mau = (channel or "").strip().upper()
    loi_can_nem: OtpVerificationError | None = None
    thu_thach_da_xac_minh: OTPVerificationChallenge | None = None

    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=user.pk)
        qs = OTPVerificationChallenge.objects.select_for_update().filter(
            user=user,
            used_at__isnull=True,
            invalidated_at__isnull=True,
        )
        if kenh_uu_tien_mau in (OtpChannel.EMAIL, OtpChannel.SMS):
            qs = qs.filter(channel=kenh_uu_tien_mau)
        thu_thach = qs.order_by("-created_at", "-id").first()

        if thu_thach is None:
            loi_can_nem = OtpVerificationError(
                "Không có mã OTP nào đang chờ xác minh. Vui lòng bấm Gửi lại mã OTP.",
                code="OTP_NOT_FOUND",
            )
        else:
            bay_gio = timezone.now()
            noi_dang_mo = user.normalized_email if thu_thach.channel == OtpChannel.EMAIL else user.normalized_phone
            thoi_diem_het_han = min(thu_thach.expires_at, thu_thach.created_at + timezone.timedelta(seconds=settings.OTP_TTL_SECONDS))
            if thu_thach.destination != noi_dang_mo or thoi_diem_het_han <= bay_gio:
                thu_thach.invalidated_at = bay_gio
                thu_thach.save(update_fields=["invalidated_at"])
                loi_can_nem = OtpVerificationError(
                    "Mã OTP đã hết hạn. Vui lòng yêu cầu gửi lại mã mới.",
                    code="OTP_EXPIRED",
                )
            elif thu_thach.attempts >= thu_thach.max_attempts or _failure_budget_spent(user):
                thu_thach.invalidated_at = bay_gio
                thu_thach.save(update_fields=["invalidated_at"])
                loi_can_nem = OtpVerificationError(
                    "Mã OTP này đã bị vô hiệu hoá do nhập sai quá số lần cho phép.",
                    code="OTP_LOCKED",
                )
            else:
                ma_bam_mong_doi = _hash_otp_code(
                    user.pk,
                    thu_thach.channel,
                    thu_thach.destination,
                    ma_da_chuan_hoa,
                )
                if not hmac.compare_digest(thu_thach.code_hash, ma_bam_mong_doi):
                    thu_thach.attempts += 1
                    cot_cap_nhat = ["attempts"]
                    if thu_thach.attempts >= thu_thach.max_attempts or _failure_budget_spent(user, additional=1):
                        thu_thach.invalidated_at = bay_gio
                        cot_cap_nhat.append("invalidated_at")
                        thu_thach.save(update_fields=cot_cap_nhat)
                        loi_can_nem = OtpVerificationError(
                            f"Mã OTP không chính xác ({thu_thach.attempts}/{thu_thach.max_attempts}). "
                            f"Mã đã bị huỷ để bảo vệ tài khoản, vui lòng yêu cầu gửi mã mới.",
                            code="OTP_LOCKED",
                        )
                    else:
                        so_con_lai = thu_thach.max_attempts - thu_thach.attempts
                        thu_thach.save(update_fields=cot_cap_nhat)
                        loi_can_nem = OtpVerificationError(
                            f"Mã OTP không chính xác. Bạn còn {so_con_lai} lần thử.",
                            code="OTP_INVALID",
                        )
                else:
                    # Khớp mã OTP -> đánh dấu đã sử dụng & kích hoạt trạng thái tài khoản kỹ thuật
                    thu_thach.used_at = bay_gio
                    thu_thach.save(update_fields=["used_at"])

                    trang_thai_cu = user.account_status
                    cap_nhat_nguoi_dung = []
                    if thu_thach.channel == OtpChannel.EMAIL:
                        user.email_verified_at = bay_gio
                        cap_nhat_nguoi_dung.append("email_verified_at")
                    else:
                        user.phone_verified_at = bay_gio
                        cap_nhat_nguoi_dung.append("phone_verified_at")

                    if not user.is_locked and user.account_status != AccountStatus.ACTIVE:
                        user.account_status = AccountStatus.ACTIVE
                        cap_nhat_nguoi_dung.append("account_status")

                    user.save(update_fields=cap_nhat_nguoi_dung)

                    if trang_thai_cu != user.account_status:
                        AccountStatusHistory.objects.create(
                            user=user,
                            old_status=trang_thai_cu,
                            new_status=user.account_status,
                            changed_by=user,
                            reason=f"Xác minh OTP qua {thu_thach.get_channel_display()} thành công",
                        )
                    AuditLog.write(
                        user,
                        f"Xác minh OTP ({thu_thach.channel})",
                        mask_destination(thu_thach.channel, thu_thach.destination),
                        note=f"Tư cách hiện tại: {user.club_status}",
                    )
                    thu_thach_da_xac_minh = thu_thach

    if loi_can_nem is not None:
        raise loi_can_nem
    assert thu_thach_da_xac_minh is not None
    return thu_thach_da_xac_minh


def _describe_device(user_agent: str) -> str:
    """Đổi chuỗi User-Agent thành tên dễ đọc, ví dụ "Chrome trên Windows", để hiện trong danh sách thiết bị."""
    ua = (user_agent or "").lower()
    if not ua:
        return "Trình duyệt Web"
    ten_he_dieu_hanh = "Thiết bị"
    if "windows" in ua:
        ten_he_dieu_hanh = "Windows"
    elif "android" in ua:
        ten_he_dieu_hanh = "Android"
    elif "iphone" in ua or "ipad" in ua:
        ten_he_dieu_hanh = "iOS"
    elif "mac os" in ua or "macintosh" in ua:
        ten_he_dieu_hanh = "macOS"
    elif "linux" in ua:
        ten_he_dieu_hanh = "Linux"

    trinh_duyet = "Browser"
    if "edg/" in ua:
        trinh_duyet = "Edge"
    elif "chrome/" in ua and "edg/" not in ua:
        trinh_duyet = "Chrome"
    elif "firefox/" in ua:
        trinh_duyet = "Firefox"
    elif "safari/" in ua and "chrome/" not in ua:
        trinh_duyet = "Safari"
    return f"{trinh_duyet} trên {ten_he_dieu_hanh}"


def record_login_session(request, user: User) -> UserSession | None:
    """Ghi nhận hoặc cập nhật phiên đăng nhập theo thiết bị sau khi login."""
    if not request.session.session_key:
        request.session.save()
    khoa_phien = request.session.session_key
    if not khoa_phien:
        return None
    ua = (request.META.get("HTTP_USER_AGENT") or "")[:255]
    ip = get_client_ip(request)[:64]
    ten_thiet_bi = _describe_device(ua)
    doi_tuong_phien, moi_tao = UserSession.objects.update_or_create(
        user=user,
        session_key=khoa_phien,
        defaults={
            "device_label": ten_thiet_bi,
            "ip_address": ip,
            "user_agent": ua,
            "last_seen_at": timezone.now(),
            "revoked_at": None,
            "revoked_reason": "",
        },
    )
    return doi_tuong_phien


@transaction.atomic
def revoke_user_session(
    actor: User,
    session_obj: UserSession,
    reason: str = "Người dùng đăng xuất từ xa",
) -> None:
    """Thu hồi một phiên thiết bị cụ thể và xóa luôn bản ghi Django Session nếu có."""
    if session_obj.revoked_at is None:
        session_obj.revoked_at = timezone.now()
        session_obj.revoked_reason = reason[:160]
        session_obj.save(update_fields=["revoked_at", "revoked_reason"])
    Session.objects.filter(session_key=session_obj.session_key).delete()
    AuditLog.write(
        actor,
        "Thu hồi phiên thiết bị",
        session_obj.user.username,
        note=f"{session_obj.device_label} ({reason})",
    )


@transaction.atomic
def revoke_all_other_sessions(actor: User, current_session_key: str) -> int:
    """Đăng xuất mọi thiết bị khác trừ thiết bị hiện tại."""
    qs = UserSession.objects.filter(user=actor, revoked_at__isnull=True).exclude(
        session_key=current_session_key or ""
    )
    ds_khoa = list(qs.values_list("session_key", flat=True))
    so_luong = qs.update(
        revoked_at=timezone.now(),
        revoked_reason="Đăng xuất các thiết bị khác",
    )
    if ds_khoa:
        Session.objects.filter(session_key__in=ds_khoa).delete()
    if so_luong:
        AuditLog.write(actor, "Thu hồi mọi phiên khác", actor.username, f"{so_luong} thiết bị")
    return so_luong


@transaction.atomic
def issue_email_verification(user: User, request=None) -> str | None:
    """Phát hành mã xác minh email 1 lần qua liên kết (hiệu lực 24h) và gửi email."""
    if not user.email:
        return None
    token_tho = secrets.token_urlsafe(32)
    ma_bam_token = hashlib.sha256(token_tho.encode("utf-8")).hexdigest()
    EmailVerificationToken.objects.create(
        user=user,
        email=user.email.strip().lower(),
        token_hash=ma_bam_token,
        expires_at=timezone.now() + timezone.timedelta(hours=EMAIL_VERIFY_TTL_HOURS),
    )
    duong_dan = reverse("accounts:verify_email", args=[token_tho])
    dia_chi_xac_thuc = (
        request.build_absolute_uri(duong_dan)
        if request is not None
        else f"{settings.SITE_URL}{duong_dan}"
    )
    send_mail(
        subject="[KMG Club] Xác minh địa chỉ email tài khoản",
        message=(
            f"Xin chào {user.public_name},\n\n"
            f"Vui lòng nhấn vào liên kết sau để xác minh email tài khoản KMG của bạn "
            f"(hiệu lực trong {EMAIL_VERIFY_TTL_HOURS} giờ):\n{dia_chi_xac_thuc}\n\n"
            f"Nếu bạn không thực hiện đăng ký này, vui lòng bỏ qua email."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return token_tho


@transaction.atomic
def confirm_email_verification(raw_token: str) -> User | None:
    """Xác thực token email; nếu hợp lệ thì kích hoạt `AccountStatus.ACTIVE`."""
    if not raw_token:
        return None
    ma_bam_token = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    doi_tuong_token = (
        EmailVerificationToken.objects.select_for_update()
        .select_related("user")
        .filter(token_hash=ma_bam_token)
        .first()
    )
    if (doi_tuong_token is None or not doi_tuong_token.is_usable
            or doi_tuong_token.email.casefold() != doi_tuong_token.user.email.strip().casefold()):
        return None
    bay_gio = timezone.now()
    doi_tuong_token.used_at = bay_gio
    doi_tuong_token.save(update_fields=["used_at"])

    nguoi_dung = doi_tuong_token.user
    trang_thai_cu = nguoi_dung.account_status
    nguoi_dung.email_verified_at = bay_gio
    if not nguoi_dung.is_locked:
        nguoi_dung.account_status = AccountStatus.ACTIVE
    nguoi_dung.save(update_fields=["email_verified_at", "account_status"])

    AccountStatusHistory.objects.create(
        user=nguoi_dung,
        old_status=trang_thai_cu,
        new_status=nguoi_dung.account_status,
        changed_by=nguoi_dung,
        reason="Xác minh email thành công",
    )
    AuditLog.write(nguoi_dung, "Xác minh email", nguoi_dung.email)
    return nguoi_dung


@transaction.atomic
def set_account_lock_state(
    actor: User,
    target: User,
    locked: bool,
    reason: str = "",
) -> User:
    """Khóa hoặc mở khóa tài khoản kỹ thuật, thu hồi phiên và ghi lịch sử bất biến."""
    if actor.pk == target.pk:
        raise ValueError("Không thể tự khoá hoặc mở khoá tài khoản của chính mình.")
    trang_thai_cu = target.account_status
    target.is_locked = locked
    target.save(update_fields=["is_locked"])
    AccountStatusHistory.objects.create(
        user=target,
        old_status=trang_thai_cu,
        new_status=target.account_status,
        changed_by=actor,
        reason=reason or ("Khoá tài khoản" if locked else "Mở khoá tài khoản"),
    )
    if locked:
        phien_dang_mo = UserSession.objects.filter(user=target, revoked_at__isnull=True)
        ds_khoa = list(phien_dang_mo.values_list("session_key", flat=True))
        phien_dang_mo.update(
            revoked_at=timezone.now(),
            revoked_reason=reason or "Tài khoản bị khoá",
        )
        if ds_khoa:
            Session.objects.filter(session_key__in=ds_khoa).delete()
    AuditLog.write(
        actor,
        "Khoá tài khoản" if locked else "Mở khoá tài khoản",
        target,
        note=reason,
    )
    return target


def resolve_post_login_url(user: User) -> str:
    """
    Bộ điều hướng thông minh sau đăng nhập (Smart Post-Login Router — Master Prompt 3.1 & 6.1):

    1. Thành viên CLB bị tạm khóa (`SUSPENDED`) -> Cổng thông tin hạn chế `/taikhoan/trang-thai/`.
    2. Cố vấn (`ADVISOR` thuần túy, không giữ chức điều hành) -> Dashboard Giám sát `/workspace/giam-sat/`.
    3. Thành viên CLB đã được nâng role VÀ phân Ban (`has_active_club_access`) hoặc Cán bộ đương nhiệm
       (`CHAIRMAN`, `VICE_CHAIRMAN`, `DEPT_HEAD`, `DEPUTY_HEAD`) -> Không gian nội bộ `/workspace/`.
    4. Admin Server thuần túy (`is_server_admin`) -> Bảng Quản trị Tài khoản & Lãnh đạo `/taikhoan/quanly/`.
    5. Khách (`GUEST`) mới đăng ký (kể cả đã xác minh OTP) -> Hệ thống Sự kiện & Đặt vé `/sukien/`.
    """
    if not user or not user.is_authenticated:
        return reverse("events:list")

    cm = user.club_membership_record
    if cm and cm.status == "SUSPENDED":
        return reverse("accounts:membership_status")

    ma_chuc_danh_hieu_luc = user.effective_position_codes

    vai_tro_dieu_hanh_hoac_ban = {
        "CHAIRMAN",
        "VICE_CHAIRMAN",
        "DEPT_HEAD",
        "DEPUTY_HEAD",
        "CORE_MEMBER",
    }
    if "ADVISOR" in ma_chuc_danh_hieu_luc and not (
        ma_chuc_danh_hieu_luc & vai_tro_dieu_hanh_hoac_ban
    ):
        return reverse("organization:advisor_overview")

    if (ma_chuc_danh_hieu_luc & vai_tro_dieu_hanh_hoac_ban) or (
        cm and cm.status == "ACTIVE" and not user.is_server_admin and user.has_active_club_access
    ) or (
        cm and cm.status == "ACTIVE" and user.is_server_admin
    ):
        return reverse("organization:workspace_home")

    if user.is_server_admin:
        return reverse("accounts:user_list")

    try:
        from django.shortcuts import resolve_url
        return resolve_url(settings.LOGIN_REDIRECT_URL)
    except Exception:
        return reverse("events:list")


# ---------------------------------------------------------------------------
# Tương thích ngược: OTP xác minh Email tài khoản Khách (Sprint 7)
# ---------------------------------------------------------------------------
class OTPError(Exception):
    """Lỗi nghiệp vụ khi gửi / kiểm tra mã. View hiện nguyên văn cho user."""


def _otp_hash(user, code):
    from django.utils.crypto import salted_hmac
    return salted_hmac("accounts.verify_email.v2", f"{user.pk}:{user.normalized_email}:{code}", algorithm="sha256").hexdigest()


@transaction.atomic
def send_email_otp(user: User, *, resend=False):
    """Cấp và gửi mã xác minh qua email.
    Khóa dòng người dùng, kiểm tra giới hạn số lần gửi, hủy mọi mã cũ rồi mới tạo mã mới.
    Cơ sở dữ liệu chỉ lưu bản băm. Dịch vụ thư không nhận thư thì báo lỗi, không coi như đã gửi.
    """
    from notifications.services import send_templated_email
    user = User.objects.select_for_update().get(pk=user.pk)
    if not user.email:
        raise OTPError("Tài khoản chưa có email để nhận mã.")
    if user.email_verified_at:
        raise OTPError("Email của bạn đã được xác minh.")
    try:
        _check_issue_limits(user)
    except OtpVerificationError as exc:
        raise OTPError(str(exc)) from exc

    try:
        ma = _fresh_code(user)
    except OtpVerificationError as exc:
        raise OTPError(str(exc)) from exc
    bay_gio = timezone.now()
    OTPVerificationChallenge.objects.filter(user=user, used_at__isnull=True, invalidated_at__isnull=True).update(invalidated_at=bay_gio)
    EmailOTP.objects.filter(user=user, used_at__isnull=True).update(used_at=bay_gio)
    otp = EmailOTP.objects.create(user=user, code_hash=_otp_hash(user, ma))

    tieu_de = "Mã xác minh email"
    try:
        if getattr(settings, "KMG_EMAIL_MODE", "") == "public":
            from deployment.access_c.public_mail import send_account
            da_nhan = send_account(user, otp=ma)
        else:
            da_nhan = send_templated_email("registration_otp", {
                "user": user, "code": ma, "ttl": otp_ttl_text(), "resend": resend, "site_url": settings.SITE_URL, "title": tieu_de,
                "message": f"Mã xác minh của bạn là {ma}. Mã có hiệu lực trong {otp_ttl_text()}.",
                "details": [("Mã xác minh", ma)],
                "note": "Không chia sẻ mã này cho bất kỳ ai, kể cả người xưng là BTC. "
                        "Nếu bạn không tạo tài khoản KMG Club, hãy bỏ qua email này.",
            }, [user.email])
        if da_nhan != 1:
            raise OSError("provider did not accept the message")
    except Exception:
        logger.warning("Gửi mã OTP cho user %s thất bại", user.pk)
        raise OTPError("Không gửi được email lúc này. Vui lòng thử lại sau ít phút.")
    return otp


def verify_email_otp(user: User, code: str) -> None:
    code = (code or "").strip().replace(" ", "")
    if not code:
        raise OTPError("Vui lòng nhập mã xác minh 6 số.")
    if len(code) != 6 or not code.isascii() or not code.isdecimal():
        raise OTPError("Mã xác minh phải gồm đúng 6 chữ số.")
    thong_bao_loi = _check_legacy_email_otp(user, code)
    if thong_bao_loi:
        raise OTPError(thong_bao_loi)


@transaction.atomic
def _check_legacy_email_otp(user: User, code: str) -> str:
    """Kiểm tra mã OTP email. Trả về chuỗi rỗng khi đúng, ngược lại trả về câu báo lỗi cho người dùng.
    Mỗi lần sai bị trừ một lượt, hết lượt thì hủy mã. So sánh bằng compare_digest để không lộ thông tin qua thời gian xử lý.
    """
    user = User.objects.select_for_update().get(pk=user.pk)
    otp = (EmailOTP.objects.select_for_update()
           .filter(user=user, used_at__isnull=True).first())
    if otp is None or otp.is_expired:
        return "Mã đã hết hạn hoặc chưa được gửi. Bấm \"Gửi mã\" để nhận mã mới."
    if _failure_budget_spent(user):
        return "Tạm dừng xác minh do nhập sai nhiều lần. Vui lòng thử lại sau."
    if not (len(code) == 6 and code.isdigit()
            and hmac.compare_digest(otp.code_hash, _otp_hash(user, code))):
        otp.attempts += 1
        so_lan_toi_da = getattr(settings, "OTP_MAX_ATTEMPTS", 5)
        con_lai = so_lan_toi_da - otp.attempts
        if _failure_budget_spent(user, additional=1):
            con_lai = 0
        if con_lai <= 0:
            otp.used_at = timezone.now()
        otp.save(update_fields=["attempts", "used_at"])
        if con_lai <= 0:
            return "Nhập sai quá nhiều lần. Mã đã bị huỷ, vui lòng gửi mã mới."
        return f"Mã không đúng. Bạn còn {con_lai} lần thử."

    bay_gio = timezone.now()
    otp.used_at = bay_gio
    otp.save(update_fields=["used_at"])
    user.email_verified_at = bay_gio
    if user.account_status == AccountStatus.UNVERIFIED and not user.is_locked:
        user.account_status = AccountStatus.ACTIVE
    user.save(update_fields=["email_verified_at", "account_status"])
    AuditLog.write(user, "Xác minh email", mask_destination(OtpChannel.EMAIL, user.email))
    return ""
