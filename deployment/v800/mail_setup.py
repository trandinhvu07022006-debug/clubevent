"""Bật hoặc tắt gửi thư thật cho V8. Dùng `trinh-dien/CAI_THU_THAT.bat`.

Mật khẩu chỉ ghi vào `mail.json` trong thư mục riêng của từng bản, sau khi máy chủ thư đã chấp nhận nó.
"""
import argparse
import getpass
import json
import os
import re
import smtplib
import ssl
import subprocess
import sys
from email.message import EmailMessage

from . import runtime as rt

TARGETS = ("", "ONLINE")  # hồ sơ CLB và hồ sơ diễn tập không gửi thư thật
HOSTS = {"gmail.com": "smtp.gmail.com", "googlemail.com": "smtp.gmail.com"}


def build(user: str, password: str, host="") -> dict:
    user = user.strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", user):
        raise SystemExit("[LỖI] Địa chỉ email không hợp lệ.")
    host = host or HOSTS.get(user.rsplit("@", 1)[1].lower(), "smtp.gmail.com")
    if host == "smtp.gmail.com":
        password = re.sub(r"\s", "", password)
        if not re.fullmatch(r"[a-z]{16}", password):
            raise SystemExit("[LỖI] Gmail cần Mật khẩu ứng dụng gồm 16 chữ cái, không phải mật khẩu đăng nhập. "
                             "Tạo tại https://myaccount.google.com/apppasswords")
    return {"host": host, "port": 587, "user": user, "password": password, "sender": f"KMG Club <{user}>"}


def verify(mail: dict) -> None:
    """Đăng nhập thử và gửi một thư tới chính hộp thư đó."""
    note = EmailMessage()
    note["Subject"], note["From"], note["To"] = "[KMG Club] Thư thử", mail["sender"], mail["user"]
    note.set_content("KMG WEB V8 đã gửi được thư thật bằng hộp thư này.")
    try:
        with smtplib.SMTP(mail["host"], mail["port"], timeout=15) as server:
            server.starttls(context=ssl.create_default_context())
            server.login(mail["user"], mail["password"])
            server.send_message(note)
    except smtplib.SMTPAuthenticationError as exc:
        raise SystemExit("[LỖI] Máy chủ thư từ chối tài khoản hoặc mật khẩu. Chưa thay đổi gì.") from exc
    except (OSError, smtplib.SMTPException) as exc:
        raise SystemExit(f"[LỖI] Chưa gửi được thư thử ({type(exc).__name__}). Chưa thay đổi gì.") from exc


def installed():
    return [name for name in TARGETS if (rt.BASE / rt.PROFILES[name][0] / "runtime.json").exists()]


def save(mail: dict | None) -> None:
    for name in installed():
        target = rt.BASE / rt.PROFILES[name][0] / "mail.json"
        if mail is None:
            target.unlink(missing_ok=True)
            continue
        staged = target.with_name("mail.json.new")
        staged.write_text(json.dumps(mail, ensure_ascii=False, indent=1), encoding="utf-8")
        staged.replace(target)


def restart(name: str) -> None:
    """Mở lại riêng trang web để nhận cấu hình mới; MySQL, Redis và dữ liệu giữ nguyên."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("KMG_V800_")}
    if name:
        env[f"KMG_V800_{name}"] = "1"
    code = "from deployment.v800 import demo; demo.start_services(); demo.stop_web(); demo.start()"
    if subprocess.run([sys.executable, "-B", "-c", code], cwd=rt.ROOT, env=env, stdin=subprocess.DEVNULL).returncode:
        raise SystemExit(f"[LỖI] Chưa mở lại được bản {name or 'trên máy'}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--off", action="store_true", help="Tắt gửi thư thật và xóa mật khẩu đã lưu.")
    parser.add_argument("--stdin", action="store_true", help="Đọc địa chỉ và mật khẩu từ hai dòng nhập, không hỏi trên màn hình.")
    args = parser.parse_args()
    if args.off:
        save(None)
    else:
        if args.stdin:
            user, password = (sys.stdin.readline() for _ in range(2))
        else:
            user = input("Địa chỉ Gmail dùng để gửi: ")
            password = getpass.getpass("Mật khẩu ứng dụng 16 chữ (không hiện khi gõ): ")
        mail = build(user, password.strip())
        verify(mail)
        print("Đã gửi thư thử tới chính hộp thư đó.", flush=True)
        save(mail)
    for name in installed():
        restart(name)
    print("Đã tắt gửi thư thật." if args.off else "Đã bật gửi thư thật cho bản trên máy và bản Internet.")


if __name__ == "__main__":
    main()
