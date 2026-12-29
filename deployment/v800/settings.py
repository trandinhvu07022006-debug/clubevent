"""Cấu hình của bản trình diễn V8. Mọi giá trị do `deployment.v800.demo` cung cấp."""
import os

from .runtime import HOME, MARKER, MYSQL, active, read

if os.environ.get("KMG_V800_MARKER") != MARKER or os.environ.get("DB_PORT") != str(MYSQL):
    raise RuntimeError("Hãy mở bản trình diễn bằng START_KMG_DEMO")

from config.settings import *  # noqa: E402,F403

_mail = read("mail.json") if (HOME / "mail.json").exists() else None
STATIC_ROOT = HOME / "static"
ROOT_URLCONF = "deployment.v800.urls"
SESSION_COOKIE_NAME = "kmgv800_session"
CSRF_COOKIE_NAME = "kmgv800_csrf"
CACHES["default"]["KEY_PREFIX"] = os.environ["DB_NAME"]  # noqa: F405
if _mail:
    # Chủ dự án tự đặt tệp này khi muốn gửi OTP thật tới hộp thư của mình.
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS = _mail["host"], int(_mail["port"]), True
    EMAIL_HOST_USER, EMAIL_HOST_PASSWORD = _mail["user"], _mail["password"]
    DEFAULT_FROM_EMAIL = _mail.get("sender") or _mail["user"]
else:
    EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    EMAIL_FILE_PATH = HOME / (os.environ.get("KMG_V800_STORAGE") or active()["storage"]) / "mail"
SMS_PROVIDER = "console"
SMS_API_KEY = SMS_WEBHOOK_URL = ""
