"""Exercise Music Coach on localhost using only Chromium's generated media."""
import argparse
from pathlib import Path
import os

from playwright.sync_api import expect, sync_playwright
from deployment.playwright_ui_audit import _login_user


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", choices=(19832, 19833), type=int, default=19832)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        ])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda error: errors.append(error.name))
        _login_user(page, base, "thanhvien_daban", os.environ["KMG_QA_PASSWORD"])
        page.goto(base + "/troly/music-coach/")
        page.locator("#mc-audio summary").click()
        page.evaluate("""() => {
          const acquire = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
          navigator.mediaDevices.getUserMedia = async options => {
            if (options.video !== false) throw new Error('Unexpected video');
            const stream = await acquire(options);
            window.testAudioTrack = stream.getAudioTracks()[0];
            return stream;
          };
        }""")
        page.locator("#mc-record").click()
        expect(page.locator("#mc-level")).to_have_text("Đang thu âm…")
        page.wait_for_timeout(1200)
        page.locator("#mc-end").click()
        expect(page.locator("#mc-level")).to_contain_text("dBFS")
        assert page.evaluate("testAudioTrack.readyState === 'ended'")
        page.locator("#mc-play").click()
        expect(page.locator("#mc-play")).to_be_enabled()
        page.screenshot(path=args.output)
        page.locator("#mc-record").click()
        expect(page.locator("#mc-level")).to_have_text("Đang thu âm…")
        page.locator("#mc-audio summary").click()
        page.wait_for_function("testAudioTrack.readyState === 'ended'")
        page.locator("#mc-audio summary").click()
        expect(page.locator("#mc-play")).to_be_disabled()
        page.evaluate("() => { navigator.mediaDevices.getUserMedia = async () => { throw new Error('Denied') }; }")
        page.locator("#mc-record").click()
        expect(page.locator("#mc-level")).to_contain_text("kiểm tra quyền")
        assert not errors, errors
        print("PASS synthetic audio capture, analysis, playback, track release, discard and denial")
        browser.close()


if __name__ == "__main__":
    main()
