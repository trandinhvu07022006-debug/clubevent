"""Gửi thư khi nghiệm thu, phải bật riêng; chỉ cho luồng tài khoản và người nhận đã duyệt."""
import ipaddress
import socket
import sqlite3
from contextlib import closing
from contextvars import ContextVar

from django.conf import settings
from django.core.mail.backends.filebased import EmailBackend as FileBackend
from django.core.mail.backends.smtp import EmailBackend as SMTPBackend

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
_trusted_addresses = ContextVar("gmail_connect_addresses", default=None)
ALLOWED_SUBJECTS = {
    "Xác minh tài khoản · KMG Club",
    "Mã xác minh mới · KMG Club",
    "[KMG Club] Mã xác minh tài khoản",
    "[KMG Club] Đặt lại mật khẩu",
}


def acceptance_network_guard(base_guard):
    def check(event, args):
        addresses = _trusted_addresses.get()
        if addresses is not None:
            if event == "socket.getaddrinfo" and args[:2] == (SMTP_HOST, SMTP_PORT):
                return
            if event == "socket.connect":
                address = args[1]
                if isinstance(address, tuple) and address[:2] in addresses:
                    return
        base_guard(event, args)
    return check


def reserve_message(ledger):
    # Ghi nhận trước khi gọi mạng. Lần hết giờ không rõ kết quả vẫn tính một lượt.
    with closing(sqlite3.connect(ledger, timeout=5)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        if conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] >= 5:
            raise RuntimeError("Demo Gmail acceptance quota exhausted")
        conn.execute("INSERT INTO attempts DEFAULT VALUES")


class GmailAcceptanceBackend(SMTPBackend):
    def send_messages(self, email_messages):
        total = 0
        for message in email_messages:
            recipients = [str(value).strip().casefold() for value in message.recipients()]
            if recipients and all(addr.endswith("@example.invalid") for addr in recipients):
                total += FileBackend().send_messages([message])
                continue
            allowed = settings.KMG_APPROVED_RECIPIENTS
            if (len(recipients) != 1 or recipients[0] not in allowed or message.cc or message.bcc
                    or message.subject not in ALLOWED_SUBJECTS or message.from_email != settings.DEFAULT_FROM_EMAIL):
                raise ValueError("Message outside approved demo mail scope")
            if self.host != SMTP_HOST or self.port != SMTP_PORT or not self.use_tls or self.use_ssl:
                raise RuntimeError("Invalid acceptance SMTP configuration")
            reserve_message(settings.KMG_MAIL_LEDGER)
            total += deliver(self, message)
        return total


def deliver(backend, message):
    if backend.host != SMTP_HOST or backend.port != SMTP_PORT or not backend.use_tls or backend.use_ssl:
        raise RuntimeError("Invalid Gmail transport")
    token = _trusted_addresses.set(frozenset())
    try:
        records = socket.getaddrinfo(SMTP_HOST, SMTP_PORT, type=socket.SOCK_STREAM)
        addresses = frozenset((r[4][0], SMTP_PORT) for r in records if ipaddress.ip_address(r[4][0]).is_global)
        if not addresses:
            raise RuntimeError("No public Gmail SMTP endpoint")
        _trusted_addresses.set(addresses)
        return super(GmailAcceptanceBackend, backend).send_messages([message]) if isinstance(backend, GmailAcceptanceBackend) else backend.send_messages([message])
    finally:
        _trusted_addresses.reset(token)
