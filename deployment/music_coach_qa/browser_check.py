"""Exercise the real Music Coach UI on an isolated Django server and Chrome."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
from wsgiref.simple_server import WSGIRequestHandler, make_server


CHECKOUT = Path(__file__).resolve().parents[2]
COACH_PATH = '/troly/music-coach/'


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def browser(args):
    from playwright.sync_api import expect, sync_playwright

    origin, cookie_name, cookie_value = json.load(sys.stdin)
    with sync_playwright() as playwright:
        chrome = playwright.chromium.launch(
            executable_path=str(args.chrome), args=['--use-fake-device-for-media-stream'],
        )
        print('Chrome version:', chrome.version, flush=True)
        for width, height in ((1280, 900), (375, 812)):
            for theme in ('light', 'dark'):
                context = chrome.new_context(
                    viewport={'width': width, 'height': height}, color_scheme=theme, permissions=['camera'],
                    is_mobile=width == 375, has_touch=width == 375,
                )
                context.add_init_script(f'localStorage.setItem("theme", "{theme}")')
                context.add_cookies([{'name': cookie_name, 'value': cookie_value, 'url': origin}])
                context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(origin + '/') else route.abort())
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda issue: errors.append(str(issue)))
                page.on('console', lambda msg: errors.append(msg.text) if 'Content Security Policy' in msg.text else None)
                page.on('response', lambda resp: errors.append(f'{resp.status} {resp.url}') if resp.status >= 400 else None)
                assert page.goto(origin + '/troly/').status == 200
                page.locator(f'main a[href="{COACH_PATH}"]').click()
                expect(page.get_by_role('heading', name='KMG Music Coach')).to_be_visible()
                expect(page.locator('html')).to_have_attribute('data-bs-theme', 'dark')
                expect(page.locator('.themeToggleBtn')).to_have_count(0)
                expect(page.locator('#mc-submit')).to_be_disabled()

                if width == 375 and theme == 'light':
                    page.locator('#mc-camera').click()
                    video = page.locator('#mc-video')
                    expect(video).to_be_visible()
                    expect(page.locator('#mc-stop')).to_be_enabled()
                    started = video.evaluate("""video => video.videoWidth > 0 || new Promise(resolve => {
                        video.addEventListener('loadeddata', () => resolve(true), {once: true});
                        setTimeout(() => resolve(false), 5000);
                    })""")
                    assert started, 'The emulated camera did not deliver a frame'
                    mirror = page.locator('#mc-mirror')
                    expect(mirror).to_have_attribute('aria-pressed', 'true')
                    mirror.click()
                    expect(video).to_have_css('transform', 'none')
                    mirror.click()
                    page.locator('#mc-capture').click()
                    assert video.evaluate('v => v.srcObject === null')
                    expect(video).to_be_hidden()
                    expect(page.locator('#mc-canvas')).to_be_visible()

                page.locator('#mc-file').set_input_files(str(args.photo))
                expect(page.locator('#mc-step')).to_contain_text('Mốc 1')
                canvas = page.locator('#mc-canvas')
                box = canvas.bounding_box()
                width_px, height_px = canvas.evaluate('c => [c.width, c.height]')
                scale = min(box['width'] / width_px, box['height'] / height_px)
                for x, y in args.corners:
                    canvas.click(position={
                        'x': box['width'] / 2 + (x - .5) * scale * width_px,
                        'y': box['height'] / 2 + (y - .5) * scale * height_px,
                    })
                page.locator('#mc-chord').select_option(args.chord)
                with page.expect_response(origin + COACH_PATH + 'phan-tich/') as response_info:
                    page.locator('#mc-submit').click()
                response = response_info.value
                assert response.status == 200, response.status
                submitted = response.request.post_data_json['corners']
                for point, expected in zip(submitted, args.corners, strict=True):
                    assert all(abs(a - b) < .01 for a, b in zip(point, expected, strict=True))
                verdict = response.json()
                assert verdict['target_chord'] == args.chord and verdict['audio_status'] == 'not_analyzed'
                expect(page.locator('#mc-message')).to_have_text(verdict['message'])
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not errors, errors
                page.screenshot(path=str(args.screenshots / f'chrome-{width}-{theme}.png'), full_page=True)
                print(f'{width}x{height} {theme}: HTTP 200; {verdict["status"]}; no overflow or JS/CSP/HTTP error', flush=True)
                context.close()
        chrome.close()


def serve(args):
    sys.path.insert(0, str(CHECKOUT))
    os.environ.update(DJANGO_SETTINGS_MODULE='config.settings_test', KMG_TEST_DB_ENGINE='sqlite',
                      MUSIC_COACH_ENABLED='1', MUSIC_COACH_MODEL_PATH=str(args.model))

    from django.conf import settings
    from django.contrib.auth import get_user_model
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.core.management import call_command
    from django.core.wsgi import get_wsgi_application
    from django.test import Client

    application = StaticFilesHandler(get_wsgi_application())
    call_command('migrate', interactive=False, verbosity=0)
    client = Client()
    client.force_login(get_user_model().objects.create_user(username='music-coach-browser-qa'))
    session = settings.SESSION_COOKIE_NAME
    nginx = (CHECKOUT / 'deployment/nginx.conf.template').read_text(encoding='utf-8')
    csp = re.search(r'add_header Content-Security-Policy "([^"]+)"', nginx).group(1)

    def with_csp(environ, start_response):
        def start(status, headers, exc_info=None):
            return start_response(status, [*headers, ('Content-Security-Policy', csp)], exc_info)

        return application(environ, start)

    with make_server('127.0.0.1', 0, with_csp, handler_class=QuietHandler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        payload = [f'http://127.0.0.1:{server.server_port}', session, client.cookies[session].value]
        env = dict(os.environ, PYTHONPATH=str(args.browser_tools))
        try:
            subprocess.run([str(args.browser_python), __file__, *sys.argv[1:], '--browser'], cwd=CHECKOUT,
                           input=json.dumps(payload), text=True, encoding='utf-8', env=env, check=True, timeout=120)
        finally:
            server.shutdown()
            worker.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('chrome', 'photo', 'model', 'screenshots', 'browser-python', 'browser-tools'):
        parser.add_argument('--' + name, required=True, type=lambda value: Path(value).resolve())
    parser.add_argument('--chord', required=True)
    parser.add_argument('--corners', type=json.loads, required=True)
    parser.add_argument('--browser', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.browser:
        browser(args)
    else:
        args.screenshots.mkdir(parents=True, exist_ok=True)
        serve(args)


if __name__ == '__main__':
    main()
