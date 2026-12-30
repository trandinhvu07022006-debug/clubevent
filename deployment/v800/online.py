"""Mở và kiểm tra bản V8 trên Internet. Dùng START_KMG_ONLINE.bat và CHECK_KMG_ONLINE.bat trong `trinh-dien`."""
import argparse
import http.client
import os
import sys
import time
import urllib.error
import urllib.request

from . import demo, runtime as rt

SITE = f"https://{rt.HOST}/"
# Tunnel dùng chung với bản trình diễn cũ. Khởi động đúng dòng lệnh cũ để công cụ của bản đó vẫn nhận ra.
CLOUDFLARED = rt.HOME.parent / "cloudflared-2026.12.2.exe"
TUNNEL_HOME = rt.HOME.parent / "presentation-v7351"
METRICS = 19852


def ready() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{METRICS}/ready", timeout=3) as response:
            return response.status == 200
    except (OSError, http.client.HTTPException):
        return False


def tunnel():
    token = TUNNEL_HOME / "tunnel.token"
    if not demo.port_open(METRICS):
        if not CLOUDFLARED.exists() or not token.exists():
            raise demo.Stop("[LỖI] Thiếu cloudflared hoặc khoá Tunnel của bản trình diễn cũ.")
        env = {**os.environ, "TUNNEL_TRANSPORT_PROTOCOL": "http2", "TUNNEL_EDGE_IP_VERSION": "4"}
        demo.spawn("tunnel", [CLOUDFLARED, "tunnel", "--metrics", f"127.0.0.1:{METRICS}", "run", "--token-file", token],
                   cwd=TUNNEL_HOME, env=env, port=METRICS)
    for _ in range(40):
        if ready():
            return
        time.sleep(1)
    raise demo.Stop("[LỖI] Tunnel chưa nối được tới Cloudflare. Kiểm tra Internet.")


def fetch(path) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": "KMG-check", "Accept": "text/html"}),
                                    timeout=20) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""


def public():
    """Trang chính mở được từ Internet, còn các trang chỉ dành cho máy chủ thì không."""
    for path, expected, mark in (("", 200, b"</html>"), ("sukien/", 200, b"</html>"), ("taikhoan/dangnhap/", 200, b'name="password"'),
                                 ("admin/", 404, b""), ("health/", 404, b""), ("__v800__/", 404, b"")):
        status, body = fetch(path)
        if status != expected or mark not in body:
            raise demo.Stop(f"[LỖI] {SITE}{path} trả về {status}, cần {expected}.")


def start():
    demo.start()
    tunnel()
    for attempt in range(6):
        try:
            public()
            break
        except (demo.Stop, OSError):
            if attempt == 5:
                raise
            time.sleep(3)
    demo.say(f"ĐÃ MỞ TRÊN INTERNET: {SITE}")
    demo.say("Giữ máy bật, có mạng và không để máy ngủ. Tắt máy thì địa chỉ này ngừng.")


def check():
    demo.check()
    if not ready():
        raise demo.Stop("[LỖI]  Tunnel chưa sẵn sàng. Chạy lại START_KMG_ONLINE.")
    demo.say("[ĐẠT]  Tunnel")
    public()
    demo.say(f"[ĐẠT]  Internet: {SITE}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "check"))
    if not rt.ONLINE:
        sys.exit("Hãy dùng START_KMG_ONLINE.bat hoặc CHECK_KMG_ONLINE.bat")
    {"start": start, "check": check}[parser.parse_args().action]()


if __name__ == "__main__":
    main()
