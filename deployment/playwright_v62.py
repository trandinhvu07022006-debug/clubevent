"""Nhịp regression checks. Use only a clean browser context and a test member."""
from urllib.parse import urlsplit


def check_nhip(page, base_url, *, touch=False):
    errors = []
    missing = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda response: missing.append(urlsplit(response.url).path)
            if response.status >= 400 and response.request.resource_type in ("image", "script", "stylesheet", "font")
            else None)
    page.add_init_script("""{
      window.tones = 0;
      const play = OscillatorNode.prototype.start;
      OscillatorNode.prototype.start = function (...args) {
        window.tones++;
        return play.apply(this, args);
      };
      localStorage.setItem('kmg.sound.v1', JSON.stringify({enabled:true, volume:0.15}));
    }""")
    home = base_url.rstrip("/") + "/tong-quan/"
    page.goto(home)
    wait = page.wait_for_function
    find = page.locator
    js = page.evaluate
    wait("document.querySelector('.kmg-vinyl') && window.KMGSound?.getSettings().enabled")
    assert not find('.kmg-turntable').evaluate("e=>!!e.closest('button,a,[role=button],[tabindex]:not([tabindex=\"-1\"])')")
    assert not find('#appSidebar a[href^="/admin/"]').count()
    assert js("document.documentElement.scrollWidth === innerWidth")
    assert not find(".nhip-quick svg").count()
    nav_width = find(".app-overview-row .app-menu-home svg").first.evaluate("e=>e.getBoundingClientRect().width")
    assert abs(nav_width - (22 if touch else 24)) < .5
    hero = find(".kmg-stage-banner")
    assert hero.evaluate("e=>getComputedStyle(e).backgroundImage.includes('kmg-halo')")
    disc = find(".kmg-vinyl")
    assert disc.evaluate("""e=> e.getAnimations().some(a=>{
      const t=a.effect.getTiming();
      return t.duration===5000 && t.iterations===Infinity && getComputedStyle(e).animationTimingFunction==='linear'
    })""")
    for _ in range(3):
        delta = disc.evaluate("""e=>{
          const b=e.closest('.kmg-stage-banner').getBoundingClientRect();
          const r=e.querySelector('circle').getBoundingClientRect();
          return Math.hypot(r.x+r.width/2-b.x-b.width*.75625,r.y+r.height/2-b.y-b.height*33/70)
        }""")
        assert delta < 2, delta
        page.wait_for_timeout(180)
    art = find(".kmg-turntable").bounding_box()
    center = (art["x"] + art["width"]/2, art["y"] + art["height"]/2)
    before = js("tones")
    if touch:
        page.touchscreen.tap(*center)
    else:
        page.mouse.move(*center)
        page.mouse.click(*center)
    page.wait_for_timeout(330)
    assert js("tones") == before, "Mascot started audio"
    assert page.url == home
    for fraction in (0, .5, 1, 0):
        js("v=>scrollTo({top:document.body.scrollHeight*v,behavior:'instant'})", fraction)
        assert js("""() => {const s=getComputedStyle(document.body);
          return s.backgroundImage.includes('flow-') && s.backgroundRepeat.includes('repeat-y')}""")
    assert js("tones") == before
    if touch:
        assert "arrow-" not in js("getComputedStyle(document.body).cursor")
        find(".app-menu-trigger:visible").first.tap()
        find("#appSidebar.show").wait_for()
        find("#appSidebar [data-bs-dismiss]").tap()
        find("#appSidebar.show").wait_for(state="hidden")
    else:
        assert "kmg-arrow-22" in js("getComputedStyle(document.body).cursor")
        btn = find("#sidebarCollapseBtn")
        assert "kmg-hand-22" in btn.evaluate("e=>getComputedStyle(e).cursor")
        btn.click()
        wait("document.querySelector('#appSidebar').offsetWidth === 76")
        assert find("#sidebarSearchBtn").is_visible()
        assert find(".app-overview-row .app-menu-home").is_visible()
        page.goto(base_url.rstrip("/") + "/thongbao/")
        wait("document.querySelector('#appSidebar').offsetWidth === 76")
        page.keyboard.press("Control+k")
        wait("document.activeElement.id==='sidebarSearchInput'")
        find("#sidebarSearchInput").fill("cộng đồng")
        find(".rail-search-results a").first.wait_for()
        page.keyboard.press("Escape")
        wait("document.querySelector('#sidebarSearchPanel').hidden")
        page.goto(home)
        wait("document.querySelector('#appSidebar').offsetWidth === 240")
        js("localStorage.setItem('theme','light')")
        page.reload()
        assert js("document.documentElement.dataset.bsTheme") == "dark"
        assert not find(".themeToggleBtn").count()
        find(".app-account:visible").first.click()
        find('[data-bs-target="#experienceSettings"]:visible').first.click()
        find("#experienceSettings.show").wait_for()
        for size in ("18", "26", "22"):
            find("#experienceCursorSize").select_option(size)
            assert f"arrow-{size}" in js("getComputedStyle(document.body).cursor")
        find("#experienceCursor").uncheck()
        assert "arrow-" not in js("getComputedStyle(document.body).cursor")
        find("#experienceCursor").check()
        find("#experienceMotion").check()
        assert disc.evaluate("e=>getComputedStyle(e).animationName==='none'")
        find("#experienceMotion").uncheck()
        assert find("[data-preview-cue]").count() == 18
        for cue in find("[data-preview-cue]").all():
            page.wait_for_timeout(410)  # Let the previous voice finish.
            prior = js("tones")
            cue.click()
            wait("v=>tones>v", arg=prior)
        page.keyboard.press("Escape")
        find("#experienceSettings").wait_for(state="hidden")
    page.emulate_media(reduced_motion="reduce")
    wait("getComputedStyle(document.querySelector('.kmg-vinyl')).animationName==='none'")
    assert "arrow-" not in js("getComputedStyle(document.body).cursor")
    assert not errors and not missing, (errors, missing)


def check_music_profile(page, base_url):
    """Only for an isolated test account. Re-save the form once and simulate a failed read."""
    url = base_url.rstrip("/") + "/troly/"
    page.goto(url)
    form = page.locator("#musicProfileForm")
    api = form.evaluate("e=>e.action")
    sent = []
    page.on("request", lambda r: sent.append(r.method) if r.url == api else None)
    button = page.locator('[data-bs-target="#musicProfile"]')
    button.click()
    page.wait_for_function("!document.querySelector('#musicProfileForm fieldset').disabled")
    form.evaluate("f=>{f.requestSubmit(); f.requestSubmit()}")
    page.wait_for_function("document.querySelector('#musicProfileForm [role=status]').textContent.includes('Đã lưu')")
    page.once("dialog", lambda d: d.dismiss())
    page.locator("#removeProfile").click()
    assert sent == ["GET", "POST"], sent
    page.keyboard.press("Escape")
    page.locator("#musicProfile").wait_for(state="hidden")
    page.route(api, lambda route: route.abort())
    button.click()
    page.wait_for_function("document.querySelector('#musicProfileForm [role=status]').textContent.includes('Chưa tải')")
    assert form.locator("[type=submit]").is_disabled()
    page.unroute(api)
