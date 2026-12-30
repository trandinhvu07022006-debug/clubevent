"""Quét giao diện bản trình diễn V8 bằng trình duyệt thật: mỗi vai trò, mỗi liên kết nhìn thấy, sáu cỡ màn hình.

    python -m deployment.v800.ui_audit --out-dir D:/bao-cao

Chỉ mở trang, không gửi biểu mẫu nào ngoài đăng nhập. `BIEU_MAU.json` liệt kê mọi biểu mẫu nhìn thấy, để bài
`feature_audit` biết còn tính năng nào chưa dùng thử. `--axe` nhận tệp axe.min.js để chấm thêm khả năng tiếp cận
theo WCAG 2.1 mức A và AA. Cần gói `playwright` và Google Chrome.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

from . import runtime as rt
from .flow_audit import private

ROLES = ("khach-vang-lai", "quantri", "chunhiem", "phocn.sukien", "covan", "tb.chuyenmon", "pb.kythuat", "nc.truyenthong",
         "thuquy", "btc.checkin", "btc.thanhtoan", "thanhvien", "baoluu", "cuuthanhvien", "khach", "ungvien")
SIZES = ((360, 800), (390, 844), (844, 390), (768, 1024), (1366, 768), (1920, 1080))
SKIP = re.compile(r"logout|dang-xuat|dangxuat|/static/|/media/|^/admin|\.ics|export|xuat|csv|/qr|tai-xuong|download|markdown|/tep")

INSPECT = """() => {
  const out = [], vw = innerWidth, seen = new Set();
  const shown = e => e.checkVisibility({visibilityProperty: true, opacityProperty: true}) && e.getClientRects().length;
  const name = e => (e.getAttribute('aria-label') || e.innerText || e.title || e.id || e.className || e.tagName).toString().trim().slice(0, 50);
  const add = (kind, text) => { if (!seen.has(kind + text)) { seen.add(kind + text); out.push(kind + ': ' + text); } };
  if (document.documentElement.scrollWidth > vw + 1) {
    const wide = [...document.querySelectorAll('main *, header *')].filter(e => shown(e) && e.getBoundingClientRect().right > vw + 1);
    add('Tràn ngang', (document.documentElement.scrollWidth - vw) + 'px, ' + wide.slice(0, 3).map(name).join(' | '));
  }
  const bars = [...document.querySelectorAll('.app-wordmark img, .app-wordmark strong, .app-search, .app-actions .app-action, .app-primary .app-tab')]
    .filter(e => shown(e) && !e.closest('.dropdown-menu'));
  bars.forEach((a, i) => bars.slice(i + 1).forEach(b => {
    const p = a.getBoundingClientRect(), q = b.getBoundingClientRect();
    if (Math.min(p.right, q.right) - Math.max(p.left, q.left) > 1 && Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) > 1)
      add('Đè nhau ở đầu trang', name(a) + ' / ' + name(b));
  }));
  const ids = {};
  for (const e of document.querySelectorAll('[id]')) ids[e.id] = (ids[e.id] || 0) + 1;
  for (const id in ids) if (ids[id] > 1) add('Trùng id', id);
  for (const e of document.querySelectorAll('img')) if (shown(e) && e.complete && !e.naturalWidth) add('Ảnh hỏng', e.getAttribute('src'));
  const controls = [...document.querySelectorAll('main :is(a[href], button, input:not([type=hidden]), select, textarea)')].filter(shown);
  for (const e of controls) {
    const box = e.getBoundingClientRect(), field = e.matches('input, select, textarea');
    if ((field || !(e.innerText || '').trim()) && !e.getAttribute('aria-label') && !e.title && !e.placeholder && !e.getAttribute('aria-labelledby')
        && !(field && (e.labels?.length || e.type === 'submit')) && !e.querySelector('img[alt]:not([alt=""]), title'))
      add('Thiếu tên cho trình đọc màn hình', e.outerHTML.slice(0, 110));
    if (e.matches('.btn, button') && e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX !== 'visible') add('Chữ bị cắt', name(e));
    if (vw < 600 && e.matches('.btn, button, select') && box.height < 36) add('Nút quá nhỏ trên điện thoại', name(e) + ' cao ' + Math.round(box.height));
  }
  return out;
}"""

# Cuộn từng điều khiển vào giữa màn hình rồi hỏi trình duyệt: bấm vào đó thì trúng cái gì?
COVERED = """() => {
  const out = [];
  scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'});
  const all = [...document.querySelectorAll('main :is(a[href], button, input:not([type=hidden]), select, textarea)')]
    .filter(e => e.checkVisibility({visibilityProperty: true}) && e.getClientRects().length && !e.closest('.modal, .dropdown-menu, .offcanvas'));
  for (const e of all.slice(-4)) {
    const r = e.getClientRects()[0], x = r.x + r.width / 2, y = r.y + r.height / 2;
    if (x < 0 || x > innerWidth || y < 0 || y > innerHeight) continue;
    const hit = document.elementFromPoint(x, y);
    if (hit && !e.contains(hit) && !hit.contains(e) && !hit.closest('label, header'))
      out.push('Bị che khi cuộn hết trang: ' + (e.innerText || e.getAttribute('aria-label') || e.name || e.tagName).trim().slice(0, 40)
        + ' bởi ' + (hit.className || hit.tagName).toString().slice(0, 50));
  }
  return out;
}"""

# Mỗi nút gửi của mỗi biểu mẫu: đường dẫn nhận, giá trị `action`, chữ trên nút.
FORMS = """() => [...document.querySelectorAll('form')].filter(f => f.method === 'post').flatMap(f => {
  const fixed = f.querySelector('input[type=hidden][name=action]')?.value || '';
  return [...f.elements].filter(e => e.type === 'submit').map(b => [
    new URL(f.getAttribute('action') || location.pathname, location.href).pathname, b.name === 'action' ? b.value : fixed, (b.innerText || b.getAttribute('aria-label') || '').trim().slice(0, 50)]);
})"""


AXE = """async () => {
  const found = await axe.run(document, {runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'], resultTypes: ['violations']});
  return found.violations.map(v => `axe ${v.impact} ${v.id}: ${v.nodes.length} chỗ, ` + v.nodes[0].target.join(' ').slice(0, 90)
    + (v.nodes[0].any[0]?.data?.contrastRatio ? ` tương phản ${v.nodes[0].any[0].data.contrastRatio}` : ''));
}"""


def password(username) -> str:
    text = (rt.HOME / "TAI_KHOAN_TRINH_DIEN.txt").read_text(encoding="utf-8")
    common, admin = re.findall(r"^[^:\n]*[Mm]ật khẩu[^:\n]*: (\S+)$", text, re.M)[:2]
    return admin if username == "quantri" else common


def shape(path) -> str:
    """Các trang cùng mẫu chỉ khác mã số được coi là một."""
    parts = urlsplit(path)
    return re.sub(r"[0-9a-f]{8}-[0-9a-f-]{27}|[A-Z0-9]{6,}|\d+", "#", parts.path) + "?" + "&".join(sorted(re.findall(r"(\w+)=", parts.query)))


def audit(role, out_dir, limit, shots, axe):
    from playwright.sync_api import sync_playwright

    base, pages, problems, forms = rt.URL.rstrip("/"), 0, [], {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_context(viewport={"width": 1366, "height": 768}, reduced_motion="reduce").new_page()
        noise = []
        page.on("console", lambda m: noise.append(f"Lỗi trình duyệt: {m.text[:160]}") if m.type == "error" else None)
        page.on("pageerror", lambda e: noise.append(f"Lỗi JavaScript: {str(e)[:160]}"))
        page.on("response", lambda r: noise.append(f"HTTP {r.status}: {urlsplit(r.url).path}")
                if r.status >= 400 and not r.request.is_navigation_request() else None)
        start = "/"
        if role != "khach-vang-lai":
            page.goto(base + "/taikhoan/dangnhap/")
            page.fill('input[name="username"]', role)
            page.fill('input[name="password"]', password(role))
            page.press('input[name="password"]', "Enter")
            page.wait_for_load_state("load")
            if "/dangnhap" in page.url:
                raise SystemExit(f"{role}: không đăng nhập được")
            start = "/tong-quan/"
        queue, known = deque([start]), {shape(start)}
        while queue and pages < limit:
            path = queue.popleft()
            noise.clear()
            page.set_viewport_size({"width": 1366, "height": 768})
            response = page.goto(base + path, wait_until="load")
            pages += 1
            if not response or response.status >= 400:
                problems.append([path, 0, f"Trang trả về {response and response.status}"])
                continue
            found = page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.href)")
            for href in found:
                parts = urlsplit(href)
                target = parts.path + (f"?{parts.query}" if parts.query else "")
                if href.startswith(base + "/") and not SKIP.search(target) and shape(target) not in known:
                    known.add(shape(target))
                    queue.append(target)
            for target, action, label in page.evaluate(FORMS):
                forms.setdefault(f"{shape(target).rstrip('?')} {action}".strip(), [label, path])
            for width, height in SIZES:
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_timeout(60)
                problems += [[path, width, text] for text in page.evaluate(INSPECT)]
                if shots:
                    slug = re.sub(r"\W+", "_", path).strip("_") or "trang_chu"
                    page.screenshot(path=str(out_dir / "anh" / role / f"{slug[:70]}__{width}.jpg"), type="jpeg", quality=60, full_page=width < 600,
                                    mask=private(page), mask_color="#c9d3e2")
                if width < 600:
                    problems += [[path, width, text] for text in page.evaluate(COVERED)]
                if axe and width in (360, 1366):
                    page.evaluate(axe)
                    problems += [[path, width, text] for text in page.evaluate(AXE)]
            problems += [[path, 0, text] for text in dict.fromkeys(noise)]
        browser.close()
    return {"role": role, "pages": pages, "problems": problems, "forms": forms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--roles", nargs="*", default=ROLES)
    parser.add_argument("--limit", type=int, default=120, help="Số trang tối đa cho mỗi vai trò.")
    parser.add_argument("--shots", action="store_true", help="Lưu ảnh từng trang.")
    parser.add_argument("--axe", type=Path, help="Đường dẫn tới axe.min.js.")
    parser.add_argument("--one", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.one:
        result = audit(args.one, args.out_dir, args.limit, args.shots, args.axe and args.axe.read_text(encoding="utf-8"))
        (args.out_dir / f"{args.one}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    began, waiting, running, failed = time.time(), list(args.roles), [], []
    while waiting or running:
        while waiting and len(running) < 8:
            role = waiting.pop(0)
            command = [sys.executable, "-B", "-m", "deployment.v800.ui_audit", "--out-dir", str(args.out_dir), "--limit", str(args.limit), "--one", role]
            running.append((role, subprocess.Popen(command + ["--shots"] * args.shots + (["--axe", str(args.axe)] if args.axe else []), env={**os.environ, "PYTHONUTF8": "1"})))
        time.sleep(0.3)
        failed += [role for role, process in running if process.poll()]
        running = [(role, process) for role, process in running if process.poll() is None]
    grouped, forms, pages = {}, {}, 0
    for role in args.roles:
        if role in failed:
            continue
        result = json.loads((args.out_dir / f"{role}.json").read_text(encoding="utf-8"))
        pages += result["pages"]
        for form, (label, path) in result["forms"].items():
            forms.setdefault(form, {"button": label, "page": path, "roles": []})["roles"].append(role)
        for path, width, text in result["problems"]:
            grouped.setdefault((shape(path), text), [path, set(), set()])
            grouped[shape(path), text][1].add(role)
            grouped[shape(path), text][2].add(width)
    (args.out_dir / "BIEU_MAU.json").write_text(json.dumps(dict(sorted(forms.items())), ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"Đã mở {pages} trang với {len(args.roles)} vai trò trong {time.time() - began:.0f} giây. {len(grouped)} vấn đề khác nhau, "
             f"{len(forms)} biểu mẫu khác nhau."]
    lines += [f"- {text} | {path} | {', '.join(sorted(roles)[:4])} | {sorted(widths)}" for (_, text), (path, roles, widths) in sorted(grouped.items(), key=lambda x: x[0][1])]
    lines += [f"- Vai trò {role} không quét được" for role in failed]
    (args.out_dir / "KET_QUA.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    raise SystemExit(1 if grouped or failed else 0)


if __name__ == "__main__":
    main()
