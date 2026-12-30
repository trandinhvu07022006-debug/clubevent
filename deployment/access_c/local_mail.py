"""Lấy mật khẩu gửi thư của bản trình diễn từ cửa sổ Windows riêng, không qua tham số dòng lệnh."""
import getpass
import sys
import warnings


def app_password(env):
    value = env.pop("KMG_GMAIL_APP_PASSWORD", "")
    if not value and env.get("KMG_GMAIL_INTERACTIVE") == "1":
        if not sys.stdin.isatty():
            raise RuntimeError("Gmail requires an interactive terminal")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass("Gmail App Password (hidden): ")
    value = value.replace(" ", "")
    if len(value) != 16 or not value.isascii() or not value.isalnum():
        raise RuntimeError("Missing or invalid Gmail App Password")
    return value

def stored_mail(folder):
    """Chỉ dùng thông tin đăng nhập DPAPI hiện tại của chủ máy, đã thử với SMTP."""
    import hashlib
    credential = folder / "gmail-credential.xml"
    marker = folder / "gmail-approved.sha256"
    if not marker.exists() or not credential.exists():
        return None
    content = credential.read_bytes()
    if hashlib.sha256(content).hexdigest() != marker.read_text("ascii").strip():
        return None
    return read_credential(content)


def read_credential(content):
    """Chỉ đọc PSCredential của bản trình diễn do người dùng Windows hiện tại xuất ra."""
    import ctypes as ct
    import xml.etree.ElementTree as ET

    class Blob(ct.Structure):
        _fields_ = [("size", ct.c_uint32), ("data", ct.c_void_p)]

    root = ET.fromstring(content)
    sender = root.find(".//{*}S[@N='UserName']").text.strip().casefold()
    raw = bytes.fromhex(root.find(".//{*}SS[@N='Password']").text)
    buffer = ct.create_string_buffer(raw)
    encrypted = Blob(len(raw), ct.addressof(buffer))
    clear = Blob()
    if not ct.windll.crypt32.CryptUnprotectData(
            ct.byref(encrypted), None, None, None, None, 1, ct.byref(clear)):
        raise RuntimeError("Gmail credential unavailable for current Windows user")
    try:
        value = ct.string_at(clear.data, clear.size).decode("utf-16-le")
        return sender, app_password({"KMG_GMAIL_APP_PASSWORD": value})
    finally:
        ct.memset(clear.data, 0, clear.size)
        ct.windll.kernel32.LocalFree(ct.c_void_p(clear.data))
