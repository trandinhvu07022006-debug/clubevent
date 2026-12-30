"""
Cổng gửi tin nhắn SMS OTP đa chế độ (`console` / `webhook`) cho KMG Club Platform.

- Ở môi trường phát triển & kiểm thử tự động (`SMS_PROVIDER=console`):
  Ghi nội dung SMS ra log console và lưu vào `SMS_OUTBOX` (tương tự `django.core.mail.outbox`,
  tự động xoá sạch trước mỗi test method qua `KMGTestRunner`).
- Ở môi trường triển khai thật (`SMS_PROVIDER=webhook`):
  Gửi HTTP POST JSON có xác thực `Bearer <SMS_API_KEY>` và `timeout` chặt chẽ tới
  SMS Gateway (SpeedSMS / eSMS / Twilio / Webhook nội bộ).
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.utils import timezone

from .models import normalize_phone_number

logger = logging.getLogger(__name__)

# Hộp thư SMS phục vụ kiểm thử tự động & chẩn đoán ở chế độ console
SMS_OUTBOX: list[dict] = []


def sms_available() -> bool:
    """
    Có dịch vụ thật để gửi tin nhắn hay không.

    Chế độ console chỉ ghi vào bộ nhớ nên người dùng không bao giờ nhận được mã; không mời họ chọn kênh này.
    """
    if getattr(settings, "SMS_ALLOW_CONSOLE", False):
        return True
    return (getattr(settings, "SMS_PROVIDER", "console").lower() == "webhook"
            and bool(getattr(settings, "SMS_WEBHOOK_URL", "").strip()))


def clear_sms_outbox() -> None:
    """Làm sạch bộ nhớ SMS Outbox trước mỗi ca kiểm thử độc lập."""
    SMS_OUTBOX.clear()


def send_sms_otp(phone: str, code: str, user=None) -> bool:
    """
    Gửi mã OTP 6 chữ số tới số điện thoại của người dùng.
    Trả về `True` nếu đã chuyển giao thành công cho provider cấu hình.
    """
    so_da_chuan_hoa = normalize_phone_number(phone) or (phone or "").strip()
    if not so_da_chuan_hoa:
        return False

    ma_nguoi_gui = getattr(settings, "SMS_SENDER_ID", "KMG-CLUB")
    nha_cung_cap = getattr(settings, "SMS_PROVIDER", "console").lower()
    tin_nhan = (
        f"[{ma_nguoi_gui}] Ma xac minh OTP tai khoan KMG cua ban la {code} "
        f"(hieu luc {settings.OTP_TTL_SECONDS // 60} phut). Tuyet doi khong chia se ma nay cho bat ky ai."
    )

    ban_ghi = {
        "to": so_da_chuan_hoa,
        "raw_phone": phone,
        "sender": ma_nguoi_gui,
        "code": code,
        "message": tin_nhan,
        "provider": nha_cung_cap,
        "user_id": getattr(user, "pk", None),
        "sent_at": timezone.now().isoformat(),
    }

    if nha_cung_cap == "webhook":
        dia_chi_webhook = getattr(settings, "SMS_WEBHOOK_URL", "").strip()
        api_key = getattr(settings, "SMS_API_KEY", "").strip()
        so_giay_cho = int(getattr(settings, "SMS_TIMEOUT_SECONDS", 8))
        if not dia_chi_webhook:
            logger.warning("SMS_PROVIDER=webhook nhưng chưa cấu hình SMS_WEBHOOK_URL.")
            return False
        du_lieu_gui = json.dumps(
            {
                "to": so_da_chuan_hoa,
                "sender": ma_nguoi_gui,
                "message": tin_nhan,
                "otp": code,
            }
        ).encode("utf-8")
        ds_dong_dau = {
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        }
        if api_key:
            ds_dong_dau["Authorization"] = f"Bearer {api_key}"
        yeu_cau = urllib.request.Request(
            dia_chi_webhook, data=du_lieu_gui, headers=ds_dong_dau, method="POST"
        )
        try:
            with urllib.request.urlopen(yeu_cau, timeout=so_giay_cho) as phan_hoi_ngan:
                return 200 <= getattr(phan_hoi_ngan, "status", 200) < 300
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.warning("Gửi SMS OTP qua webhook thất bại: %s", type(exc).__name__)
            return False

    if nha_cung_cap != "console":
        logger.warning("SMS provider không được hỗ trợ; từ chối gửi OTP.")
        return False

    # Chế độ console / sandbox chỉ được chọn tường minh.
    SMS_OUTBOX.append(ban_ghi)
    if len(SMS_OUTBOX) > 200:
        del SMS_OUTBOX[:-200]
    logger.info("Sandbox OTP accepted via SMS")
    return True
