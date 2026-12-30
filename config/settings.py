"""
Cấu hình Django cho hệ thống hỗ trợ tổ chức sự kiện CLB sinh viên.

Mọi thông tin bí mật (SECRET_KEY, mật khẩu DB, API key AI) đọc từ biến
môi trường trong file .env - KHÔNG hard-code, KHÔNG commit lên Git.
"""
import os
import re
import sys
from ipaddress import IPv6Address
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env(key, default=None):
    """Đọc biến môi trường, có giá trị mặc định cho môi trường dev."""
    return os.environ.get(key, default)


def env_bool(key, default=False):
    """Đọc biến môi trường dạng boolean."""
    return str(env(key, str(default))).lower() in ("1", "true", "yes", "on")


# --- Đọc file .env thủ công (không cần thư viện ngoài) ---
_env_override = os.environ.get("KMG_ENV_FILE")
if _env_override is None:
    _env_file = BASE_DIR / ".env"
elif _env_override.strip():
    _env_file = Path(_env_override.strip())
else:
    _env_file = None

if _env_file is not None and _env_file.exists():
    for _line in _env_file.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if not _line or _line.startswith("#") or "=" not in _line:
            continue
        _k, _v = _line.split("=", 1)
        # Strip dấu ngoặc bao quanh giá trị, vì file .env chuẩn hay viết
        # KEY="value" hoặc KEY='value'. Không strip sẽ đọc kèm dấu ngoặc.
        _v = _v.strip().strip("'\"")
        os.environ.setdefault(_k.strip(), _v)

SECRET_KEY = env("SECRET_KEY", "dev-only-doi-key-nay-truoc-khi-deploy")
CERT_SIGNING_KEY = env("CERT_SIGNING_KEY", "dev-only-cert-signing-key-32chars!!")
CHAT_MASTER_KEK = env("CHAT_MASTER_KEK", "dev-only-chat-master-kek-32chars!!")
DEBUG = env_bool("DEBUG", True)
KMG_ENV = (env("KMG_ENV", "dev" if DEBUG else "prod") or "dev").strip().lower()
ALLOW_DEMO_SEED = env_bool("ALLOW_DEMO_SEED", DEBUG and KMG_ENV != "prod")
if KMG_ENV == "prod":
    ALLOW_DEMO_SEED = False
_is_static_build = (
    os.environ.get("KMG_BUILD_STATIC") == "1"
    and len(sys.argv) > 1
    and sys.argv[1] == "collectstatic"
)
ALLOWED_HOSTS = [h.strip() for h in env("ALLOWED_HOSTS", "*").split(",") if h.strip()]
ALLOW_WILDCARD_ALLOWED_HOSTS = env_bool("ALLOW_WILDCARD_ALLOWED_HOSTS", False)
# Bắt buộc khi truy cập qua HTTPS của tên miền khác (ngrok, host thật), nếu
# không mọi form POST bị chặn CSRF 403. Ví dụ: https://abc.ngrok-free.app
CSRF_TRUSTED_ORIGINS = [o for o in env("CSRF_TRUSTED_ORIGINS", "").split(",") if o]
TRUST_PROXY_HEADERS = env_bool("TRUST_PROXY_HEADERS", False)
TRUST_X_FORWARDED_FOR = env_bool("TRUST_X_FORWARDED_FOR", False)
TRUST_X_FORWARDED_HOST = env_bool("TRUST_X_FORWARDED_HOST", False)
ALLOW_TRUSTED_FORWARDED_HOST = env_bool("ALLOW_TRUSTED_FORWARDED_HOST", False)
if TRUST_PROXY_HEADERS:
    USE_X_FORWARDED_HOST = TRUST_X_FORWARDED_HOST
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# DEBUG=False mà khoá còn để trống hoặc còn giá trị mặc định (repo công khai nên
# ai cũng đọc được) thì dừng ngay, không khởi động
def _is_weak_secret(value: str) -> bool:
    cleaned = (value or "").strip()
    lowered = cleaned.lower()
    if not cleaned or len(cleaned) < 32:
        return True
    if lowered == "doi-chuoi-nay-thanh-mot-chuoi-ngau-nhien-dai":
        return True
    if lowered.startswith(("dev-only", "test-only", "changeme", "default", "replace-me", "django-insecure-")):
        return True
    if len(set(cleaned)) < 8:
        return True
    return False


def _is_valid_allowed_host(host: str) -> bool:
    if host == "*":
        return True
    if host.startswith("[") and host.endswith("]") and "%" not in host:
        try:
            IPv6Address(host[1:-1])
        except ValueError:
            return False
        return True
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    hostname = host.removeprefix(".").lower()
    return len(hostname) <= 253 and re.fullmatch(rf"{label}(?:\.{label})*", hostname) is not None


if not DEBUG:
    _weak_keys = [
        name for name, value in (
            ("SECRET_KEY", SECRET_KEY),
            ("CERT_SIGNING_KEY", CERT_SIGNING_KEY),
            ("CHAT_MASTER_KEK", CHAT_MASTER_KEK),
        )
        if _is_weak_secret(value)
    ]
    if _weak_keys:
        raise ImproperlyConfigured(
            f"Phải đặt {', '.join(_weak_keys)} đủ mạnh (>= 32 ký tự, không mặc định) trong .env trước khi chạy với DEBUG=False!"
        )
    if len({SECRET_KEY.strip(), CERT_SIGNING_KEY.strip(), CHAT_MASTER_KEK.strip()}) < 3:
        raise ImproperlyConfigured(
            "SECRET_KEY, CERT_SIGNING_KEY và CHAT_MASTER_KEK phải là 3 khóa độc lập khác nhau khi DEBUG=False."
        )
    if not ALLOWED_HOSTS:
        raise ImproperlyConfigured("ALLOWED_HOSTS không được để trống khi chạy với DEBUG=False.")
    if not ALLOW_WILDCARD_ALLOWED_HOSTS and any(
        host == "*" or host.startswith((".", "*.")) for host in ALLOWED_HOSTS
    ):
        raise ImproperlyConfigured(
            "ALLOWED_HOSTS không được chứa wildcard khi DEBUG=False trừ khi bật ALLOW_WILDCARD_ALLOWED_HOSTS=True."
        )
    if not all(_is_valid_allowed_host(host) for host in ALLOWED_HOSTS):
        raise ImproperlyConfigured(
            "ALLOWED_HOSTS phải chứa hostname hoặc địa chỉ IP hợp lệ, không kèm giao thức, cổng hay đường dẫn. "
            "Dùng tiền tố '.' cho tên miền và tên miền con nếu đã cho phép wildcard."
        )
    if ALLOW_DEMO_SEED:
        raise ImproperlyConfigured("ALLOW_DEMO_SEED phải tắt (False) khi chạy với DEBUG=False.")
    if (TRUST_X_FORWARDED_FOR or TRUST_X_FORWARDED_HOST) and not TRUST_PROXY_HEADERS:
        raise ImproperlyConfigured(
            "Không được bật TRUST_X_FORWARDED_FOR hoặc TRUST_X_FORWARDED_HOST khi TRUST_PROXY_HEADERS=False."
        )
    if TRUST_X_FORWARDED_HOST and not ALLOW_TRUSTED_FORWARDED_HOST:
        raise ImproperlyConfigured(
            "TRUST_X_FORWARDED_HOST bị từ chối mặc định khi DEBUG=False trừ khi bật ALLOW_TRUSTED_FORWARDED_HOST=True."
        )

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # App nghiệp vụ, mỗi app ứng với 1 module trong SRS
    "accounts",       # M1 - Tài khoản & phân quyền
    "events",         # M2 - Quản lý sự kiện
    "organizing",     # M3 - Phân công công việc BTC
    "registrations",  # M4 + M5 - Đăng ký vé & Check-in
    "feedback",       # M6 - Phản hồi & thống kê
    "aiassist",       # Tích hợp AI
    "notifications",  # M7 - Nền tảng thông báo chung
    "pages",          # Trang giới thiệu công khai + Tổng quan theo vai trò
    "recruitment",    # Tuyển thành viên theo đợt (Khách -> Thành viên)
    # Nền tảng quản lý CLB KMG (giai đoạn 1 đến 5 và phần triển khai)
    "core",
    "organization",
    "operations",
    "programs",
    "social",
    "finance",
    "evaluations",
    "public_portal",
    "deployment",
    "music_coach_data.apps.MusicCoachDataConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise cho phép Django tự phục vụ file static khi DEBUG=False.
    # Không có nó thì lên host thật là mất sạch CSS/JS.
    # Bắt buộc đặt NGAY SAU SecurityMiddleware.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    # Đăng xuất ngay tài khoản bị khoá. Phải đứng sau Authentication (cần
    # request.user) và Message (để báo lý do cho người dùng).
    "accounts.middleware.LockedUserMiddleware",
    "organization.middleware.ReadScopeMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.user_badges",
                "core.context_processors.site_info",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- Cơ sở dữ liệu ---
# Chọn loại DB bằng biến DB_ENGINE trong .env:
#   mysql    - môi trường phát triển và demo (mặc định)
#   postgres - môi trường triển khai, vì host free thường chỉ có Postgres
#   sqlite   - chạy nhanh không cần cài gì, dùng cho frontend và unit test
#
# Nhờ dùng Django ORM nên đổi DB KHÔNG phải sửa một dòng code nghiệp vụ nào.
# Cả MySQL và PostgreSQL đều hỗ trợ SELECT ... FOR UPDATE nên phần chống
# race condition khi đặt vé hoạt động như nhau.
#
# SQLite dùng demo được: nhờ transaction_mode=IMMEDIATE bên dưới, 2 người cùng
# đặt chỗ cuối vẫn chỉ 1 người thành công, người kia nhận "hết chỗ". Khác biệt
# khi trình bày: SQLite khoá CẢ FILE DB, còn MySQL/PostgreSQL khoá ĐÚNG DÒNG loại
# vé (SELECT ... FOR UPDATE) nên nhiều người đặt các sự kiện khác nhau không
# phải chờ nhau. Quy mô CLB thì SQLite là đủ.
DB_ENGINE = env("DB_ENGINE", "mysql")

if DB_ENGINE == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
            "OPTIONS": {
                # IMMEDIATE: mỗi transaction giành quyền GHI ngay từ đầu, nên
                # 2 người cùng đặt chỗ cuối sẽ XẾP HÀNG: người sau chờ người
                # trước commit rồi mới đọc số chỗ -> nhận đúng thông báo "hết
                # chỗ". Để mặc định (DEFERRED) thì người sau gặp lỗi
                # "database is locked" (trang 500) - đã đo: 10/10 lần.
                "transaction_mode": "IMMEDIATE",
                # Chờ tối đa 20 giây khi DB đang bận thay vì báo lỗi ngay
                "timeout": 20,
            },
            # DB test dùng FILE thật thay vì bộ nhớ: SQLite trong bộ nhớ dùng cơ
            # chế khoá khác ("table is locked"), khi đó test race condition
            # không kiểm được đúng cấu hình IMMEDIATE ở trên.
            "TEST": {"NAME": BASE_DIR / "test_db.sqlite3"},
        }
    }
elif DB_ENGINE == "postgres":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("DB_NAME", "clubevent"),
            "USER": env("DB_USER", "postgres"),
            "PASSWORD": env("DB_PASSWORD", ""),
            "HOST": env("DB_HOST", "127.0.0.1"),
            "PORT": env("DB_PORT", "5432"),
        }
    }
else:
    import pymysql

    pymysql.install_as_MySQLdb()
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": env("DB_NAME", "clubevent"),
            "USER": env("DB_USER", "root"),
            "PASSWORD": env("DB_PASSWORD", ""),
            "HOST": env("DB_HOST", "127.0.0.1"),
            "PORT": env("DB_PORT", "3306"),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }

_cache_url = (env("CACHE_URL", "") or "").strip()
if _cache_url.startswith(("redis://", "rediss://")):
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": _cache_url,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }

# --- Thư điện tử ---
# Dev/demo: in email ra terminal, KHÔNG cần mạng. Deploy: đổi sang SMTP qua .env.
EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 10          # BẮT BUỘC: SMTP treo sẽ treo luôn request người dùng
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "KMG Club <no-reply@kmgclub.local>")

# Địa chỉ gốc để tạo link TUYỆT ĐỐI trong email. Cần vì lệnh chạy định kỳ
# (nhắc lịch) không có request để suy ra tên miền.
SITE_URL = env("SITE_URL", "http://127.0.0.1:8000").rstrip("/")

# Thông tin CLB hiện trên trang chủ, trang Giới thiệu và chân trang.
# SỬA CHO ĐÚNG CLB CỦA MÌNH - để trống mục nào thì mục đó tự ẩn, không hiện
# chữ mẫu ra ngoài. Đặt ở settings (không phải CSDL) vì hiếm khi đổi.
CLUB_INFO = {
    "name": env("CLUB_NAME", "KMG Club"),
    "full_name": env("CLUB_FULL_NAME", "KMA Guitar Club"),
    "tagline": env("CLUB_TAGLINE", "Nơi âm nhạc bắt đầu từ những trái tim đồng điệu"),
    # Giới thiệu dài (trang Giới thiệu) lấy từ pages/club_content.py - chỉ để
    # ở đây phần ngắn hiện trong thẻ meta/chân trang.
    "intro": env("CLUB_INTRO",
                 "Ban Âm nhạc Hội Sinh viên Học viện Kỹ thuật Mật mã, tiền thân là CLB "
                 "Guitar Học viện Kỹ thuật Mật mã - câu lạc bộ lâu đời nhất Học viện."),
    "email": env("CLUB_EMAIL", ""),
    "facebook": env("CLUB_FACEBOOK", ""),
    "address": env("CLUB_ADDRESS", ""),
}

# KMG là Ban của Hội Sinh viên Học viện -> chỉ sinh viên Học viện (có MSSV)
# được ỨNG TUYỂN thành viên. Người ngoài vẫn tạo tài khoản và đặt vé bình
# thường. Đặt RECRUIT_KMA_ONLY=False trong .env nếu CLB mở cho người ngoài.
RECRUIT_KMA_ONLY = env_bool("RECRUIT_KMA_ONLY", True)

PASSWORD_RESET_TIMEOUT = 2 * 60 * 60

# --- F4.7 - Chuyển khoản VietQR ---
# Thiếu 1 trong 3 biến BANK_BIN / BANK_ACCOUNT / BANK_ACCOUNT_NAME thì ẩn
# toàn bộ phần VietQR, trang vé vẫn chạy như cũ.
BANK_BIN = env("BANK_BIN", "")                   # mã NAPAS 6 số, vd Vietcombank 970436
BANK_NAME = env("BANK_NAME", "")                 # tên hiển thị, vd "Vietcombank"
BANK_ACCOUNT = env("BANK_ACCOUNT", "")
BANK_ACCOUNT_NAME = env("BANK_ACCOUNT_NAME", "") # không dấu, IN HOA
# Tự xác nhận khi tiền về: SePay gọi webhook /ve/thanhtoan/webhook/sepay/
# kèm header "Authorization: Apikey <SEPAY_API_KEY>". Để trống thì tắt webhook.
SEPAY_API_KEY = env("SEPAY_API_KEY", "")


# Nhiều host free cấp sẵn biến DATABASE_URL thay vì từng biến rời.
# Đọc luôn cho tiện, đỡ phải điền tay 5 biến trên dashboard.
_db_url = env("DATABASE_URL", "")
if _db_url:
    from urllib.parse import unquote, urlparse

    _u = urlparse(_db_url)
    _engines = {
        "postgres": "django.db.backends.postgresql",
        "postgresql": "django.db.backends.postgresql",
        "mysql": "django.db.backends.mysql",
    }
    if _u.scheme in _engines:
        _db_cfg = {
            "ENGINE": _engines[_u.scheme],
            "NAME": (_u.path or "/").lstrip("/"),
            "USER": unquote(_u.username or ""),
            "PASSWORD": unquote(_u.password or ""),
            "HOST": _u.hostname or "",
            "PORT": str(_u.port or ""),
        }
        if _engines[_u.scheme] == "django.db.backends.mysql":
            _db_cfg["OPTIONS"] = {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            }
        DATABASES["default"] = _db_cfg

if (not DEBUG or KMG_ENV in ("staging", "prod")) and not _is_static_build:
    if DATABASES["default"].get("ENGINE") != "django.db.backends.mysql":
        raise ImproperlyConfigured(
            "Môi trường Staging/Production bắt buộc dùng MySQL 8.4 (django.db.backends.mysql); "
            "từ chối SQLite hoặc engine khác (Fail-Closed)."
        )
    if KMG_ENV == "prod" and env_bool("ALLOW_DEMO_SEED", False):
        raise ImproperlyConfigured("ALLOW_DEMO_SEED bị cấm tuyệt đối ở môi trường Production.")

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Mật khẩu ưu tiên băm bằng Argon2id (chuẩn OWASP cao nhất hiện nay), tiếp theo là
# BCryptSHA256 (tương thích toàn bộ mật khẩu tài khoản cũ) và PBKDF2 fallback.
PASSWORD_HASHERS = []
try:
    import argon2  # noqa: F401

    PASSWORD_HASHERS.append("django.contrib.auth.hashers.Argon2PasswordHasher")
except ImportError:
    pass
try:
    import bcrypt  # noqa: F401

    PASSWORD_HASHERS.append("django.contrib.auth.hashers.BCryptSHA256PasswordHasher")
except ImportError:
    pass
PASSWORD_HASHERS.extend([
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
])

LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# Nơi `python manage.py collectstatic` gom toàn bộ file static về, để
# WhiteNoise phục vụ khi deploy. Không commit thư mục này (đã có trong
# .gitignore), nó được sinh lại mỗi lần deploy.
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise nén file và thêm mã băm vào tên file (manifest) để browser
# cache lâu mà vẫn nhận được bản mới khi ta sửa CSS.
# Chỉ bật khi deploy, vì ở chế độ dev nó bắt buộc phải collectstatic trước
# mới chạy được, rất bất tiện khi đang sửa giao diện.
if not DEBUG:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }

MEDIA_URL = "media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", str(BASE_DIR / "media")))
PRIVATE_VAULT_ROOT = Path(env("PRIVATE_VAULT_ROOT", str(BASE_DIR / "private_vault")))
PRIVATE_VAULT_ROOT.mkdir(parents=True, exist_ok=True)

TEST_RUNNER = "core.test_runner.KMGTestRunner"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "pages:dashboard"
LOGOUT_REDIRECT_URL = "pages:home"

# --- Quy tắc nghiệp vụ (đưa ra đây để dễ sửa và dễ test) ---
MAX_TICKETS_PER_USER_PER_EVENT = 4   # F4.1 - tối đa 4 vé/người/sự kiện
PAYMENT_HOLD_MINUTES = 15            # giữ chỗ vé có phí; đổi được theo từng sự kiện
WAITLIST_HOLD_MINUTES = 120          # người được gọi từ danh sách chờ có thể không online
PAYMENT_DEADLINE_HOURS = 24          # sau khi báo đã chuyển khoản: thời gian BTC đối soát
TRANSFER_OFFER_HOURS = 24            # người nhận vé phải đồng ý trong thời gian này
CANCEL_BEFORE_HOURS = 24             # F4.3 - huỷ vé trước giờ diễn ra 24h
FEEDBACK_WINDOW_DAYS = 7             # F6.1 - gửi đánh giá trong 7 ngày

# F1.7 - Khách phải xác minh email bằng mã OTP trước khi đặt vé, để một
# người không tạo hàng loạt tài khoản ảo gom vé đi bán lại. Host chưa cấu
# hình SMTP thì tắt bằng REQUIRE_EMAIL_OTP=False, nếu không Khách không
# nhận được mã và không đặt vé được.
REQUIRE_EMAIL_OTP = env_bool("REQUIRE_EMAIL_OTP", True)
OTP_TTL_SECONDS = 300
OTP_RESEND_COOLDOWN_SECONDS = 60
OTP_MAX_ATTEMPTS = 5
# Không khoá cứng việc gửi mã: sau số lần này trong một giờ, thời gian chờ tăng gấp đôi mỗi lần
OTP_FREE_SENDS_PER_HOUR = 5
OTP_RESEND_COOLDOWN_MAX_SECONDS = 900
OTP_FAILURE_WINDOW_SECONDS = 900
OTP_FAILURE_LIMIT = 8

# F4.10 - Chuyển nhượng vé chính thức (thay cho bán lại bằng ảnh QR)
TRANSFER_BEFORE_HOURS = 3            # chỉ chuyển được trước giờ diễn ra 3 giờ
MAX_TRANSFERS_PER_TICKET = 1         # mỗi vé chỉ chuyển 1 lần, chặn phe vé xoay vòng

# --- Tích hợp AI ---
# Mặc định chỉ dùng luật, dữ liệu CLB và Kho tri thức nên không phát sinh phí. "local" gọi mô hình
# chạy trên máy (Ollama, vLLM). Nhà cung cấp bên ngoài chỉ bật khi chủ hệ thống đồng ý rõ ràng.
AI_PROVIDER = env("AI_PROVIDER", "mock")     # Giá trị nhận được: mock | local | ollama | gemini | openai
AI_ALLOW_EXTERNAL_PROVIDERS = env_bool("AI_ALLOW_EXTERNAL_PROVIDERS", False)
AI_API_KEY = env("AI_API_KEY", "")           # để trong .env, không commit
AI_MODEL = env("AI_MODEL", "gemini-3.6-flash")
# Model riêng cho trợ lý chat (hỏi nhiều, câu ngắn -> dùng bản lite nhanh hơn).
# Gói miễn phí giới hạn lượt/ngày THEO TỪNG MODEL, tách ra thì trợ lý không
# ăn hết lượt của tóm tắt phản hồi. Để trống thì trợ lý dùng AI_MODEL.
AI_ASSISTANT_MODEL = env("AI_ASSISTANT_MODEL", "")
AI_TIMEOUT_SECONDS = int(env("AI_TIMEOUT_SECONDS", "40"))
AI_FOUNDATION_AGENT = env_bool("AI_FOUNDATION_AGENT", False)
# Local LLM (Ollama / vLLM / LM Studio chuẩn OpenAI API) và cơ chế dự phòng
AI_LOCAL_BASE_URL = env("AI_LOCAL_BASE_URL", "http://127.0.0.1:11434/v1")
AI_LOCAL_MODEL = env("AI_LOCAL_MODEL", "qwen2.5:3b")
AI_FALLBACK_PROVIDER = env("AI_FALLBACK_PROVIDER", "")
if not AI_ALLOW_EXTERNAL_PROVIDERS:
    _LOCAL_PROVIDERS = {"mock", "local", "ollama"}
    AI_PROVIDER = AI_PROVIDER if AI_PROVIDER.strip().lower() in _LOCAL_PROVIDERS else "mock"
    AI_FALLBACK_PROVIDER = (AI_FALLBACK_PROVIDER
                            if AI_FALLBACK_PROVIDER.strip().lower() in _LOCAL_PROVIDERS else "")
AI_CIRCUIT_BREAKER_THRESHOLD = int(env("AI_CIRCUIT_BREAKER_THRESHOLD", "5"))
AI_CIRCUIT_BREAKER_COOLDOWN = int(env("AI_CIRCUIT_BREAKER_COOLDOWN", "60"))
AI_DAILY_CHAR_BUDGET = int(env("AI_DAILY_CHAR_BUDGET", "500000"))
AI_MAX_PROMPT_CHARS = int(env("AI_MAX_PROMPT_CHARS", "32000"))

# Chạy test thì KHÔNG BAO GIỜ gọi AI thật: test phải cho cùng một kết quả mỗi
# lần, chạy được khi mất mạng và không tốn quota. Thiếu dòng này thì khi .env
# có key thật, mọi test đi qua nhánh AI (vd câu hỏi lạ ở trợ lý) sẽ gọi Google.
# Test nào cần AI thì tự mock (_ask_ai / _call_gemini) và override_settings key.
if len(sys.argv) > 1 and sys.argv[1] == "test":
    AI_API_KEY = ""

# --- Nhật ký ---
# AuditLog chỉ ghi hành động nghiệp vụ vào DB. Phần logging ở đây ghi lỗi
# kỹ thuật (500, timeout, exception) vào file để debug khi deploy.
_log_dir = Path(env("LOG_ROOT", str(BASE_DIR / "logs")))
_log_dir.mkdir(parents=True, exist_ok=True)
LOG_TO_CONSOLE = env_bool("LOG_TO_CONSOLE", DEBUG)
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "file": {
            "level": "WARNING",
            "class": "logging.FileHandler",
            "filename": _log_dir / "app.log",
            "formatter": "verbose",
            "encoding": "utf-8",
        },
        "console": {
            "level": "DEBUG" if DEBUG else ("INFO" if LOG_TO_CONSOLE else "WARNING"),
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["file", "console"],
            "level": "WARNING",
            "propagate": True,
        },
        "django.security": {
            "handlers": ["file"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

# --- Bảo mật khi deploy thật (DEBUG=False) ---
if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True   # chặn browser tự đoán kiểu file
    SECURE_REFERRER_POLICY = env("SECURE_REFERRER_POLICY", "same-origin")
    SESSION_COOKIE_HTTPONLY = True       # JavaScript không đọc được cookie session
    CSRF_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = env("SESSION_COOKIE_SAMESITE", "Lax")
    CSRF_COOKIE_SAMESITE = env("CSRF_COOKIE_SAMESITE", "Lax")
    X_FRAME_OPTIONS = "DENY"             # chống clickjacking (nhúng site vào iframe)

    # Các thiết lập dưới đây CHỈ bật khi site đã có HTTPS thật.
    # Bật khi chưa có SSL sẽ làm site không truy cập được, nên để qua .env.
    # Khi deploy có HTTPS thì thêm vào .env: USE_HTTPS=True
    USE_HTTPS = env_bool("USE_HTTPS", False)
    if USE_HTTPS:
        if not env_bool("SESSION_COOKIE_SECURE", True) or not env_bool("CSRF_COOKIE_SECURE", True):
            raise ImproperlyConfigured(
                "SESSION_COOKIE_SECURE và CSRF_COOKIE_SECURE phải là True khi bật USE_HTTPS=True."
            )
        SECURE_SSL_REDIRECT = True       # tự chuyển http -> https
        SESSION_COOKIE_SECURE = True     # cookie chỉ gửi qua https
        CSRF_COOKIE_SECURE = True
        SECURE_HSTS_SECONDS = int(env("SECURE_HSTS_SECONDS", "31536000"))
        if SECURE_HSTS_SECONDS < 300:
            raise ImproperlyConfigured("SECURE_HSTS_SECONDS phải >= 300 khi bật USE_HTTPS=True.")
        SECURE_HSTS_INCLUDE_SUBDOMAINS = True
        SECURE_HSTS_PRELOAD = True
    else:
        if str(SESSION_COOKIE_SAMESITE).lower() == "none" or str(CSRF_COOKIE_SAMESITE).lower() == "none":
            raise ImproperlyConfigured("Cookie SameSite=None yêu cầu bật USE_HTTPS=True.")
        SESSION_COOKIE_SECURE = False
        CSRF_COOKIE_SECURE = False

# KMG Music Coach: bản thử chạy trên máy, tắt trừ khi được bật rõ ràng.
MUSIC_COACH_ENABLED = env_bool("MUSIC_COACH_ENABLED", False)
MUSIC_COACH_MODEL_PATH = os.getenv("MUSIC_COACH_MODEL_PATH", "")
# Bản trực tiếp là thử nghiệm, chưa đưa vào sử dụng thật: phải bật riêng và phải có thư mục chứa bộ nhận diện chạy trong
# trình duyệt (xem docs/v800/MUSIC_COACH_ARCHITECTURE.md). Các tệp này không nằm trong Git.
MUSIC_COACH_LIVE_ENABLED = env_bool("MUSIC_COACH_LIVE_ENABLED", False)
MUSIC_COACH_LIVE_ASSETS = env("MUSIC_COACH_LIVE_ASSETS", "")
if MUSIC_COACH_LIVE_ENABLED and MUSIC_COACH_LIVE_ASSETS and Path(MUSIC_COACH_LIVE_ASSETS).is_dir():
    STATICFILES_DIRS.append(("coach-live", MUSIC_COACH_LIVE_ASSETS))
MUSIC_COACH_RESEARCH_ENABLED = env_bool("MUSIC_COACH_RESEARCH_ENABLED", False) and KMG_ENV not in ("prod", "production")
MUSIC_COACH_RESEARCH_MODEL_VERSION = env("MUSIC_COACH_RESEARCH_MODEL_VERSION", "Hand Landmarker (checkpoint cục bộ)")
MUSIC_COACH_RESEARCH_DB_NAME = env("MUSIC_COACH_RESEARCH_DB_NAME", "")
MUSIC_COACH_DEMO_PHOTOS = env("MUSIC_COACH_DEMO_PHOTOS", "")
MUSIC_COACH_SYNTHETIC_KIT = env("MUSIC_COACH_SYNTHETIC_KIT", "")
MUSIC_COACH_SYNTHETIC_REPORTS = env("MUSIC_COACH_SYNTHETIC_REPORTS", "")
