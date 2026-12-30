"""Dùng thử từng tính năng của bản trình diễn bằng trình duyệt thật: mở trang, gõ chữ, bấm nút, kiểm tra kết quả.

    python -m deployment.v800.feature_audit --out-dir D:/bao-cao [--only su-kien] [--forms D:/quet/BIEU_MAU.json]

Mỗi tính năng có một thao tác, một điều kiện đúng và một ảnh màn hình. `--forms` nhận danh sách biểu mẫu do `ui_audit`
ghi lại, để báo cáo nêu cả những biểu mẫu chưa được dùng thử. Bài này thay đổi rất nhiều dữ liệu, nên chỉ chạy trên bản
V8 trình diễn và chạy RESET_KMG_DEMO sau khi xong. Cần gói `playwright` và Google Chrome.
"""
import argparse
import importlib
import json
import os
import re
import struct
import subprocess
import sys
import threading
import time
import unicodedata
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from . import runtime as rt
from .flow_audit import SAMPLE_PDF, Flow
from .ui_audit import shape

AREAS = ("account", "events", "tickets", "work", "people", "finance", "programs", "community", "assistant", "system")
# Chữ của lập trình viên không được xuất hiện trước người dùng.
RAW = re.compile(r"\{\{|\}\}|\{%|%\}|\b(?:undefined|NaN|None|null|Traceback|RBAC|ACL|JSON|payload|endpoint|mock)\b"
                 r"|\b[A-Z]{3,}_[A-Z_]{2,}\b|<[a-z]+[ >]")
SAY = threading.Lock()

# Phiên đăng nhập do máy chủ cấp sẵn, vì trang đăng nhập chỉ nhận 20 lượt mỗi 5 phút từ một địa chỉ.
# Bản thân việc đăng nhập được kiểm tra riêng trong nhóm Tài khoản.
SESSIONS = """
import json, sys
import django
django.setup()
from django.conf import settings
from django.test import Client
from accounts.models import User
cookies = {}
for user in User.objects.filter(username__in=json.load(sys.stdin)):
    client = Client()
    client.force_login(user)
    cookies[user.username] = client.cookies[settings.SESSION_COOKIE_NAME].value
print(json.dumps([settings.SESSION_COOKIE_NAME, cookies]))
"""


def feature(title):
    """Đánh dấu một hàm là một tính năng. Hàm trả về một câu nói rõ đã kiểm tra được gì."""
    def mark(method):
        method.feature = title
        return method
    return mark


def plain(text) -> str:
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in text if not unicodedata.combining(c)).lower()).strip("-")


# Biểu mẫu kèm tệp không cho đọc nội dung đã gửi, nên ghi lại ngay lúc gửi.
SENT = """addEventListener('submit', e => {
  const f = e.target, b = e.submitter, field = f.querySelector('input[name=action]');
  if ((f.getAttribute('method') || '').toLowerCase() !== 'post') return;
  kmgSent(new URL(b?.getAttribute('formaction') || f.getAttribute('action') || location.href, location.href).href,
          field ? field.value : b?.name === 'action' ? b.value : '');
}, true)"""


class Area(Flow):
    """Một nhóm tính năng chạy lần lượt và dùng chung các phiên trình duyệt."""

    title = ""
    users: tuple[str, ...] = ()
    launch: tuple[str, ...] = ()

    def __init__(self, browser, out: Path, sessions):
        super().__init__(browser, out, sessions)
        self.results, self.posts, self.times, self.raw, self.current, self.used = [], set(), [], {}, None, []
        self.stamp = f"{self.stamp}{plain(self.title)[:2]}"

    # --- Theo dõi ---------------------------------------------------------------------------------
    def watch(self, page, user):
        super().watch(page, user)
        page.expose_function("kmgSent", lambda url, action: self.posts.add(f"{shape(url).split('?')[0]} {action}".strip()))
        page.add_init_script(SENT)
        page.on("request", self._sent)
        page.on("requestfinished", self._timed)

    def _sent(self, request):
        if request.method != "POST":
            return
        body = request.post_data_buffer or b""
        # Ô ẩn và nút bấm có thể cùng tên `action`; máy chủ nhận cả hai nên cả hai đều được tính là đã thử.
        actions = re.findall(rb'name="action"\r\n\r\n([\w-]+)|(?:^|&)action=([\w-]+)', body) or [(b"", b"")]
        for action in actions:
            self.posts.add(f"{shape(request.url).split('?')[0]} {(action[0] or action[1]).decode()}".strip())

    def _timed(self, request):
        if request.resource_type == "document" and request.timing["responseStart"] > 0:
            self.times.append((shape(request.url), round(request.timing["responseStart"] - request.timing["requestStart"], 1)))

    # --- Thao tác ---------------------------------------------------------------------------------
    def page(self, user="-", **kwargs):
        self.current = super().page(user, **kwargs)
        if user not in self.used:
            self.used.append(user)
        return self.current

    def open(self, page, path, status=200):
        self.current = super().open(page, path, status)
        for word in RAW.findall(page.locator("body").inner_text()):
            self.raw.setdefault(word, urlsplit(page.url).path)
        return page

    def go(self, user, path, status=200):
        before = self.current
        page = self.open(self.page(user), path, status)
        if status != 200 and before:
            self.current = before           # Ảnh của tính năng là trang dùng được, không phải trang từ chối vừa kiểm tra.
        return page

    def form(self, scope, action="", *, near=""):
        """Biểu mẫu có `action` này; `near` chọn biểu mẫu chứa đoạn chữ cho trước."""
        forms = scope.locator("form")
        if action:
            forms = forms.filter(has=scope.page.locator(f"[name=action][value='{action}']") if hasattr(scope, "page")
                                 else scope.locator(f"[name=action][value='{action}']"))
        if near:
            forms = forms.filter(has_text=near)
        assert forms.count(), f"Không có biểu mẫu {action or near or ''} trên {self.where(scope)}"
        return forms.first

    def where(self, scope):
        page = scope if hasattr(scope, "url") else scope.page
        return page.url.replace(self.base, "")

    def event_id(self, page, name):
        """Mã sự kiện của thẻ mang tên này trên trang đang mở."""
        cards = page.locator("article.ev-card").filter(has_text=name)
        assert cards.count(), f"Không thấy sự kiện {name} trên {self.where(page)}"
        return int(re.search(r"\d+", cards.first.locator("a[href^='/sukien/']").first.get_attribute("href"))[0])

    def tickets_tab(self, page):
        page.locator("[data-bs-target='#tab-tickets']").click()
        page.locator("#tab-tickets.show").wait_for()

    def reveal(self, target):
        """Mở các khung đang gập quanh phần tử này, như người dùng bấm vào tiêu đề của chúng."""
        for _ in range(4):
            if not target.evaluate("e => !!e.closest('details:not([open])')"):
                break
            closed = target.locator("xpath=ancestor::details[not(@open)]").first
            closed.locator("summary").first.click()
        folded = target.evaluate("e => e.closest('.collapse:not(.show)')?.id || ''")
        if folded:
            target.page.locator(f"[data-bs-target='#{folded}'], [href='#{folded}']").first.click()
            target.page.locator(f"#{folded}.show").wait_for()

    def fill(self, form, **fields):
        for name, value in fields.items():
            field = form.locator(f"[name='{name}']")
            assert field.count(), f"Biểu mẫu không có ô {name}"
            kind = field.first.evaluate("e => e.type")
            if kind.startswith("select"):
                wanted = value if isinstance(value, (list, tuple)) else [value]
                field.first.select_option([self.option(field.first, text) for text in wanted])
            elif kind in ("checkbox", "radio") and isinstance(value, bool):
                field.first.set_checked(value)
            elif kind in ("checkbox", "radio"):
                for text in value if isinstance(value, (list, tuple)) else [value]:
                    form.locator("label").filter(has_text=text).first.click()
            elif kind == "file":
                field.first.set_input_files(value)
            else:
                field.first.fill(str(value))
        return form

    def option(self, select, text):
        """Giá trị của lựa chọn có chữ này, hoặc có đúng mã này."""
        values = select.locator("option").evaluate_all(
            "(all, text) => all.filter(o => !o.disabled && (o.value === text || o.text.toLowerCase().includes(text.toLowerCase()))).map(o => o.value)",
            str(text))
        assert values, f"Không có lựa chọn “{text}” trong {select.get_attribute('name')}"
        return values[0]

    def send(self, form, button="", *, says="", refused=False):
        """Bấm nút gửi và đọc thông báo. Thông báo lỗi làm hỏng bài, trừ khi `refused` cho biết đó là điều cần thấy."""
        page = form.page
        buttons = form.locator("button:not([type=button]), input[type=submit]")
        target = buttons.filter(has_text=button).first if button else buttons.last
        self.reveal(target)
        self.submit(page, target)
        return self.told(page, says, refused=refused)

    def told(self, page, says="", *, refused=False):
        alerts = page.locator(".app-messages .alert, main .alert-danger, main .invalid-feedback:visible, main .errorlist")
        texts = [" ".join(text.split()) for text in alerts.all_inner_texts()]
        errors = page.locator(".app-messages .alert-danger, .app-messages .alert-warning, main .errorlist, main form .text-danger.small")
        problems = [" ".join(text.split()) for text in errors.all_inner_texts() if len(text.strip()) > 3]
        assert refused or not problems, f"Trang báo: {problems[0][:200]}"
        assert not refused or problems or texts, "Thao tác sai quy định nhưng trang không báo gì"
        if says:
            assert any(says.casefold() in text.casefold() for text in texts), f"Cần thấy “{says}”, trang báo {texts or 'không gì cả'}"
        return texts[0] if texts else ""

    def pdf(self) -> str:
        file = self.out / "chung-tu-mau.pdf"
        file.write_bytes(SAMPLE_PDF)
        return str(file)

    def picture(self) -> str:
        """Ảnh PNG 64x64 một màu, tự tạo nên không vướng bản quyền."""
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        file = self.out / "anh-mau.png"
        file.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 2, 0, 0, 0))
                         + chunk(b"IDAT", zlib.compress((b"\0" + b"\x5a\x3c\x96" * 64) * 64)) + chunk(b"IEND", b""))
        return str(file)

    def denied(self, user, *paths):
        for path in paths:
            page = self.go(user, path, 403)
            self.sees(page, "Không có quyền truy cập")

    # --- Chạy -------------------------------------------------------------------------------------
    def run(self):
        methods = [m for m in vars(type(self)).values() if hasattr(m, "feature")]
        for number, method in enumerate(methods, 1):
            self.used, started = [], time.perf_counter()
            image = f"{plain(self.title)}-{number:02d}-{plain(method.feature)[:50]}"
            try:
                note, status = method(self) or "", "PASS"
            except Exception as error:  # Một tính năng hỏng không che các tính năng sau.
                note, status = f"{type(error).__name__}: {str(error).splitlines()[0][:300]}", "FAIL"
                image = "loi-" + image
            try:
                self.shot(self.current, image)
            except Exception:
                image = ""
            self.results.append({
                "area": self.title, "feature": method.feature, "status": status, "note": note,
                "users": ["khách chưa đăng nhập" if u == "-" else u for u in self.used],
                "seconds": round(time.perf_counter() - started, 1), "image": f"{image}.jpg" if image else ""})
            with SAY:
                print(f"{status}  {self.title} · {method.feature}  ({self.results[-1]['seconds']}s)"
                      + (f"\n      {note}" if status == "FAIL" else ""), flush=True)


def sessions(users):
    done = subprocess.run([sys.executable, "-B", "-c", SESSIONS], input=json.dumps(sorted(users)), text=True, encoding="utf-8",
                          capture_output=True, cwd=rt.ROOT, env={**os.environ, **rt.environment(rt.active())})
    if done.returncode:
        raise SystemExit(done.stderr[-1500:])
    name, cookies = json.loads(done.stdout.splitlines()[-1])
    return {user: {"name": name, "value": value, "url": f"https://{rt.HOST}/" if rt.ONLINE else rt.URL, "secure": rt.ONLINE} for user, value in cookies.items()}


def run_area(area, out, cookies, channel):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as player:
        browser = player.chromium.launch(channel=channel, args=list(area.launch))
        run = area(browser, out, cookies)
        run.run()
        run.version = browser.version
        browser.close()
    return run


def report(out, runs, forms, channel):
    rows = [row for run in runs for row in run.results]
    failed = [row for row in rows if row["status"] != "PASS"]
    errors = [error for run in runs for error in run.errors]
    sent = set().union(*(run.posts for run in runs))
    # Ba Ban dùng chung một trang nên biểu mẫu của Ban nào cũng tính là một.
    same = lambda name: re.sub(r"(/ban/)[\w#-]+(?=/)", r"\1*", name)  # noqa: E731
    done = {same(name) for name in sent}
    untried = {name: info for name, info in forms.items() if same(name) not in done}
    times = sorted(ms for run in runs for _, ms in run.times)
    raw = {word: path for run in runs for word, path in run.raw.items()}
    p95 = times[int(len(times) * 0.95)] if times else 0
    (out / "KET_QUA.json").write_text(json.dumps({
        "run_at": datetime.now().isoformat(timespec="seconds"), "browser": f"{channel} {runs[0].version}",
        "features": rows, "page_errors": errors, "raw_words": raw, "pages": len(times),
        "server_ms": {"p50": times[len(times) // 2], "p95": p95, "max": times[-1]} if times else {},
        "forms_sent": sorted(sent), "forms_untried": untried}, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# Dùng thử từng tính năng · {datetime.now():%H:%M %d/%m/%Y}", "",
             f"{len(rows) - len(failed)}/{len(rows)} tính năng đạt. {len(errors)} lỗi trang. "
             f"{len(times)} lượt mở trang, máy chủ trả lời P95 {p95:.0f} ms."]
    if forms:
        lines.append(f"Đã gửi {len(forms) - len(untried)}/{len(forms)} biểu mẫu nhìn thấy trên các trang.")
    for run in runs:
        lines += ["", f"## {run.title}", "", "| Tính năng | Tài khoản | Đã kiểm tra | Kết quả | Ảnh |", "|---|---|---|---|---|"]
        lines += [f"| {r['feature']} | {', '.join(r['users'])} | {r['note'].replace('|', '/')} | {'Đạt' if r['status'] == 'PASS' else 'Hỏng'}"
                  f" | {r['image']} |" for r in run.results]
    if untried:
        lines += ["", "## Biểu mẫu chưa dùng thử", ""]
        lines += [f"- {name}: nút “{info['button']}” tại {info['page']}" for name, info in untried.items()]
    if raw:
        lines += ["", "## Chữ kỹ thuật nhìn thấy trên trang", ""] + [f"- `{word}` tại {path}" for word, path in sorted(raw.items())]
    lines += ["", "## Lỗi trang", ""] + [f"- {e}" for e in errors[:40]] if errors else []
    (out / "KET_QUA.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(*lines[2:4], *(f"HỎNG  {r['area']} · {r['feature']}: {r['note']}" for r in failed), *errors[:15], sep="\n")
    return 1 if failed or errors else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--only", nargs="*", default=AREAS, choices=AREAS)
    parser.add_argument("--forms", type=Path, help="Tệp BIEU_MAU.json do ui_audit ghi.")
    parser.add_argument("--channel", default="chrome", help="chrome hoặc msedge")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    areas = [importlib.import_module(f"deployment.v800.features.{name}").Features for name in args.only]
    cookies = sessions({user for area in areas for user in area.users})
    # Mỗi nhóm một trình duyệt. Bốn nhóm một lúc là vừa sức máy cá nhân.
    with ThreadPoolExecutor(4) as pool:
        runs = list(pool.map(lambda area: run_area(area, args.out_dir, cookies, args.channel), areas))
    forms = json.loads(args.forms.read_text(encoding="utf-8")) if args.forms else {}
    return report(args.out_dir, runs, forms, args.channel)


if __name__ == "__main__":
    sys.exit(main())
