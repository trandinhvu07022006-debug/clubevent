"""Gửi thư thật cho bản trình diễn V8 khi có `mail.json`.

Địa chỉ mẫu (`.invalid`) không bao giờ ra Internet mà vào hộp thư nội bộ. Bản chạy trên máy giữ thêm một bản lưu, và
khi không nối được máy chủ thư thì vẫn coi là đã nhận để buổi trình diễn không đứng lại vì mất mạng.
"""
import logging
import smtplib
import time

from django.core.cache import cache
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.backends.filebased import EmailBackend as Mailbox
from django.core.mail.backends.smtp import EmailBackend as Smtp

from . import runtime as rt

logger = logging.getLogger(__name__)
RESERVED = ("invalid", "local", "localhost", "test", "example", "example.com", "example.net", "example.org")
# Ai cũng đăng ký được trên bản Internet, nên chặn trước khi hộp thư của chủ dự án chạm hạn mức của Gmail (500 thư/ngày).
LIMITS = ((3600, 60), (86400, 300))
PER_ADDRESS = ((3600, 10), (86400, 30))


class MailLimit(OSError):
    """Đã chạm trần số thư. Nơi gọi báo "chưa gửi được" như mọi lỗi gửi thư khác."""


def is_real(address: str) -> bool:
    domain = address.rsplit("@", 1)[-1].strip(" >").lower().rstrip(".")
    return "." in domain and not any(domain == name or domain.endswith("." + name) for name in RESERVED)


def spend(address: str) -> None:
    """Trừ một lượt gửi trong từng khung giờ, tính chung và tính riêng cho địa chỉ nhận."""
    for scope, limits in (("all", LIMITS), (address.strip().lower(), PER_ADDRESS)):
        for seconds, most in limits:
            key = f"v8mail:{seconds}:{int(time.time()) // seconds}:{scope}"
            cache.add(key, 0, seconds)
            if cache.incr(key) > most:
                raise MailLimit("Đã chạm giới hạn số thư.")


class Backend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent, down, server = 0, None, Smtp(fail_silently=False)
        keep_copy = not rt.ONLINE
        try:
            for message in email_messages:
                real = [address for address in message.recipients() if is_real(address)]
                try:
                    if real and down:
                        raise down
                    if real:
                        self.deliver(server, message, real)
                except (OSError, smtplib.SMTPException) as exc:
                    # Không ghi nội dung lỗi: máy chủ thư có thể nhắc lại địa chỉ hoặc thông tin đăng nhập.
                    logger.warning("Không gửi được thư thật: %s", type(exc).__name__)
                    if server.connection is None and not isinstance(exc, MailLimit):
                        down = exc  # Mất mạng: các thư sau trong cùng lượt không phải chờ thêm.
                    if not keep_copy:
                        if not self.fail_silently:
                            raise
                        continue
                if keep_copy or not real:
                    Mailbox(fail_silently=self.fail_silently).send_messages([message])
                sent += 1
        finally:
            server.close()
        return sent

    @staticmethod
    def deliver(server, message, real):
        if len(real) != len(message.recipients()):
            raise ValueError("Một thư không được gửi chung cho địa chỉ thật và địa chỉ mẫu.")
        for address in real:
            spend(address)
        server.open()
        if server.send_messages([message]) != 1:
            raise OSError("Máy chủ thư không nhận thư.")
