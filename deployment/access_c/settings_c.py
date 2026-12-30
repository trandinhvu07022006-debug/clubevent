"""Cấu hình bản trình diễn trên một tên miền HTTPS duy nhất."""
from runtime_c import HOST, HOME, PROFILE, env as runtime_env
from deployment.full_demo.settings import *
from pathlib import Path
if not QA or HOME != runtime_env.HOME or not DATABASES["default"]["NAME"].startswith(runtime_env.SCHEMA_PREFIX):raise RuntimeError("Wrong demo DB")
SITE_URL="https://"+HOST
ALLOWED_HOSTS=[HOST]
CSRF_TRUSTED_ORIGINS=[SITE_URL]
SESSION_COOKIE_NAME="__Host-kmg65qa_session" if PROFILE=="qa" else "__Host-kmg_session"
CSRF_COOKIE_NAME="__Host-kmg65qa_csrf" if PROFILE=="qa" else "__Host-kmg_csrf"
SESSION_COOKIE_SECURE=CSRF_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=CSRF_COOKIE_HTTPONLY=True
SESSION_COOKIE_DOMAIN=CSRF_COOKIE_DOMAIN=None
SESSION_COOKIE_PATH=CSRF_COOKIE_PATH="/"
SESSION_COOKIE_SAMESITE=CSRF_COOKIE_SAMESITE="Lax"
SESSION_COOKIE_AGE=86400
MESSAGE_STORAGE="django.contrib.messages.storage.session.SessionStorage"
TRUST_PROXY_HEADERS=TRUST_X_FORWARDED_FOR=USE_X_FORWARDED_HOST=False
SECURE_PROXY_SSL_HEADER=None
SECURE_SSL_REDIRECT=True
SECURE_CONTENT_TYPE_NOSNIFF=True
SECURE_REFERRER_POLICY="same-origin"
FILE_UPLOAD_MAX_MEMORY_SIZE=1024*1024
DATA_UPLOAD_MAX_MEMORY_SIZE=2*1024*1024
FILE_UPLOAD_HANDLERS=["django.core.files.uploadhandler.MemoryFileUploadHandler","django.core.files.uploadhandler.TemporaryFileUploadHandler"]
MIDDLEWARE.append("policy_c.Policy")
CLUB_INFO=dict(CLUB_INFO,email="",phone="",facebook="",address="")
import os
from pathlib import Path
from django.core.validators import validate_email

KMG_APPROVED_RECIPIENTS = frozenset()
from deployment.access_c.local_mail import stored_mail
KMG_EMAIL_MODE = os.environ.get("KMG_EMAIL_MODE", "restricted").strip()
if KMG_EMAIL_MODE not in {"mock", "restricted", "public"} or (PROFILE != "online" and KMG_EMAIL_MODE == "public"):
    raise RuntimeError("Invalid demo email mode")
KMG_PUBLIC_LEDGER = HOME / "public-mail.sqlite3"
KMG_MAIL_PAUSE = HOME / "public-mail.paused"
saved_mail = KMG_EMAIL_MODE != "mock" and stored_mail(HOME.parent / "full-demo-kmg-c" / "checkpoint-v7365")
if KMG_EMAIL_MODE == "public" and not saved_mail:
    raise RuntimeError("Missing protected Gmail configuration")
if saved_mail or (KMG_EMAIL_MODE == "restricted" and os.environ.get("KMG_GMAIL_ACCEPTANCE") == "1"):
    EMAIL_HOST_USER = saved_mail[0] if saved_mail else os.environ["KMG_GMAIL_SENDER"].strip().casefold()
    validate_email(EMAIL_HOST_USER)
    if KMG_EMAIL_MODE == "restricted":
        recipients = os.environ.get("KMG_GMAIL_RECIPIENTS", EMAIL_HOST_USER if saved_mail else "")
        KMG_APPROVED_RECIPIENTS = frozenset(addr.strip().casefold() for addr in recipients.split(",") if addr.strip())
        if not KMG_APPROVED_RECIPIENTS:
            raise RuntimeError("Missing approved recipients")
        for addr in KMG_APPROVED_RECIPIENTS:
            validate_email(addr)
    from deployment.access_c.local_mail import app_password
    EMAIL_HOST_PASSWORD = saved_mail[1] if saved_mail else app_password(os.environ)
    del saved_mail
    EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS, EMAIL_USE_SSL = "smtp.gmail.com", 587, True, False
    EMAIL_TIMEOUT = 8
    EMAIL_BACKEND = "deployment.access_c.gmail.GmailAcceptanceBackend"
    DEFAULT_FROM_EMAIL = SERVER_EMAIL = EMAIL_HOST_USER
    # Một bộ đếm bền dùng chung cho bản thử và bản công khai, giữ nguyên qua các lần khởi động lại.
    KMG_MAIL_LEDGER = HOME.parent / "full-demo-kmg-c" / "checkpoint-v7365" / "gmail-attempts.sqlite3"
    KMG_MAIL_LEDGER.parent.mkdir(parents=True, exist_ok=True)
# Chủ hệ thống tự khai báo tài khoản nhận tiền đã xác minh cho từng hồ sơ.
import json
import re
BANK_BIN = BANK_ACCOUNT = BANK_ACCOUNT_NAME = BANK_NAME = ""
recipient_path = HOME / "payment-recipient.json"
if recipient_path.exists():
    receiver = json.loads(recipient_path.read_text("utf-8-sig"))
    if not (receiver.get("owner_verified") is True
            and re.fullmatch(r"[0-9]{6}", receiver.get("bin", ""))
            and re.fullmatch(r"[0-9]{4,19}", receiver.get("account", ""))
            and receiver.get("name", "").strip() and receiver.get("bank", "").strip()):
        raise RuntimeError("Invalid verified payment recipient")
    BANK_BIN, BANK_ACCOUNT = receiver["bin"], receiver["account"]
    BANK_ACCOUNT_NAME, BANK_NAME = receiver["name"], receiver["bank"]
# Phân biệt rõ tài khoản nhận đã xác minh với khoản tiền đã nhận được.
ticket_template = "registrations/my_tickets.html"
ticket_source = (BASE_DIR / "templates" / ticket_template).read_text("utf8")
templates = {ticket_template: ticket_source.replace(
    "Quét bằng app ngân hàng",
    "Bản demo dùng tài khoản thật. Chỉ đối chiếu, không chuyển tiền. Đơn cần được xác nhận thủ công.",
)}
KMG_DEMO_EMAIL_ONLY = True
notice = (
    '<div class="alert alert-info" role="note">'
    'Thư thử nghiệm dùng ten@example.invalid và được lưu trên máy chủ. '
    + ('Email cá nhân cần được chủ demo duyệt trước.' if KMG_APPROVED_RECIPIENTS
       else 'Gửi thư tới email cá nhân đang tắt.')
    + '</div>'
)
if KMG_EMAIL_MODE == "public":
    MIDDLEWARE.append("deployment.access_c.public_mail.AccountSource")
    EMAIL_BACKEND = "deployment.access_c.public_mail.ClosedBackend"
    notice = '<p role="note">Nhập địa chỉ email của bạn để nhận thư xác minh. Kiểm tra cả mục thư rác.</p>'
for name in ("accounts/register.html","accounts/password_reset_form.html","pages/home.html","pages/about.html","events/detail.html"):
    source=(BASE_DIR/"templates"/name).read_text("utf8")
    if name.startswith("accounts/"):
        source=source.replace("<form ",notice+"\n<form ",1)
    else:
        for attr in ("officers","d.lead","event.created_by"):
            source=source.replace("{% if "+attr+" %}","{% if request.user.is_authenticated and request.user.is_otp_verified and "+attr+" %}")
    templates[name]=source
TEMPLATES[0]["APP_DIRS"]=False
TEMPLATES[0]["OPTIONS"]["loaders"]=[("django.template.loaders.cached.Loader",[("django.template.loaders.locmem.Loader",templates),"django.template.loaders.filesystem.Loader","django.template.loaders.app_directories.Loader"])]


