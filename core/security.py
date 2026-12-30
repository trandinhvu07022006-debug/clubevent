"""
Các tiện ích bảo mật dùng chung toàn hệ thống:
- SEC-02: Chống CSV Formula Injection (Excel / LibreOffice Calc / Google Sheets).
- SEC-06: Giới hạn tần suất (Rate Limiting) dựa trên Cache + IP + Định danh,
  chống vượt rào bằng cách bỏ cookie `sessionid`.
"""
from __future__ import annotations

from decimal import Decimal
import hashlib
import logging
import threading
import time
import uuid
from typing import Iterable

from django.conf import settings
from django.core.cache import cache, caches
from django.core.cache.backends.locmem import LocMemCache
from django.core.cache.backends.redis import RedisCache

logger = logging.getLogger(__name__)
_rate_locks = [threading.RLock() for _ in range(64)]
# Lua thực hiện trọn cửa sổ trượt trong một thao tác Redis nguyên tử, dùng
# đồng hồ Redis để không lệch thời gian giữa các Gunicorn worker/máy chủ.
_RATE_SCRIPT = """
local clock = redis.call('TIME')
local now = tonumber(clock[1]) + tonumber(clock[2]) / 1000000
local window = tonumber(ARGV[1])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - window)
local count = redis.call('ZCARD', KEYS[1])
local limit = tonumber(ARGV[2])
if limit >= 0 and count >= limit then return 1 end
if ARGV[3] == '1' then
    redis.call('ZADD', KEYS[1], now, ARGV[4])
    redis.call('EXPIRE', KEYS[1], window)
end
return 0
"""

# Các ký tự mở đầu công thức nguy hiểm trên phần mềm bảng tính
_DANGEROUS_CSV_PREFIXES = ("=", "+", "-", "@")
_DANGEROUS_CSV_CONTROL = ("\t", "\r", "\n")


def safe_csv_cell(value):
    """
    Làm sạch một ô trước khi ghi ra file CSV (SEC-02).

    - Giữ nguyên kiểu số (`int`, `float`, `Decimal`) để Excel vẫn cộng/trừ được
      (kể cả số âm như chênh lệch ngân sách `-100000`).
    - Với chuỗi ký tự do người dùng nhập: nếu bắt đầu bằng `=`, `+`, `-`, `@`
      (kể cả có khoảng trắng dẫn đầu) hoặc ký tự điều khiển tab/CR/LF thì thêm
      dấu nháy đơn `'` ở đầu để vô hiệu hóa thực thi công thức.
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Có" if value else "Không"
    if isinstance(value, (int, float, Decimal)):
        return value
    van_ban_thuan = str(value)
    if not van_ban_thuan:
        return ""
    da_cat = van_ban_thuan.lstrip(" ")
    if van_ban_thuan[0] in _DANGEROUS_CSV_CONTROL or (
        da_cat and da_cat[0] in _DANGEROUS_CSV_PREFIXES
    ):
        return f"'{van_ban_thuan}"
    return van_ban_thuan


def safe_csv_row(values: Iterable) -> list:
    """Làm sạch toàn bộ một dòng dữ liệu trước khi truyền vào `csv.writer.writerow`."""
    return [safe_csv_cell(v) for v in values]


def get_client_ip(request) -> str:
    """
    Trích xuất địa chỉ IP máy khách một cách an toàn.

    Chỉ tin header `X-Forwarded-For` khi đứng sau Reverse Proxy tin cậy
    (`TRUST_X_FORWARDED_FOR=True`), tránh kẻ tấn công tự giả mạo header để né
    rate-limit.
    """
    if getattr(settings, "TRUST_X_FORWARDED_FOR", False):
        xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if xff:
            return xff.split(",")[0].strip()
    return (request.META.get("REMOTE_ADDR") or "unknown").strip()


def _rate_cache_key(scope: str, ip: str, identifier: str = "") -> str:
    tho = f"{scope}|{ip}|{(identifier or '').strip().lower()}"
    ma_bam = hashlib.sha256(tho.encode("utf-8")).hexdigest()[:32]
    return f"kmg_rl:{scope}:{ma_bam}"


def _active_timestamps(key: str, window_seconds: int, now: float | None = None) -> list[float]:
    now = time.time() if now is None else now
    ds_dau_thoi_gian = cache.get(key) or []
    return [t for t in ds_dau_thoi_gian if now - t < window_seconds]


def _rate_event(key: str, window_seconds: int, limit: int, record: bool) -> bool:
    """Đếm số lần thực hiện trong khoảng thời gian và trả về True khi đã vượt giới hạn.
    Trên Redis, việc đếm và ghi chạy trong một đoạn mã Lua nên nhiều tiến trình không vượt rào được.
    Bộ nhớ trong tiến trình chỉ dùng cho máy phát triển và kiểm thử.
    """
    if window_seconds <= 0:
        raise ValueError("window_seconds phải lớn hơn 0")
    backend = caches["default"]
    if isinstance(backend, RedisCache):
        # Adapter dành cho backend Redis tích hợp Django 5.2; tách namespace
        # khỏi danh sách timestamp cũ để nâng cấp không gây WRONGTYPE.
        khoa_redis = backend.make_and_validate_key(f"rl-v2:{key}")
        trinh_khach = backend._cache.get_client(khoa_redis, write=True)
        return bool(trinh_khach.eval(
            _RATE_SCRIPT, 1, khoa_redis, window_seconds, limit,
            "1" if record else "0", uuid.uuid4().hex,
        ))
    if not isinstance(backend, LocMemCache):
        raise RuntimeError("Rate limit yêu cầu Redis hoặc LocMemCache dành cho dev/test")
    # LocMem chỉ dùng dev/test; khóa bao cả đọc–sửa–ghi giữa các thread.
    khoa_ghi = _rate_locks[int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % len(_rate_locks)]
    with khoa_ghi:
        bay_gio = time.time()
        ds_dau_thoi_gian = _active_timestamps(key, window_seconds, now=bay_gio)
        if limit >= 0 and len(ds_dau_thoi_gian) >= limit:
            return True
        if record:
            ds_dau_thoi_gian.append(bay_gio)
            cache.set(key, ds_dau_thoi_gian, timeout=window_seconds)
        return False


def is_rate_limited(
    request,
    scope: str,
    limit: int,
    window_seconds: int,
    identifier: str = "",
    record: bool = True,
    per_ip: bool = True,
) -> bool:
    """
    Kiểm tra (và ghi nhận nếu chưa vượt ngưỡng) giới hạn tần suất theo IP + scope (SEC-06).

    Trả về `True` nếu đã chạm/vượt ngưỡng `limit` trong `window_seconds`.
    `per_ip=False` thì đếm chung cho mọi IP (ví dụ theo tài khoản).
    """
    ip = get_client_ip(request) if per_ip else "*"
    khoa = _rate_cache_key(scope, ip, identifier)
    try:
        return _rate_event(khoa, window_seconds, limit, record)
    except Exception as exc:
        # Không mở cửa bỏ qua chống spam khi Redis mất kết nối, không log URL/secret.
        logger.warning("Rate limit unavailable: %s", type(exc).__name__)
        return True


def reset_global_rate_limit(scope: str, identifier: str) -> None:
    """Xoá bộ đếm đã tạo bằng `is_rate_limited(..., per_ip=False)`."""
    khoa = _rate_cache_key(scope, "*", identifier)
    try:
        backend = caches["default"]
        if isinstance(backend, RedisCache):
            khoa_redis = backend.make_and_validate_key(f"rl-v2:{khoa}")
            backend._cache.get_client(khoa_redis, write=True).delete(khoa_redis)
        else:
            cache.delete(khoa)
    except Exception as exc:
        # Không xoá được thì bộ đếm tự hết hạn, không làm hỏng việc đăng nhập
        logger.warning("Rate reset unavailable: %s", type(exc).__name__)


def refund_rate_event(request, scope: str) -> None:
    """Trả lại lượt gần nhất của địa chỉ này, dùng khi lượt đã ghi hoá ra là hợp lệ."""
    khoa = _rate_cache_key(scope, get_client_ip(request))
    try:
        backend = caches["default"]
        if isinstance(backend, RedisCache):
            khoa_redis = backend.make_and_validate_key(f"rl-v2:{khoa}")
            backend._cache.get_client(khoa_redis, write=True).zpopmax(khoa_redis)
        elif ds_dau_thoi_gian := cache.get(khoa):
            cache.set(khoa, ds_dau_thoi_gian[:-1])
    except Exception as exc:
        logger.warning("Rate refund unavailable: %s", type(exc).__name__)


def record_rate_event(
    request,
    scope: str,
    window_seconds: int,
    identifier: str = "",
) -> None:
    """Chỉ ghi nhận 1 lượt tiêu thụ hạn mức (dùng cho ngân sách AI sau khi gọi thành công)."""
    ip = get_client_ip(request)
    khoa = _rate_cache_key(scope, ip, identifier)
    try:
        _rate_event(khoa, window_seconds, limit=-1, record=True)
    except Exception as exc:
        logger.warning("Rate event unavailable: %s", type(exc).__name__)
