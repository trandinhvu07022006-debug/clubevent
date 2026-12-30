"""Cấu hình kiểm thử V7.3.3 chỉ trong máy, dùng lược đồ MySQL dữ liệu mẫu đã xác minh."""
from django.core.exceptions import ImproperlyConfigured

from .settings_v732_mysql_staging import *  # noqa: F401,F403
from .settings_v732_mysql_staging import _profile, _schema, _storage

if _profile != "qa":
    raise ImproperlyConfigured("Synthetic QA required")
STATIC_ROOT = _storage / "static-v733"
STATIC_ROOT.mkdir(exist_ok=True)
SESSION_COOKIE_NAME = "kmg733qa"
CSRF_COOKIE_NAME = "kmg733csrf"
SITE_URL = "http://127.0.0.1:19833"
CSRF_TRUSTED_ORIGINS = [SITE_URL]
CACHES["default"]["KEY_PREFIX"] = "kmg733_" + _schema  # noqa: F405
