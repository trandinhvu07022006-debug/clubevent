"""Nhiều người đặt cùng một loại vé trong cùng một lúc qua HTTP, chỉ trên bản diễn tập V8.

    set KMG_V800_REHEARSAL=1
    python -B -m deployment.v800.race_audit --out-dir ket-qua

Tạo một sự kiện thử có 5 chỗ, 24 tài khoản mẫu bấm đặt cùng lúc, rồi đếm vé trong cơ sở dữ liệu.
Chạy RESET_KMG_DEMO sau khi xong.
"""
import argparse
import json
import re
import subprocess
import sys
import threading
from collections import Counter
from datetime import datetime
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import demo, runtime as rt

QUOTA = 5
SETUP = """
import json
from datetime import timedelta
from django.conf import settings
from django.test import Client
from django.utils import timezone
from accounts.models import User
from events.models import Event, TicketType
event = Event.objects.get(name__icontains="ACOUSTIC NIGHT", status="OPEN")
event.pk, event.name, event.capacity = None, "THỬ ĐẶT VÉ ĐỒNG THỜI", 100
event.starts_at = timezone.now() + timedelta(days=9)
event.ends_at, event.register_deadline = event.starts_at + timedelta(hours=2), event.starts_at - timedelta(days=1)
event.save()
kind = TicketType.objects.create(event=event, name="Vé ít chỗ", price=50000, quota=%d)
sessions = {}
for prefix in ("tv", "khach"):
    for user in User.objects.filter(username__startswith=prefix, is_active=True)[:12]:
        client = Client(); client.force_login(user)
        sessions[user.username] = client.cookies[settings.SESSION_COOKIE_NAME].value
print("KQ" + json.dumps([event.pk, kind.pk, settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME, sessions]))
""" % QUOTA
COUNT = """
import json
from collections import Counter
from registrations.models import Ticket
rows = Ticket.objects.filter(ticket_type_id=%d)
print("KQ" + json.dumps({"status": Counter(rows.values_list("status", flat=True)), "people": rows.values("user").distinct().count(),
                         "codes": rows.values("code").distinct().count(), "tickets": rows.count()}))
"""


class Stay(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def shell(code):
    done = subprocess.run([sys.executable, "-B", "manage.py", "shell", "-c", code], cwd=rt.ROOT, env=demo.django_env(rt.active()),
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(done.stdout.split("KQ", 1)[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    out = parser.parse_args().out_dir
    if not rt.REHEARSAL:
        raise SystemExit("Chỉ chạy trên bản diễn tập: đặt KMG_V800_REHEARSAL=1")
    base, opener, answers = rt.URL.rstrip("/"), build_opener(Stay), []
    event, kind, session_name, csrf_name, sessions = shell(SETUP)
    start = threading.Barrier(len(sessions), timeout=30)

    def book(session):
        cookie = f"{session_name}={session}"
        with opener.open(Request(f"{base}/sukien/{event}/", headers={"Cookie": cookie})) as page:
            html = page.read().decode()
            token = SimpleCookie(page.headers["Set-Cookie"])[csrf_name].value
        form = re.search(r'<form[^>]*action="(/ve/dangky/[^"]*)".*?</form>', html, re.S)
        fields = dict(re.findall(r'<input[^>]*type="hidden"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', form[0]))
        fields |= {name: kind for name in re.findall(r'name="(ticket[^"]*)"', form[0])} | {"quantity": 1}
        start.wait()
        try:
            opener.open(Request(base + form[1], urlencode(fields).encode(),
                                {"Cookie": f"{cookie}; {csrf_name}={token}", "Referer": base}))
        except HTTPError as reply:      # Trả lời bình thường là chuyển hướng.
            answers.append(f"{reply.code} {reply.headers.get('Location', '')}")

    threads = [threading.Thread(target=book, args=[session]) for session in sessions.values()]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    found = shell(COUNT % kind)
    passed = len(answers) == len(sessions) and found["tickets"] == found["people"] == found["codes"] == QUOTA
    result = {"run_at": datetime.now().isoformat(timespec="seconds"), "requests": len(sessions), "quota": QUOTA,
              "answers": Counter(answers), "database": found, "passed": passed}
    out.mkdir(parents=True, exist_ok=True)
    (out / "DAT_VE_DONG_THOI.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    raise SystemExit(not passed)


if __name__ == "__main__":
    main()
