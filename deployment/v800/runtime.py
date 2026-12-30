"""Danh tính của bản trình diễn V8: thư mục, cổng, bí mật. Tách hẳn khỏi các bản demo và máy chủ khác."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARKER = "KMG_V800_DEMO"
# Bản diễn tập dùng thư mục và cổng khác để thử sao lưu, khôi phục mà không đụng bản đang trình bày.
REHEARSAL = os.environ.get("KMG_V800_REHEARSAL") == "1"
# Bản trên Internet cũng có thư mục, cổng và dữ liệu mẫu riêng. Người lạ thao tác không ảnh hưởng bản trình bày trên máy.
ONLINE = os.environ.get("KMG_V800_ONLINE") == "1"
if REHEARSAL and ONLINE:
    raise RuntimeError("Chỉ chọn một trong hai: bản diễn tập hoặc bản trên Internet")
HOST = "kmg-v8.vudz.workers.dev"
HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share") / "KMG" / (
    "demo-v800-rehearsal" if REHEARSAL else "demo-v800-online" if ONLINE else "demo-v800")
WEB, MYSQL, REDIS = (18801, 18981, 18971) if REHEARSAL else (18802, 18982, 18972) if ONLINE else (18800, 18980, 18970)
URL = f"http://localhost:{WEB}/"
SCHEMA = re.compile(r"kmg_v800_[0-9a-f]{12}")
STORAGE = re.compile(r"data-[0-9a-f]{12}")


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
        # Mã ngân hàng không tồn tại: ứng dụng ngân hàng sẽ từ chối mã QR này, không ai chuyển nhầm tiền thật.
        "BANK_BIN": "000000", "BANK_NAME": "Ngân hàng trình diễn", "BANK_ACCOUNT": "DEMO000000",
        "BANK_ACCOUNT_NAME": "TAI KHOAN TRINH DIEN", "SEPAY_API_KEY": "",
        "MUSIC_COACH_ENABLED": "1", "MUSIC_COACH_MODEL_PATH": str(hand_model) if hand_model.exists() else "", "PYTHONUTF8": "1",
    }
