from .environment import HOME, QA, configure

_identity = configure()
from config.settings import *  # noqa: E402,F403

ROOT_URLCONF = "deployment.full_demo.urls"
STATIC_ROOT = HOME / "static"
STATIC_URL = "/static/"
SESSION_COOKIE_NAME = "kmgqa63_session" if QA else "kmggreen_session"
CSRF_COOKIE_NAME = "kmgqa63_csrf" if QA else "kmggreen_csrf"
CACHES["default"]["KEY_PREFIX"] = _identity["schema"]
EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = HOME / "mail"
MIDDLEWARE.insert(1, "deployment.full_demo.middleware.guard")
MUSIC_COACH_ENABLED = True
SMS_PROVIDER = "console"
SMS_API_KEY = SMS_WEBHOOK_URL = ""
FILE_UPLOAD_MAX_MEMORY_SIZE = 2097152

