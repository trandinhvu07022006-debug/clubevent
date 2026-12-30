"""Tiến trình web của bản trình diễn V8, chỉ nghe trên máy này."""
import ipaddress
import json
import os
import subprocess

from .runtime import HOST, MARKER, ONLINE, ROOT, WEB, active


def behind_worker(app):
    """Chỉ tin địa chỉ khách do Worker gắn; mọi header chuyển tiếp khác đều bỏ."""
    def wrapped(environ, start_response):
        for key in [k for k in environ if k.startswith(("HTTP_CF_", "HTTP_X_FORWARDED", "HTTP_FORWARDED"))]:
            del environ[key]
        client = environ.get("HTTP_X_KMG_CLIENT")
        if client is not None:
            try:
                environ["REMOTE_ADDR"] = str(ipaddress.ip_address(client))
            except ValueError:
                start_response("400 Bad Request", [("Content-Length", "0")])
                return [b""]
        environ["HTTP_HOST"], environ["wsgi.url_scheme"] = HOST, "https"

        def begin(status, headers, exc_info=None):
            return start_response(status, [*headers, ("X-KMG-Application", "v800")], exc_info)
        return app(environ, begin)
    return wrapped


def main():
    from django.core.wsgi import get_wsgi_application
    from waitress import serve

    application = get_wsgi_application()
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    identity = json.dumps({"marker": MARKER, "commit": commit, "schema": active()["schema"]}).encode()

    def app(environ, start_response):
        # Để công cụ kiểm tra phân biệt đúng bản đang chạy với một chương trình khác chiếm cổng.
        # Yêu cầu từ Internet cũng đến qua 127.0.0.1, nhưng Worker luôn gắn X-KMG-Client.
        if (environ.get("PATH_INFO") == "/__v800__/" and environ.get("REMOTE_ADDR") == "127.0.0.1"
                and "HTTP_X_KMG_CLIENT" not in environ):
            start_response("200 OK", [("Content-Type", "application/json"), ("Cache-Control", "no-store")])
            return [identity]
        return application(environ, start_response)

    if ONLINE:
        app = behind_worker(app)
    # Mỗi trình duyệt giữ khoảng 6 kết nối. Mặc định 100 kết nối, nhả sau 120 giây, làm trang treo từ khoảng 17 người.
    # Windows cho một vòng select tối đa 512 kết nối nên giới hạn dừng ở 450.
    serve(app, host="127.0.0.1", port=WEB, threads=12, connection_limit=450, channel_timeout=20, cleanup_interval=5,
          max_request_body_size=25 * 1024 * 1024, ident=None)


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
