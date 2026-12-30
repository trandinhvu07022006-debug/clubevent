"""Danh tính của bản trình diễn V8: thư mục, cổng, bí mật. Tách hẳn khỏi các bản demo và máy chủ khác."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Dữ liệu chạy nằm cùng ổ đĩa với mã nguồn (máy của CLB là D:\KMG), không nằm trong hồ sơ người dùng ở ổ C.
BASE = Path(ROOT.anchor) / "KMG" if os.name == "nt" else Path.home() / ".local/share/KMG"
# Mỗi hồ sơ có thư mục, cổng, MySQL và Redis riêng: (thư mục, web, MySQL, Redis, đuôi tên tệp .bat).
PROFILES = {
    "": ("demo-v800", 18800, 18980, 18970, "DEMO"),
    # Bản diễn tập để thử sao lưu, khôi phục mà không đụng bản đang trình bày.
    "REHEARSAL": ("demo-v800-rehearsal", 18801, 18981, 18971, "DEMO"),
    # Bản trên Internet: người lạ thao tác không ảnh hưởng bản trình bày trên máy.
    "ONLINE": ("demo-v800-online", 18802, 18982, 18972, "ONLINE"),
    # Danh sách thành viên thật của CLB. Chỉ mở trên máy này, không có dữ liệu mẫu và không có lệnh đặt lại.
    "CLUB": ("clb-v800", 18803, 18983, 18973, "CLB"),
}
_chosen = [name for name in PROFILES if name and os.environ.get(f"KMG_V800_{name}") == "1"]
if len(_chosen) > 1:
    raise RuntimeError("Chỉ chọn một hồ sơ: " + ", ".join(_chosen))
PROFILE = _chosen[0] if _chosen else ""
REHEARSAL, ONLINE, CLUB = (PROFILE == name for name in ("REHEARSAL", "ONLINE", "CLUB"))
# Bản sao lưu ghi kèm dấu này, nên không khôi phục nhầm dữ liệu mẫu vào hồ sơ CLB hoặc ngược lại.
MARKER = "KMG_V800_CLUB" if CLUB else "KMG_V800_DEMO"
HOST = "kmg-v8.vudz.workers.dev"
_folder, WEB, MYSQL, REDIS, TOOLS = PROFILES[PROFILE]
HOME = BASE / _folder
URL = f"http://localhost:{WEB}/"
SCHEMA = re.compile(r"kmg_v800_[0-9a-f]{12}")
STORAGE = re.compile(r"data-[0-9a-f]{12}")


# Tài khoản nhận tiền của chủ dự án, đặt ngoài Git: {"bank", "bin", "account", "name", "owner_verified": true}.
RECIPIENT = BASE / "payment-recipient.json"


def recipient() -> dict:
    """Biến ngân hàng cho trang thanh toán. Thiếu hoặc sai tệp thì trang ẩn mã QR, không hiện mã giả."""
    if REHEARSAL:  # Kiểm thử tự động chụp nhiều ảnh màn hình: dùng mã ngân hàng không tồn tại để không lộ tài khoản thật.
        return {"BANK_BIN": "000000", "BANK_NAME": "Ngân hàng kiểm thử", "BANK_ACCOUNT": "TEST000000",
                "BANK_ACCOUNT_NAME": "TAI KHOAN KIEM THU"}
    try:
        data = json.loads(RECIPIENT.read_text(encoding="utf-8-sig"))
        found = {"BANK_BIN": data["bin"], "BANK_NAME": data["bank"], "BANK_ACCOUNT": data["account"],
                 "BANK_ACCOUNT_NAME": data["name"]}
        if (data["owner_verified"] is True and all(isinstance(v, str) and v.strip() for v in found.values())
                and re.fullmatch(r"\d{6}", found["BANK_BIN"]) and re.fullmatch(r"[0-9A-Z]{6,19}", found["BANK_ACCOUNT"])):
            return found
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return dict.fromkeys(("BANK_BIN", "BANK_NAME", "BANK_ACCOUNT", "BANK_ACCOUNT_NAME"), "")


def read(name="runtime.json") -> dict:
    return json.loads((HOME / name).read_text(encoding="utf-8"))


def write(name: str, value: dict) -> None:
    """Thay tệp trong một bước để mất điện giữa chừng không để lại cấu hình dở dang."""
    staged = HOME / f"{name}.new"
    staged.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    staged.replace(HOME / name)


def active() -> dict:
    data = read()
    if data.get("marker") != MARKER or not SCHEMA.fullmatch(data["schema"]) or not STORAGE.fullmatch(data["storage"]):
        raise RuntimeError("Hồ sơ bản trình diễn không hợp lệ")
    return data


def environment(data: dict, *, admin=False) -> dict:
    """Biến môi trường cho Django. `admin` chỉ dùng khi tạo bảng và dựng dữ liệu."""
    secrets = read("private.json")
    folder = HOME / data["storage"]
    hand_model = HOME / "hand_landmarker.task"
    site = f"https://{HOST}" if ONLINE else URL.rstrip("/")
    return {
        "KMG_ENV_FILE": "", "KMG_V800_MARKER": MARKER, "DJANGO_SETTINGS_MODULE": "deployment.v800.settings",
        "KMG_ENV": "staging", "DEBUG": "0", "USE_HTTPS": "1" if ONLINE else "0", "TRUST_PROXY_HEADERS": "0", "ALLOW_DEMO_SEED": "0",
        "DB_ENGINE": "mysql", "DB_HOST": "127.0.0.1", "DB_PORT": str(MYSQL), "DB_NAME": data["schema"],
        "DB_USER": "root" if admin else data["schema"], "DB_PASSWORD": secrets["root"] if admin else data["password"],
        "DATABASE_URL": "", "CACHE_URL": f"redis://:{secrets['cache']}@127.0.0.1:{REDIS}/1",
        "SECRET_KEY": secrets["secret"], "CERT_SIGNING_KEY": secrets["cert"], "CHAT_MASTER_KEK": secrets["chat"],
        "MEDIA_ROOT": str(folder / "media"), "PRIVATE_VAULT_ROOT": str(folder / "vault"), "LOG_ROOT": str(HOME / "logs"),
        "SITE_URL": site, "ALLOWED_HOSTS": HOST if ONLINE else "localhost,127.0.0.1",
        "CSRF_TRUSTED_ORIGINS": site, "SCHEDULER_STATUS_PATH": str(HOME / "scheduler.json"),
        # Trợ lý chạy hoàn toàn trên máy, không gọi dịch vụ tính phí.
        "AI_PROVIDER": "mock", "AI_API_KEY": "", "AI_FALLBACK_PROVIDER": "", "AI_ALLOW_EXTERNAL_PROVIDERS": "0",
        # Không nối webhook ngân hàng: tiền vào tài khoản phải do người phụ trách đối chiếu sao kê rồi xác nhận.
        **recipient(), "SEPAY_API_KEY": "",
        "MUSIC_COACH_LIVE_ENABLED": "1", "MUSIC_COACH_LIVE_ASSETS": str(BASE / "tools/coach-live"),
        "MUSIC_COACH_ENABLED": "1", "MUSIC_COACH_MODEL_PATH": str(hand_model) if hand_model.exists() else "", "PYTHONUTF8": "1",
    }
