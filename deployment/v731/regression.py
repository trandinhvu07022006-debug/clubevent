"""Kiểm bằng trình duyệt trên trang thử dữ liệu mẫu chạy cùng tiến trình."""
import os
import re
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from deployment.playwright_ui_audit import _login_user


def exercise(browser, url, ids, password, out, baseline=False):
    a, b, c = ids
    errors = []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    p = ctx.new_page()
    p.on("pageerror", lambda error: errors.append(error.name))
    p.set_default_timeout(8000)
    _login_user(p, url, "thanhvien_daban", password)
    p.goto(url + "/workspace/tin-nhan/")
    def click(label):
        p.locator(f'[aria-label="{label}"]:visible').first.click()

    def room(key):
        p.locator(f'.km-page [data-room="{key}"]').click()

    box = p.locator(".km-window textarea")
    room(a)
    box.fill("nháp QA")
    click("Danh sách hội thoại")
    room(b)
    expect(box).to_have_value("")
    box.fill("nháp B")
    click("Danh sách hội thoại")
    room(a)
    expect(box).to_have_value("" if baseline else "nháp QA")
    p.locator(".km-msg").first.wait_for()
    p.screenshot(path=out / "mobile.png")
    print("mobile draft", "lost" if baseline else "restored", flush=True)
    click("Tìm tin nhắn")
    search = p.locator('[aria-label="Tìm trong hội thoại"]')
    search.fill("dan co thu nghiem")
    if not baseline:
        for _ in range(2):
            click("Tìm tin cũ hơn")
            expect(p.locator(".km-results [role=status]")).not_to_have_text("Đang tìm…")
        expect(p.locator(".km-log .km-msg")).to_have_count(2)
        expect(p.locator(".km-hit")).to_be_in_viewport()
        click("Trước")
        expect(p.locator(".km-hit")).to_contain_text("nghiệm 1")
        click("Sau")
        expect(p.locator(".km-hit")).to_contain_text("nghiệm 3")
        search.fill("Đàn cổ")
        expect(p.locator(".km-log .km-msg")).to_have_count(2)
        p.screenshot(path=out / "history.png")
        click("Hủy tìm kiếm")
        assert not p.evaluate("JSON.stringify([sessionStorage,localStorage]).includes('nháp QA')")
        sent = []

        def interrupt(route):
            sent.append(route.request.post_data_json["client_nonce"])
            if len(sent) == 1:
                assert route.fetch().ok
                route.abort()
            else:
                route.continue_()

        p.route("**/conversations/*/messages/", interrupt)
        click("Gửi tin nhắn")
        expect(box).to_have_value("nháp QA")
        expect(p.locator(".km-note").first).to_contain_text("Mất kết nối")
        click("Gửi tin nhắn")
        expect(box).to_have_value("")
        assert len(sent) == 2 and sent[0] == sent[1]
        expect(p.locator(".km-bubble", has_text="nháp QA")).to_have_count(1)
        row = p.locator(".km-msg", has_text="nháp QA")
        msg_id = row.get_attribute("data-id")
        p.evaluate("""async id=>{
          const res=await fetch('/api/v1/messages/'+id+'/recall/', {
            method:'POST',headers:{'X-CSRFToken':document.querySelector('#chat-layer input').value,
              'Content-Type':'application/json'},body:'{}'});
          if(!res.ok)throw Error('fixture recall '+res.status);
          dispatchEvent(new Event('online'));
        }""", msg_id)
        expect(p.locator(f'.km-msg[data-id="{msg_id}"]')).to_contain_text("đã thu hồi")
        expect(row).to_have_count(0)
        box.fill("mạng yếu")
        for status in (500, 502, 503):
            p.route("**/dong-bo/", lambda route: route.fulfill(status=status), times=1)
            with p.expect_response(lambda r: r.url.endswith("/dong-bo/") and r.status == status):
                p.evaluate("dispatchEvent(new Event('online'))")
            expect(box).to_have_value("mạng yếu")
        with p.expect_response(lambda r: r.url.endswith("/dong-bo/") and r.ok):
            p.evaluate("dispatchEvent(new Event('online'))")
        expect(box).to_have_value("mạng yếu")
        print("recall, HTTP 500/502/503, reconnect PASS", flush=True)
        print("history, cancel, retry once PASS", flush=True)
    p.set_viewport_size({"width": 320, "height": 640})
    p.goto(url + "/workspace/dao-tao/")
    print("training overflow", p.evaluate("document.documentElement.scrollWidth-innerWidth"), flush=True)
    for value, css in [("CONFIRMED", "btn-success"), ("EXCUSED", "btn-warning")]:
        button = p.locator(f'form:has(input[value="{value}"]) button').first
        button.scroll_into_view_if_needed()
        if value == "CONFIRMED":
            p.screenshot(path=out / "training.png")
        button.click()
        expect(button).to_have_class(re.compile(css))
    if not baseline:
        assert p.evaluate("document.documentElement.scrollWidth-innerWidth") <= 2
    print("RSVP PASS", flush=True)
    p.set_viewport_size({"width": 1920, "height": 1080})
    p.goto(url + "/tong-quan/")
    rail = p.locator("#appSidebar")
    p.locator("#sidebarCollapseBtn").click()
    expect(p.locator("#sidebarCollapseBtn")).to_have_attribute("aria-expanded", "false")
    p.reload()
    expect(p.locator("#sidebarCollapseBtn")).to_have_attribute("aria-expanded", "false")
    p.keyboard.press("Control+k")
    query = p.locator("#sidebarSearchInput")
    query.fill("dao tao")
    expect(p.locator('.rail-search-results a[href$="/workspace/dao-tao/"]')).to_contain_text("đào tạo")
    query.press("Escape")
    expect(query).to_be_hidden()
    p.set_viewport_size({"width": 1366, "height": 600})
    pos = rail.evaluate("""e=>{
      e.querySelectorAll('details').forEach(d=>d.open=true);
      e.scrollTop=120;return e.scrollTop;
    }""")
    assert pos > 0
    p.reload(wait_until="networkidle")
    assert abs(rail.evaluate("e=>e.scrollTop") - pos) <= 2
    p.set_viewport_size({"width": 1920, "height": 1080})
    print("sidebar, Ctrl+K, scroll PASS", flush=True)
    for key in ids:
        p.locator("#chat-trigger").click()
        p.locator(f'#chat-popup [data-room="{key}"]').click()
        p.locator("#chat-dock textarea").last.fill(f"QA-{key}")
    windows = p.locator("#chat-dock .km-window")
    expect(windows).to_have_count(3)
    log = windows.first.locator(".km-log")
    expect(log.locator(".km-msg")).to_have_count(50)
    log.evaluate("e=>e.scrollTop=93")
    windows.last.locator('input[type=file]').set_input_files({"name":"qa.txt","mimeType":"text/plain","buffer":b"qa"})
    p.evaluate("""async id=>{
        const token=document.querySelector('#chat-layer input').value;
        const res=await fetch('/api/v1/messages/conversations/'+id+'/leave/',{
          method:'POST',headers:{'X-CSRFToken':token,'Content-Type':'application/json'},body:'{}'});
        if(!res.ok)throw Error('fixture leave '+res.status);
        dispatchEvent(new Event('online'));
    }""", b)
    expect(windows).to_have_count(0 if baseline else 2)
    p.screenshot(path=out / "desktop.png")
    if not baseline:
        expect(windows.first.locator("textarea")).to_have_value(f"QA-{a}")
        expect(windows.last.locator("textarea")).to_have_value(f"QA-{c}")
        expect(windows.last.locator(".km-tray")).to_contain_text("qa.txt")
        assert abs(log.evaluate("e=>e.scrollTop") - 93) < 2
        expect(p.locator(f'#chat-popup [data-room="{b}"]')).to_have_count(0)
        windows.first.locator('[aria-label="Thu nhỏ"]').click()
        expect(p.locator(".km-chip")).to_have_count(1)
        other = ctx.new_page()
        other.goto(url + "/tong-quan/")
        other.locator("#chat-layer").wait_for(state="attached")
        with other.expect_navigation():
            other.locator('form[action*="dangxuat"]').first.evaluate("f=>f.requestSubmit()")
        expect(windows).to_have_count(0)
        _login_user(other, url, "truongban_cm", password)
        other.goto(url + f"/workspace/tin-nhan/{a}/")
        expect(other.locator(".km-window textarea")).to_have_value("")
        print("rooms, scroll, file, logout, account switch PASS", flush=True)
    assert not errors, errors
    ctx.close()


def main():
    from deployment.windows.ui_staging import (
        StaticFilesHandler, call_command, get_wsgi_application, settings,
    )
    from django.contrib.auth import get_user_model
    from social.services import get_or_create_direct_conversation, send_chat_message
    from waitress import create_server

    assert settings.SETTINGS_MODULE == "config.settings_test" and settings.AI_PROVIDER == "mock"
    assert settings.DATABASES["default"]["ENGINE"].endswith(".sqlite3")
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    call_command("migrate", interactive=False, verbosity=0)
    call_command("seed_kmg")
    call_command("seed_staging", scale="smoke")
    users = get_user_model().objects
    actor = users.get(username="thanhvien_daban")
    from programs.models import PracticeSession, PracticeParticipant
    session = PracticeSession.objects.first()
    session.title = "Lịch ghép ban nhạc " + "LuyệnĐàn" * 15
    session.location = "Sảnh phía Tây " + "PhòngNhạc" * 15
    session.save()
    PracticeParticipant.objects.get_or_create(session=session, user=actor)
    ids = []
    for index, name in enumerate(["truongban_cm", "chunhiem", "phoban_cm_uyquyen"]):
        peer = users.get(username=name)
        room = get_or_create_direct_conversation(actor, peer)
        ids.append(room.pk)
        for i in range(111 if index == 0 else 3):
            text = "Đàn cổ thử nghiệm" if i in (1, 3) else "QA"
            send_chat_message(peer, room, plaintext=f"{text} {i}")
    app = create_server(StaticFilesHandler(get_wsgi_application()), host="127.0.0.1", port=0)
    thread = Thread(target=app.run, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome")
            exercise(browser, f"http://127.0.0.1:{app.effective_port}", ids, os.environ["KMG_QA_PASSWORD"], out)
            browser.close()
    finally:
        app.close()


if __name__ == "__main__":
    main()
