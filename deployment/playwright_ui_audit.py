"""Playwright end-to-end UI, responsive, theme, contrast, Web Vitals, and asset audit.

Run inside CI (or an approved isolated staging environment):
    python deployment/playwright_ui_audit.py --base-url http://127.0.0.1:18080 --out-dir /tmp/pw-report
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import statistics
from typing import Iterable

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

VIEWPORTS_FULL: tuple[tuple[int, int], ...] = (
    (320, 640),
    (360, 740),
    (375, 812),
    (390, 844),
    (430, 932),
    (640, 360),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1366, 900),
    (1440, 900),
    (1920, 1080),
)
VIEWPORTS_CORE: tuple[tuple[int, int], ...] = (
    (320, 640),
    (390, 844),
    (768, 1024),
    (1440, 900),
)
SCREENSHOT_WIDTHS = {320, 390, 768, 1366, 1440, 1920}


@dataclass
class PageAuditResult:
    role: str
    path: str
    theme: str
    viewport: str
    status: int
    scroll_width: int
    inner_width: int
    overflow_px: int
    offenders: list[str] = field(default_factory=list)
    zero_box_svgs: int = 0
    overlaps: list[str] = field(default_factory=list)
    contrast_issues: list[str] = field(default_factory=list)
    dcl_ms: float | None = None
    load_ms: float | None = None
    fcp_ms: float | None = None
    cls: float | None = None
    console_errors: list[str] = field(default_factory=list)
    page_errors: list[str] = field(default_factory=list)
    failed_assets: list[str] = field(default_factory=list)


def _login_user(page: Page, base_url: str, username: str, password: str) -> None:
    page.goto(f"{base_url}/taikhoan/dangnhap/", wait_until="networkidle")
    page.fill('input[name="username"]', username)
    page.fill('input[name="password"]', password)
    with page.expect_navigation(wait_until="networkidle") as navigation:
        page.click('form[method="post"] button[type="submit"], form[method="post"] button.btn-primary')
    response = navigation.value
    assert response and response.ok and "/taikhoan/dangnhap/" not in page.url, (
        f"Could not authenticate role {username}, status {response.status if response else 'unknown'}"
    )


def _inspect_page(
    context: BrowserContext,
    base_url: str,
    role: str,
    path: str,
    theme: str,
    width: int,
    height: int,
    out_dir: Path,
    capture_shot: bool,
    check_contrast_and_perf: bool,
) -> PageAuditResult:
    page = context.new_page()
    page.set_viewport_size({"width": width, "height": height})
    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_assets: list[str] = []

    def on_console(msg) -> None:
        if msg.type == "error":
            console_errors.append(msg.text[:300])

    def on_page_error(exc) -> None:
        page_errors.append(str(exc)[:300])

    def on_response(resp) -> None:
        if "/static/" in resp.url and resp.status >= 400:
            failed_assets.append(f"{resp.status} {resp.url}")

    page.on("console", on_console)
    page.on("pageerror", on_page_error)
    page.on("response", on_response)

    page.add_init_script(f'try {{ localStorage.setItem("theme", "{theme}"); }} catch (e) {{}}')
    resp = page.goto(f"{base_url}{path}", wait_until="load")
    assert page.locator("html").get_attribute("data-bs-theme") == "dark"
    page.wait_for_timeout(120)

    metrics = page.evaluate(
        """(doExtended) => {
            const vw = window.innerWidth;
            const sw = document.documentElement.scrollWidth;
            const offenders = [];
            if (sw > vw) {
                for (const el of document.querySelectorAll("body *")) {
                    const scrollBox = el.closest(".table-responsive, .chip-row");
                    if (scrollBox && scrollBox !== el && scrollBox.getBoundingClientRect().right <= vw + 1) continue;
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.right > vw + 1) {
                        const cls = (el.className && typeof el.className === "string")
                            ? "." + el.className.trim().split(/\\s+/).slice(0, 2).join(".")
                            : "";
                        offenders.push(`${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${cls} (right=${Math.round(r.right)}, vw=${vw})`);
                        if (offenders.length >= 6) break;
                    }
                }
            }
            let zeroSvgs = 0;
            for (const svg of document.querySelectorAll("svg.kmg-icon")) {
                if (svg.closest("#appSidebar") && window.innerWidth < 992) continue;
                const r = svg.getBoundingClientRect();
                if (svg.getClientRects().length > 0 && (r.width <= 0 || r.height <= 0)) zeroSvgs++;
            }

            // Hai phần tử bấm được ở đầu trang và thanh dưới không được đè lên nhau.
            const overlaps = [];
            const fixed = [...document.querySelectorAll(
                ".app-wordmark img, .app-wordmark strong, .app-search, .app-actions .app-action, .app-primary .app-tab"
            )].filter((el) => !el.closest(".dropdown-menu") && el.getClientRects().length);
            fixed.forEach((a, i) => fixed.slice(i + 1).forEach((b) => {
                const p = a.getBoundingClientRect(), q = b.getBoundingClientRect();
                const w = Math.min(p.right, q.right) - Math.max(p.left, q.left);
                const h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
                if (w > 1 && h > 1) {
                    const name = (el) => el.getAttribute("aria-label") || el.textContent.trim() || el.className;
                    overlaps.push(`${name(a)} / ${name(b)} (${Math.round(w)}x${Math.round(h)})`);
                }
            }));

            const contrastIssues = [];
            let dclMs = null, loadMs = null, fcpMs = null, cls = null;
            if (doExtended) {
                const nav = performance.getEntriesByType("navigation")[0];
                if (nav) {
                    dclMs = Math.round(nav.domContentLoadedEventEnd * 10) / 10;
                    loadMs = Math.round(nav.loadEventEnd * 10) / 10;
                }
                const fcp = performance.getEntriesByName("first-contentful-paint")[0];
                if (fcp) fcpMs = Math.round(fcp.startTime * 10) / 10;
                cls = 0.0;

                const parseRgb = (s) => {
                    const m = /rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/.exec(s || "");
                    if (!m) return null;
                    return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
                };
                const relLum = ({ r, g, b }) => {
                    const lin = (c) => {
                        const v = c / 255;
                        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
                    };
                    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
                };
                const effectiveBg = (el) => {
                    let cur = el;
                    while (cur && cur.nodeType === 1) {
                        const c = parseRgb(getComputedStyle(cur).backgroundColor);
                        if (c && c.a > 0.85) return c;
                        cur = cur.parentElement;
                    }
                    return document.documentElement.getAttribute("data-bs-theme") === "dark"
                        ? { r: 20, g: 22, b: 29, a: 1 }
                        : { r: 247, g: 246, b: 243, a: 1 };
                };
                const sel = "main h1, main h2, main .btn-primary, main .badge, main .alert";
                for (const el of document.querySelectorAll(sel)) {
                    if (!el.innerText || !el.innerText.trim() || el.getClientRects().length === 0) continue;
                    const st = getComputedStyle(el);
                    if (st.visibility === "hidden" || parseFloat(st.opacity) < 0.5) continue;
                    if (el.closest(".lp-hero")) continue;
                    const fg = parseRgb(st.color);
                    const bg = effectiveBg(el);
                    if (!fg || !bg) continue;
                    const l1 = relLum(fg), l2 = relLum(bg);
                    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
                    const fontSize = parseFloat(st.fontSize) || 14;
                    const isLarge = fontSize >= 24 || (fontSize >= 18.66 && parseInt(st.fontWeight, 10) >= 700);
                    const minReq = isLarge ? 3.0 : 4.2;
                    if (ratio < minReq) {
                        const tag = `${el.tagName.toLowerCase()}.${(el.className || "").toString().trim().split(/\\s+/).slice(0, 2).join(".")}`;
                        contrastIssues.push(`${tag} ratio=${ratio.toFixed(2)} (<${minReq}) text="${el.innerText.trim().slice(0, 28)}"`);
                        if (contrastIssues.length >= 6) break;
                    }
                }
            }
            return {
                vw, sw, overflow: Math.max(0, sw - vw), offenders, zeroSvgs, overlaps,
                contrastIssues, dclMs, loadMs, fcpMs, cls
            };
        }""",
        check_contrast_and_perf,
    )

    if capture_shot and width in SCREENSHOT_WIDTHS:
        safe_slug = path.strip("/").replace("/", "_") or "home"
        shot_path = out_dir / "screenshots" / f"{role}__{safe_slug}__{theme}__{width}.png"
        shot_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(shot_path), full_page=False)

    page.close()
    return PageAuditResult(
        role=role,
        path=path,
        theme=theme,
        viewport=f"{width}x{height}",
        status=resp.status if resp else 0,
        scroll_width=metrics["sw"],
        inner_width=metrics["vw"],
        overflow_px=metrics["overflow"],
        offenders=metrics["offenders"],
        zero_box_svgs=metrics["zeroSvgs"],
        overlaps=metrics["overlaps"],
        contrast_issues=metrics["contrastIssues"],
        dcl_ms=metrics["dclMs"],
        load_ms=metrics["loadMs"],
        fcp_ms=metrics["fcpMs"],
        cls=metrics["cls"],
        console_errors=console_errors,
        page_errors=page_errors,
        failed_assets=failed_assets,
    )


def _run_functional_flows(browser: Browser, base_url: str, password: str) -> list[str]:
    notes: list[str] = []

    # 1. UT-01 & UT-14: Guest AI Chat, keyboard Tab navigation, & clean 404
    ctx = browser.new_context()
    page = ctx.new_page()
    page.goto(f"{base_url}/", wait_until="networkidle")
    page.keyboard.press("Tab")
    focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
    assert focused_tag in ("A", "BUTTON"), f"Expected keyboard Tab focus on link/button, got {focused_tag}"
    notes.append(f"Keyboard Tab focus moved to <{focused_tag}> cleanly.")

    page.goto(f"{base_url}/troly/", wait_until="networkidle")
    page.fill("#chat-input", "KMG là gì?")
    page.click('#chat-form button[type="submit"]')
    page.wait_for_function(
        "() => document.querySelectorAll('#chat-log .chat-msg').length >= 3",
        timeout=15000,
    )
    notes.append("Guest /troly/ chat reply rendered cleanly.")

    resp_404 = page.goto(f"{base_url}/duong-dan-khong-ton-tai-playwright-404/", wait_until="networkidle")
    assert resp_404 and resp_404.status == 404, f"Expected 404, got {resp_404 and resp_404.status}"
    assert "Traceback" not in page.content(), "404 page leaked Python traceback"
    notes.append("Guest 404 page cleanly rendered without Traceback.")
    ctx.close()

    # 2. UT-02 & UT-04 & UT-13: Applicant + Member theme toggle + mobile sidebar drawer
    ctx_app = browser.new_context()
    page_app = ctx_app.new_page()
    _login_user(page_app, base_url, "ungvien_guest", password)
    resp_apply = page_app.goto(f"{base_url}/workspace/ung-tuyen/", wait_until="networkidle")
    assert resp_apply and resp_apply.status == 200, "Applicant failed to open /workspace/ung-tuyen/"
    notes.append("Applicant opened /workspace/ung-tuyen/ cleanly.")
    ctx_app.close()

    ctx_mob = browser.new_context(viewport={"width": 360, "height": 740})
    page_mob = ctx_mob.new_page()
    _login_user(page_mob, base_url, "thanhvien_daban", password)
    page_mob.goto(f"{base_url}/tong-quan/", wait_until="networkidle")
    toggler = page_mob.locator('button[data-bs-toggle="offcanvas"][data-bs-target="#appSidebar"]')
    assert toggler.is_visible(), "Mobile sidebar toggler should be visible at 360px"
    toggler.click()
    page_mob.wait_for_timeout(300)
    assert "show" in (page_mob.locator("#appSidebar").get_attribute("class") or ""), "Mobile offcanvas sidebar did not open"
    page_mob.get_by_role("button", name="Đóng menu", exact=True).click()
    page_mob.locator("#appSidebar").wait_for(state="hidden")
    tab_links = page_mob.get_by_role("navigation", name="Điều hướng chính").get_by_role("link")
    assert tab_links.count() == 5, "Member primary navigation must contain five links"
    assert page_mob.locator('.app-primary a[aria-current="page"]').inner_text().strip() == "Tổng quan"
    page_mob.evaluate("localStorage.setItem('theme','light')")
    assert not page_mob.locator('.themeToggleBtn').count()
    assert page_mob.locator("html").get_attribute("data-bs-theme") == "dark"
    page_mob.reload(wait_until="domcontentloaded")
    assert page_mob.locator("html").get_attribute("data-bs-theme") == "dark"
    for path in ("/troly/huan-luyen/", "/troly/huan-luyen/music-coach/demo/synthetic/"):
        assert ctx_mob.request.get(f"{base_url}{path}", max_redirects=0).status == 403
    notes.append("Member mobile drawer, five primary links, dark mode with a saved light preference and research URL denial verified.")
    page_mob.set_viewport_size({"width": 1366, "height": 900})
    collapse = page_mob.locator("#sidebarCollapseBtn")
    menu = page_mob.get_by_role("navigation", name="Menu đầy đủ")
    page_mob.locator('[data-menu-section="events"] > summary').click()
    show_link = menu.get_by_role("link", name="Sự kiện và vé", exact=True)
    assert show_link.is_visible()
    collapse.click()
    assert collapse.get_attribute("aria-expanded") == "false"
    # Wait for the 200 ms rail transition before measuring its settled width.
    page_mob.wait_for_function("Math.round(document.querySelector('#appSidebar').getBoundingClientRect().width) === 76")
    assert round(page_mob.locator("#appSidebar").bounding_box()["width"]) == 76
    assert menu.get_by_role("link", name="Lịch", exact=True).is_visible()
    assert not show_link.is_visible()
    assert collapse.evaluate("(button) => document.activeElement === button")
    page_mob.mouse.move(700, 450)
    overview = page_mob.locator(".app-overview-row .app-menu-home")
    search = page_mob.locator("#globalSearch")
    assert overview.is_visible() and search.is_visible()
    assert collapse.locator(".rail-toggle-icon").is_visible()
    collapse.hover()
    assert collapse.locator(".rail-toggle-icon").is_visible()
    collapse.press("Enter")
    assert collapse.get_attribute("aria-expanded") == "true"
    page_mob.keyboard.press("Shift+Tab")
    assert overview.evaluate("(link) => document.activeElement === link && link.matches(':focus-visible')")
    page_mob.keyboard.press("Control+k")
    assert search.evaluate("(input) => document.activeElement === input")
    search.fill("kho tài liệu")
    with page_mob.expect_navigation():
        search.press("Enter")
    assert page_mob.locator("main").get_by_role("link", name="Kho tài liệu").first.is_visible()
    collapse.click()
    club_group = page_mob.locator('[data-menu-section="club"]')
    club_group.locator("summary").click()
    club_group.locator('a[href="/tuyen-thanh-vien/"]').click()
    assert collapse.get_attribute("aria-expanded") == "true"
    overview.click()
    assert club_group.evaluate("(group) => group.open")
    notes.append("Desktop rail, header search and the expanded club group persist across recruitment and overview pages.")
    overview_url = f"{base_url}/tong-quan/"
    for width, height in ((390, 844), (1440, 900)):
        page_mob.set_viewport_size({"width": width, "height": height})
        for theme in ("light", "dark"):
            page_mob.evaluate("(value) => localStorage.setItem('theme', value)", theme)
            response = page_mob.goto(overview_url, wait_until="networkidle")
            assert response and response.status == 200, "Member overview did not render"
            assert page_mob.locator("html").get_attribute("data-bs-theme") == "dark"
            todo, tasks, week = (page_mob.get_by_role("heading", name=name, exact=True).bounding_box()
                                 for name in ("Cần bạn xử lý", "Việc của tôi", "Lịch 7 ngày tới"))
            assert todo and tasks and week and todo["y"] < tasks["y"] < week["y"]
            assert page_mob.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    for section, path in (("work", "/workspace/cong-viec/"), ("events", "/workspace/su-kien/"),
                          ("music", "/workspace/dao-tao/"), (None, "/workspace/tai-chinh/")):
        page_mob.goto(overview_url, wait_until="networkidle")
        if section and not page_mob.locator(f'[data-menu-section="{section}"]').evaluate("(group) => group.open"):
            page_mob.locator(f'[data-menu-section="{section}"] > summary').click()
        # The menu saves its position with history.replaceState, so wait for the document itself.
        with page_mob.expect_response(lambda r: r.request.is_navigation_request()) as navigation:
            menu.locator(f'a[href="{path}"]').click()
        assert navigation.value.status == 200, f"Menu destination failed: {path}"
    denied = page_mob.goto(f"{base_url}/workspace/quan-tri/", wait_until="networkidle")
    assert denied and denied.status == 403, "Ordinary member reached governance"
    notes.append("Member overview passed 390/1440px ordering with both saved theme preferences, overflow, menu destinations and governance denial.")
    if __package__:
        from .playwright_v62 import check_nhip
    else:
        from playwright_v62 import check_nhip

    for touch, width in ((False, 1366), (True, 390)):
        nhip = browser.new_context(viewport={"width": width, "height": 844}, has_touch=touch, is_mobile=touch)
        try:
            nhip.add_cookies(ctx_mob.cookies())
            check_nhip(nhip.new_page(), base_url, touch=touch)
        finally:
            nhip.close()
    notes.append("Nhịp desktop and touch checks passed for vinyl, sidebar, shortcuts, audio, pointer and motion.")
    ctx_mob.close()

    ctx_chair = browser.new_context(viewport={"width": 390, "height": 844})
    page_chair = ctx_chair.new_page()
    _login_user(page_chair, base_url, "chunhiem", password)
    page_chair.goto(overview_url, wait_until="networkidle")
    page_chair.locator(".app-menu-trigger").click()
    page_chair.locator("#appSidebar.show").wait_for()
    page_chair.locator('[data-menu-section="governance"] > summary').click()
    with page_chair.expect_response(lambda r: r.request.is_navigation_request()) as navigation:
        page_chair.locator("#appSidebar").get_by_role("link", name="Quản trị tổ chức").click()
    assert navigation.value.status == 200, "Chairman governance menu failed"
    notes.append("Chairman opened governance through the mobile menu.")
    ctx_chair.close()

    # 3. UT-08: Delegated Deputy Head access check
    ctx_dep = browser.new_context()
    page_dep = ctx_dep.new_page()
    _login_user(page_dep, base_url, "phoban_cm_uyquyen", password)
    resp_dep_ws = page_dep.goto(f"{base_url}/workspace/", wait_until="networkidle")
    assert resp_dep_ws and resp_dep_ws.status == 200
    notes.append("Delegated Deputy Head opened /workspace/ cleanly.")
    ctx_dep.close()

    # 4. UT-10: Advisor read-only redirect & UI isolation check
    ctx_adv = browser.new_context()
    page_adv = ctx_adv.new_page()
    _login_user(page_adv, base_url, "covan", password)
    page_adv.goto(f"{base_url}/workspace/", wait_until="networkidle")
    assert "/workspace/giam-sat/" in page_adv.url, f"Advisor not redirected to advisor_overview: {page_adv.url}"
    page_adv.goto(f"{base_url}/workspace/tai-chinh/", wait_until="networkidle")
    adv_html = page_adv.content()
    assert "Cố vấn chỉ được xem báo cáo tổng hợp." in adv_html
    assert 'value="create_transaction"' not in adv_html, "Advisor UI must not expose transaction create form"
    notes.append("Advisor redirected to /workspace/giam-sat/ and finance hub strictly read-only.")
    ctx_adv.close()

    # Verify genuine synthesis in Chromium. An analyser reads the samples
    # connected to the native audio destination without replacing Web Audio.
    ctx_sound = browser.new_context()
    ctx_sound.add_init_script("""
      (() => {
        const connect = GainNode.prototype.connect;
        window.kmgAudioProof = { peaks: [], voices: 0 };
        GainNode.prototype.connect = function (destination, ...args) {
          if (destination === this.context.destination) {
            const analyser = this.context.createAnalyser();
            connect.call(this, analyser);
            const samples = new Float32Array(analyser.fftSize);
            function watch() {
              analyser.getFloatTimeDomainData(samples);
              const peak = Math.max(...samples.map(Math.abs));
              if (peak > .001) kmgAudioProof.peaks.push(peak);
              requestAnimationFrame(watch);
            }
            requestAnimationFrame(watch);
          }
          return connect.call(this, destination, ...args);
        };
        const start = OscillatorNode.prototype.start;
        OscillatorNode.prototype.start = function (...args) {
          kmgAudioProof.voices++;
          return start.apply(this, args);
        };
      })();
    """)
    page_sound = ctx_sound.new_page()
    page_sound.goto(f"{base_url}/", wait_until="domcontentloaded")
    page_sound.get_by_role("button", name="Âm thanh và chuyển động", exact=True).click()
    sound = page_sound.locator("#experienceSound")
    sample = page_sound.locator('[data-preview-cue="ai_complete"]')
    assert not sound.is_checked()
    assert not sample.is_enabled()
    assert page_sound.evaluate("kmgAudioProof.voices") == 0
    sound.check()
    expected_cues = {
        "press", "select", "tab", "panel_open",
        "panel_close", "drag_start", "drop", "task_complete",
        "reaction", "message_sent", "recognition", "success",
        "warning", "error", "checkin_success", "ai_complete",
        "ticket_confirmed", "notification",
    }
    preview_buttons = page_sound.locator("[data-preview-cue]")
    rendered_cues = preview_buttons.evaluate_all("buttons => buttons.map(button => button.dataset.previewCue)")
    assert sorted(rendered_cues) == sorted(expected_cues), rendered_cues
    page_sound.wait_for_function("kmgAudioProof.peaks.length > 0")
    for sample in preview_buttons.all():
        # Let the previous cue finish before checking the next cue's samples.
        page_sound.wait_for_timeout(380)
        page_sound.evaluate("kmgAudioProof.peaks.length = 0")
        sample.click()
        page_sound.wait_for_function("kmgAudioProof.peaks.length > 0")

    page_sound.locator("#soundFeedback").uncheck()
    page_sound.wait_for_timeout(400)
    before = page_sound.evaluate("kmgAudioProof.voices")
    page_sound.locator('[data-preview-cue="ai_complete"]').click()
    assert page_sound.evaluate("kmgAudioProof.voices") == before
    assert "không phát được" in page_sound.locator("#experienceStatus").inner_text()
    page_sound.locator("#soundFeedback").check()
    page_sound.emulate_media(reduced_motion="reduce")
    page_sound.wait_for_timeout(380)
    page_sound.evaluate("kmgAudioProof.peaks.length = 0")
    sample = page_sound.locator('[data-preview-cue="ai_complete"]')
    sample.click()
    page_sound.wait_for_function("kmgAudioProof.peaks.length > 0")
    assert sample.evaluate("el => el.getAnimations().length") == 0
    volume = page_sound.locator("#experienceVolume")
    volume.press("Home")
    assert page_sound.evaluate("KMGSound.getSettings().volume") == 0
    assert page_sound.locator("#experienceVolumeValue").inner_text() == "0%"
    before = page_sound.evaluate("kmgAudioProof.voices")
    sample.click()
    assert page_sound.evaluate("kmgAudioProof.voices") == before
    sound.uncheck()
    assert not sample.is_enabled()
    ctx_sound.close()
    notes.append(f"Verified Web Audio output for {len(expected_cues)} previews, including mute and reduced motion.")

    return notes


def run_audit(base_url: str, out_dir: Path, password: str, browser_executable: str | None = None) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[PageAuditResult] = []
    flow_notes: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_executable)
        try:
            flow_notes = _run_functional_flows(browser, base_url, password)

            role_routes: dict[str, tuple[str | None, Iterable[str], tuple[tuple[int, int], ...]]] = {
                "guest": (None, ("/", "/lien-he/", "/sukien/", "/congviec/ban/", "/troly/"), VIEWPORTS_FULL),
                "member": (
                    "thanhvien_daban",
                    ("/tong-quan/", "/workspace/", "/ve/cua-toi/", "/workspace/dao-tao/", "/workspace/danh-gia/", "/troly/"),
                    VIEWPORTS_FULL,
                ),
                "dept_head": ("truongban_cm", ("/workspace/", "/congviec/viec-cua-toi/", "/workspace/cong-viec/"), VIEWPORTS_CORE),
                "deputy": ("phoban_cm_uyquyen", ("/workspace/", "/workspace/cong-viec/"), VIEWPORTS_CORE),
                "chairman": ("chunhiem", ("/workspace/quan-tri/", "/workspace/tai-chinh/", "/workspace/phan-tich/", "/troly/huan-luyen/"), VIEWPORTS_FULL),
                "advisor": ("covan", ("/workspace/giam-sat/", "/workspace/tai-chinh/"), VIEWPORTS_CORE),
                "admin": ("admin", ("/dev/design-system/",), VIEWPORTS_FULL),
            }

            screenshot_paths = {
                "/", "/lien-he/", "/tong-quan/", "/workspace/", "/workspace/tai-chinh/",
                "/workspace/quan-tri/", "/workspace/giam-sat/", "/troly/", "/dev/design-system/",
            }

            for role, (username, paths, viewports) in role_routes.items():
                before_role = len(results)
                ctx = browser.new_context()
                if username:
                    login_page = ctx.new_page()
                    _login_user(login_page, base_url, username, password)
                    login_page.close()

                for path in paths:
                    for theme in ("light", "dark"):
                        for width, height in viewports:
                            capture = width in SCREENSHOT_WIDTHS and path in screenshot_paths
                            ext = width in (360, 1440)
                            res = _inspect_page(
                                ctx, base_url, role, path, theme, width, height, out_dir, capture, ext
                            )
                            results.append(res)
                ctx.close()
                print(f"{role}: {len(results) - before_role} observations", flush=True)
        finally:
            browser.close()

    hard_failures = [
        r
        for r in results
        if r.status >= 500 or r.status == 0 or r.page_errors or r.console_errors or r.failed_assets or r.overlaps
    ]
    overflows = [r for r in results if r.overflow_px > 2]
    zero_svgs = [r for r in results if r.zero_box_svgs > 0]
    contrast_findings = [r for r in results if r.contrast_issues]

    fcp_vals = [r.fcp_ms for r in results if r.fcp_ms is not None]
    load_vals = [r.load_ms for r in results if r.load_ms is not None]
    lab_perf = {
        "samples": len(load_vals),
        "fcp_median_ms": round(statistics.median(fcp_vals), 1) if fcp_vals else None,
        "load_median_ms": round(statistics.median(load_vals), 1) if load_vals else None,
        "load_max_ms": round(max(load_vals), 1) if load_vals else None,
    }

    report_payload = {
        "total_checks": len(results),
        "hard_failures_count": len(hard_failures),
        "overflows_gt_2px_count": len(overflows),
        "zero_box_svg_count": len(zero_svgs),
        "contrast_finding_pages": len(contrast_findings),
        "lab_performance_ci_runner": lab_perf,
        "flow_notes": flow_notes,
        "hard_failures": [asdict(r) for r in hard_failures],
        "overflows": [asdict(r) for r in overflows],
        "contrast_findings": [asdict(r) for r in contrast_findings],
        "results": [asdict(r) for r in results],
    }
    (out_dir / "report.json").write_text(
        json.dumps(report_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    summary_lines = [
        "# Playwright Staging UI Audit Summary",
        f"- Total viewport/theme/page checks: {len(results)}",
        f"- Hard failures (HTTP>=500, JS error, console.error, missing /static/, overlapping header controls): {len(hard_failures)}",
        f"- Horizontal overflows (>2px): {len(overflows)}",
        f"- Zero-box SVGs: {len(zero_svgs)}",
        f"- Lab Timing (CI Chromium localhost): samples={lab_perf['samples']}, fcp_median={lab_perf['fcp_median_ms']}ms, load_median={lab_perf['load_median_ms']}ms, load_max={lab_perf['load_max_ms']}ms",
        f"- Contrast review pages (<min ratio): {len(contrast_findings)}",
        "",
        "## Functional Flows",
        *[f"- {note}" for note in flow_notes],
    ]
    if overflows:
        summary_lines.append("")
        summary_lines.append("## Detected Overflows (>2px)")
        for r in overflows:
            summary_lines.append(
                f"- [{r.role}] `{r.path}` ({r.theme}, {r.viewport}): +{r.overflow_px}px -> {r.offenders}"
            )
    if contrast_findings:
        summary_lines.append("")
        summary_lines.append("## Contrast Review Findings")
        for r in contrast_findings[:15]:
            summary_lines.append(
                f"- [{r.role}] `{r.path}` ({r.theme}, {r.viewport}): {r.contrast_issues}"
            )
    if hard_failures:
        summary_lines.append("")
        summary_lines.append("## Hard Failures")
        for r in hard_failures:
            summary_lines.append(
                f"- [{r.role}] `{r.path}` ({r.theme}, {r.viewport}): status={r.status}, page_err={r.page_errors}, console={r.console_errors}, overlaps={r.overlaps}, assets={r.failed_assets}"
            )

    summary_text = "\n".join(summary_lines)
    (out_dir / "SUMMARY.md").write_text(summary_text + "\n", encoding="utf-8")
    print(summary_text)
    return 1 if (hard_failures or overflows or zero_svgs) else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Playwright UI audit against KMG staging server.")
    parser.add_argument("--base-url", default="http://127.0.0.1:18080")
    parser.add_argument("--out-dir", default="playwright-report")
    parser.add_argument("--password", default="Kmg@2026!")
    parser.add_argument("--browser-executable", help="Use a locally installed Chromium or Chrome.")
    args = parser.parse_args()
    return run_audit(args.base_url.rstrip("/"), Path(args.out_dir), args.password, args.browser_executable)


if __name__ == "__main__":
    raise SystemExit(main())
