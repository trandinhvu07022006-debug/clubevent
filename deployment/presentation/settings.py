"""Cấu hình chỉ dùng khi trình diễn. Tệp khởi động cung cấp mọi thông tin đăng nhập."""
import os
import re
from pathlib import Path

if not (os.environ.get("KMG_ENV_FILE") == "" and os.environ.get("DB_PORT") == "18951"
        and os.environ.get("DB_HOST") == "127.0.0.1" and os.environ.get("USE_HTTPS") == "1"
        and re.fullmatch(r"kmg_present_[0-9a-f]{12}", os.environ.get("DB_NAME",""))):
    raise RuntimeError("Dedicated presentation instance required")

from config.settings import *  # noqa: F403,E402

STATIC_ROOT = Path(os.environ["LOCALAPPDATA"]) / "KMG/presentation-v7351/static"
STATIC_URL = "/static/"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
ROOT_URLCONF = "deployment.presentation.urls"
SESSION_COOKIE_NAME = "kmgpresent_session"
CSRF_COOKIE_NAME = "kmgpresent_csrf"
CACHES["default"]["KEY_PREFIX"] = os.environ["DB_NAME"]  # noqa: F405
MIDDLEWARE.insert(1,"deployment.presentation.views.scope")  # noqa: F405

# Hộp thư của bản trình diễn chỉ đọc; liên kết trên đầu trang mở hộp thư thường.
TEMPLATES[0]["DIRS"] = [Path(__file__).parent / "templates", *TEMPLATES[0]["DIRS"]]  # noqa: F405
