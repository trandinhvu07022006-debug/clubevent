"""Cấu hình kiểm thử cách ly: không đọc .env hay ghi vào kho tệp đang sử dụng.

Mặc định dùng SQLite tạm. CI dùng KMG_TEST_DB_ENGINE=mysql và các biến
KMG_TEST_DB_* trỏ tới MySQL dành riêng cho kiểm thử.
"""
import atexit
import logging
import os
import tempfile
from pathlib import Path

# Trên máy của CLB, tệp tạm khi kiểm thử cũng nằm ở ổ chứa mã nguồn (D:\KMG\tmp), không rơi vào ổ C.
_drive_tmp = Path(Path(__file__).resolve().anchor, "KMG", "tmp")
if os.name == "nt" and _drive_tmp.is_dir():
    tempfile.tempdir = os.environ["TEMP"] = os.environ["TMP"] = str(_drive_tmp)
_test_storage = tempfile.TemporaryDirectory(prefix="kmg-tests-", ignore_cleanup_errors=True)
# Chạy trước bước tự xóa ở trên: Windows không cho xóa thư mục khi tệp nhật ký còn mở.
atexit.register(logging.shutdown)
_test_root = Path(_test_storage.name)

# Đặt trước khi import settings để không đọc cấu hình hoặc tạo thư mục thật.
os.environ.update({
    "KMG_ENV_FILE": "",
    "DEBUG": "True",
    "SECRET_KEY": "test-only-secret-key-not-for-production-01234567890123456789",
    "CERT_SIGNING_KEY": "test-only-certificate-key",
    "CHAT_MASTER_KEK": "test-only-chat-key",
    "DATABASE_URL": "",
    "CACHE_URL": "",
    "DB_ENGINE": os.environ.get("KMG_TEST_DB_ENGINE", "sqlite"),
    "DB_NAME": os.environ.get("KMG_TEST_DB_NAME", "kmg_ci"),
    "DB_HOST": os.environ.get("KMG_TEST_DB_HOST", "127.0.0.1"),
    "DB_PORT": os.environ.get("KMG_TEST_DB_PORT", "3306"),
    "DB_USER": os.environ.get("KMG_TEST_DB_USER", "root"),
    "DB_PASSWORD": os.environ.get("KMG_TEST_DB_PASSWORD", ""),
    "MEDIA_ROOT": str(_test_root / "media"),
    "PRIVATE_VAULT_ROOT": str(_test_root / "private_vault"),
    "LOG_ROOT": str(_test_root / "logs"),
    "USE_HTTPS": "False",
    "TRUST_PROXY_HEADERS": "False",
    "TRUST_X_FORWARDED_FOR": "False",
})

from .settings import *  # noqa: E402,F401,F403

ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
MEDIA_ROOT = _test_root / "media"
PRIVATE_VAULT_ROOT = _test_root / "private_vault"
STATIC_ROOT = _test_root / "staticfiles"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
SMS_PROVIDER = "console"
SMS_ALLOW_CONSOLE = True
AI_PROVIDER = "mock"
AI_API_KEY = ""
SMS_API_KEY = ""
SMS_WEBHOOK_URL = ""
ALLOW_DEMO_SEED = True
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
_test_redis_url = os.environ.get("KMG_TEST_REDIS_URL", "")
if _test_redis_url:
    from urllib.parse import urlsplit as _urlsplit

    from django.core.exceptions import ImproperlyConfigured as _ImproperlyConfigured

    _test_redis_endpoint = _urlsplit(_test_redis_url)
    if (
        (_test_redis_endpoint.scheme, _test_redis_endpoint.hostname, _test_redis_endpoint.path) != ("redis", "127.0.0.1", "/1")
        or _test_redis_endpoint.query or _test_redis_endpoint.fragment
    ):
        raise _ImproperlyConfigured("KMG_TEST_REDIS_URL requires loopback Redis database 1")
    CACHES = {"default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": _test_redis_url,
        "KEY_PREFIX": "kmg-test",
        "OPTIONS": {"socket_timeout": 5, "socket_connect_timeout": 5},
    }}
if DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3":
    DATABASES["default"]["NAME"] = _test_root / "base.sqlite3"
    DATABASES["default"]["TEST"] = {"NAME": _test_root / "test.sqlite3"}
    MUSIC_COACH_RESEARCH_TEST_ROOT = _test_root
else:
    DATABASES["default"]["TEST"] = {
        "NAME": os.environ.get("KMG_TEST_DB_TEST_NAME", "test_kmg_ci"),
        "CHARSET": "utf8mb4",
    }
    MUSIC_COACH_RESEARCH_TEST_MYSQL_NAMES = (
        DATABASES["default"]["NAME"], DATABASES["default"]["TEST"]["NAME"],
    )
