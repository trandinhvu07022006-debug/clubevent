"""Mở chế độ soi lỗi hình ảnh và Dataset Lab, chỉ trên địa chỉ IPv4 của máy này."""

import argparse
import base64
import binascii
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sys

from ..detector import MAX_BYTES, DetectorUnavailable, decode_jpeg, detect
from .annotations import validate_sample
from .pipeline import compare, describe_hands, project_fingertips

ASSETS = Path(__file__).with_name("assets")
ROUTES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/lab.js": ("lab.js", "text/javascript; charset=utf-8"),
    "/lab.css": ("lab.css", "text/css; charset=utf-8"),
}


class LabServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, model):
        self.model = model
        self.token = secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1", port), LabHandler)


class LabHandler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def log_message(self, *args):
        pass

    def _send(self, status, mime, body):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                         "img-src 'self' blob: data:; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, body):
        self._send(status, "application/json; charset=utf-8", json.dumps(body, allow_nan=False).encode())

    def _local(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self._local() or self.path not in ROUTES:
            self._json(404, {"error": "Không tìm thấy."})
            return
        filename, mime = ROUTES[self.path]
        payload = (ASSETS / filename).read_bytes()
        if self.path == "/":
            payload = payload.replace(b"__LAB_TOKEN__", self.server.token.encode("ascii"))
        self._send(200, mime, payload)

    def do_POST(self):
        if not self._local() or self.path != "/inspect":
            self._json(404, {"error": "Không tìm thấy."})
            return
        token = self.headers.get("X-Research-Token", "").encode("utf-8")
        if not compare_digest(token, self.server.token.encode("ascii")):
            self._json(403, {"error": "Phiên Dataset Lab không hợp lệ. Tải lại trang."})
            return
        if self.headers.get_content_type() != "application/json":
            self._json(415, {"error": "Yêu cầu JSON."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1_350_000:
                self._json(413, {"error": "Kích thước yêu cầu không hợp lệ."})
                return
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object.")
            self._json(200, self._inspect(payload))
        except (TypeError, ValueError, binascii.Error, RecursionError) as exc:
            self._json(400, {"error": str(exc)})
        except DetectorUnavailable:
            self._json(503, {"error": "Cần MediaPipe và checkpoint cục bộ để chạy tầng phát hiện."})

    def _inspect(self, payload):
        stage = payload.get("stage")
        if stage == "detect":
            image = payload.get("image")
            if not isinstance(image, str) or len(image) > ((MAX_BYTES + 2) // 3) * 4:
                raise ValueError("Invalid JPEG size.")
            frame = decode_jpeg(base64.b64decode(image, validate=True))
            return {"hands": describe_hands(detect(frame, self.server.model))}
        if stage == "project":
            return project_fingertips(payload.get("corners"), payload.get("tips"),
                                      payload.get("method"), payload.get("wire_ends"))
        if stage == "compare":
            return compare(payload.get("chord"), payload.get("cells"), payload.get("reason"))
        if stage == "validate":
            validate_sample(payload.get("sample"), reviewed=payload.get("reviewed") is True)
            return {"valid": True}
        raise ValueError("Unknown pipeline stage.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, help="Local Hand Landmarker checkpoint, required for detection.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        parser.error("Run the research lab in Python 3.12.")
    if args.model is not None and not args.model.is_file():
        parser.error("Checkpoint file does not exist.")
    with LabServer(args.port, args.model) as server:
        print(f"Dataset Lab and CV Debug Mode: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
