"""Theo dõi bản kiểm thử, chỉ đọc. Không gửi thông báo và không lưu nội dung trả về."""
import argparse
from datetime import datetime, timezone
import http.client
import json
import re
import shutil
import sys

from deployment.v735.qa import PORT, ROOT


def probe(path):
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        if response.status != 200:
            return {}
        data = json.loads(response.read(4096))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, http.client.HTTPException):
        return {}
    finally:
        conn.close()


def alerts(state):
    messages = []
    if state["free_gib"] < 5:
        messages.append("Ổ đĩa sắp đầy. Kiểm tra nơi lưu trước khi tạo thêm backup.")
    if not state["live"]:
        messages.append("Web QA đang tắt. Kiểm tra launcher và log.")
    elif not state["identity"]:
        messages.append("Sai phiên bản. Dừng chuyển đổi và đối chiếu manifest.")
    elif not state["ready"]:
        messages.append("Chưa sẵn sàng. Kiểm tra kết nối MySQL và Redis QA.")
    if state["backup_age_hours"] is None:
        messages.append("Thiếu bằng chứng thời điểm backup.")
    elif state["backup_age_hours"] < 0 or state["backup_age_hours"] > 24:
        messages.append("Mốc backup bất thường hoặc quá 24 giờ. Xác minh snapshot.")
    return messages


def inspect(sha, backup_time=None):
    live = probe("/health/live/").get("ok") is True
    version = probe("/health/version/") if live else {}
    identity = version.get("commit") == sha and version.get("profile") == "MYSQL QA"
    ready = identity and probe("/health/ready/").get("ok") is True
    now = datetime.now(timezone.utc)
    age = None
    if backup_time is not None:
        if backup_time.tzinfo is None:
            raise ValueError("Backup timestamp needs an explicit time zone")
        age = (now - backup_time).total_seconds() / 3600
    state = dict(timestamp=now.isoformat(), live=live, identity=identity, ready=ready,
                 verified_sha=sha if identity else None, backup_age_hours=age,
                 free_gib=round(shutil.disk_usage(ROOT).free / (1024**3), 2))
    return {**state, "alerts": alerts(state)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--backup-time", type=datetime.fromisoformat,
                        help="Verified QA backup time in ISO 8601 including UTC offset")
    options = parser.parse_args()
    if not re.fullmatch("[a-f0-9]{40}", options.sha):
        parser.error("Full SHA required")
    result = inspect(options.sha, options.backup_time)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ready"] and not result["alerts"] else 1


if __name__ == "__main__":
    sys.exit(main())
