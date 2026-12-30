"""Chỉ gửi thư giao dịch của tài khoản. Hạn mức theo khung thời gian được lưu bền và dùng chung cho các luồng Waitress."""
import re
import sqlite3
import time
from contextlib import closing
from contextvars import ContextVar

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.core.mail.backends.base import BaseEmailBackend
from django.core.validators import validate_email
from django.utils.crypto import salted_hmac
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.html import format_html
from django.urls import reverse

from .gmail import deliver

source = ContextVar("account_source", default=None)


class AccountSource:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        key = source.set(request.META.get("REMOTE_ADDR"))
        try:
            return self.get_response(request)
        finally:
            source.reset(key)


class ClosedBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        raise ValueError("Use account workflow")


def validate_address(address):
    validate_email(address)
    domain = address.rsplit("@", 1)[-1].lower().rstrip(".").encode("idna").decode()
    if ("." not in domain or "[" in domain or not address.isascii()
            or domain.split(".")[-1] in {"invalid", "localhost", "local", "test", "example"}
            or any(domain == x or domain.endswith("." + x) for x in ("example.org", "example.net", "example.com"))):
        raise ValidationError("Hãy nhập địa chỉ email thật để nhận mã xác minh.")


class Limited(Exception):
    pass


def ledger():
    db = sqlite3.connect(settings.KMG_PUBLIC_LEDGER, timeout=3)
    db.execute("""CREATE TABLE IF NOT EXISTS sends (
        ts REAL, recipient TEXT, account TEXT, ip TEXT, kind TEXT, state TEXT, ms INTEGER)""")
    db.execute("CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, n INTEGER)")
    return db


def metric(db, name):
    db.execute("INSERT INTO counters VALUES(?,1) ON CONFLICT(name) DO UPDATE SET n=n+1", (name,))


def reserve(address, account, ip, kind):
    if not ip or settings.KMG_MAIL_PAUSE.exists():
        raise Limited
    now = time.time()
    values = [salted_hmac("mail68", str(x), algorithm="sha256").hexdigest()
              for x in (address, account, ip)]
    with closing(ledger()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM sends WHERE ts<=?", (now-86400,))
        metric(db, "requested")
        rows = db.execute("SELECT * FROM sends").fetchall()
        rules = [
            (rows, [(60, 20), (3600, 100), (86400, 300)]),
            ([r for r in rows if r[5] == "failure"], [(300, 3)]),
            ([r for r in rows if r[5] == "provider_limit"], [(3600, 1)]),
            ([r for r in rows if r[3] == values[2]], [(300, 30), (3600, 70), (86400, 160)]),
        ]
        # Nhịp gửi theo từng người do accounts.services.resend_wait_seconds quyết định. Ở đây chỉ
        # chặn mức mà nhịp đó không bao giờ chạm tới, để bảo vệ hạn mức chung của hộp thư.
        for i in (1, 2):
            rules.append(([r for r in rows if r[i] == values[i-1]], [(60, 1), (3600, 12), (86400, 40)]))
        if kind != "reset":
            rules.append(([r for r in rows if r[4] != "reset"], [(60, 16), (3600, 85), (86400, 260)]))
        if any(sum(r[0] > now-seconds for r in group) >= cap
               for group, limits in rules for seconds, cap in limits):
            metric(db, "limited")
        else:
            return db.execute("INSERT INTO sends VALUES(?,?,?,?,?,'pending',0)",
                              (now, *values, kind)).lastrowid
    raise Limited


def send_account(user, *, otp=None, reset=None):
    from accounts.models import User
    from accounts.services import _otp_hash, _hash_otp_code, otp_ttl_text
    from accounts.models import EmailOTP, OTPVerificationChallenge
    from django.utils import timezone
    import smtplib
    from django.core.mail.backends.smtp import EmailBackend

    if settings.KMG_EMAIL_MODE != "public" or bool(otp) == bool(reset):
        raise ValueError("Account mail mode")
    current = User.objects.get(pk=user.pk, is_active=True, is_locked=False)
    address = current.email.strip().lower()
    validate_address(address)
    if user.email != current.email:
        raise ValueError("Account changed")
    if otp:
        if not re.fullmatch("[0-9]{6}", otp):
            raise ValueError("Invalid code")
        now = timezone.now()
        if not (EmailOTP.objects.filter(user=current, code_hash=_otp_hash(current, otp),
                used_at=None, created_at__gt=now-timezone.timedelta(seconds=settings.OTP_TTL_SECONDS)).exists()
                or OTPVerificationChallenge.objects.filter(user=current, destination=address, channel="EMAIL",
                code_hash=_hash_otp_code(current.pk, "EMAIL", address, otp), used_at=None,
                invalidated_at=None, expires_at__gt=now).exists()):
            raise ValueError("No active challenge")
        subject = "Xác minh tài khoản · KMG Club"
        body = f"Mã xác minh tài khoản KMG Club của bạn là {otp}. Mã có hiệu lực trong {otp_ttl_text()}."
    else:
        if not default_token_generator.check_token(current, reset):
            raise ValueError("Invalid reset")
        path = reverse("accounts:password_reset_confirm", kwargs={
            "uidb64": urlsafe_base64_encode(force_bytes(current.pk)), "token": reset})
        subject = "[KMG Club] Đặt lại mật khẩu"
        body = "Đặt lại mật khẩu KMG Club tại https://kmg.vudz.workers.dev" + path
    body += "\n\nKhông chia sẻ thông tin này. Nếu bạn không yêu cầu, hãy bỏ qua thư."
    msg = EmailMultiAlternatives(subject, body, settings.EMAIL_HOST_USER, [address])
    msg.attach_alternative(format_html("<h2>KMG Club</h2><p>{}</p>", body), "text/html")
    transport = EmailBackend()
    ticket = reserve(current.email_canonical or address, current.pk, source.get(), "otp" if otp else "reset")
    start = time.monotonic()
    status = "failure"
    try:
        if deliver(transport, msg) != 1:
            raise OSError("Mail rejected")
        status = "accepted"
        return 1
    except smtplib.SMTPResponseException as exc:
        if exc.smtp_code in (421, 454, 535, 550, 552):
            status = "provider_limit"
        raise
    finally:
        with closing(ledger()) as db, db:
            db.execute("UPDATE sends SET state=?,ms=? WHERE rowid=?",
                       (status, int((time.monotonic()-start)*1000), ticket))
            metric(db, status)
