"""Chạy Waitress đã ghim phiên bản, chỉ cho hồ sơ kiểm thử dữ liệu mẫu."""
import argparse
import hashlib
import json
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime, timezone
from time import monotonic
from uuid import UUID, uuid4
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from deployment.v732.staging_mysql import ROOT, git, verify_source

BRANCH = "fix/kmg-v7.3.5-production-readiness"
PORT = 19835
VERSION_PATHS = {"/__kmg_version__/", "/health/version/"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build_manifest(sha):
    verify_source(sha, BRANCH)
    paths = git("ls-files", "*/migrations/*.py").splitlines()
    migrations = {path: digest(ROOT / path) for path in sorted(paths)}
    if not migrations:
        raise RuntimeError("No migration manifest")
    return {
        "branch": BRANCH, "commit": sha, "profile": "MYSQL QA", "version": "V7.3.5",
        "tree": git("rev-parse", "HEAD^{tree}"),
        "dependencies": digest(ROOT / "requirements.lock.txt"),
        "dataset": digest(ROOT / "aiassist/datasets/v2/kmg_ai_scenario_bank.jsonl"),
        "migration_count": len(paths),
        "migrations": hashlib.sha256(json.dumps(migrations, sort_keys=True).encode()).hexdigest(),
    }


def save_manifest(path, manifest):
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as tmp:
        json.dump(manifest, tmp, indent=2)
    os.replace(tmp.name, path)


def collect_assets():
    from django.conf import settings
    from django.contrib.staticfiles import finders
    from django.core.management import call_command

    call_command("collectstatic", interactive=False, verbosity=0, clear=False)
    assets = {}
    for finder in finders.get_finders():
        for filename, storage in finder.list(["CVS", ".*", "*~"]):
            name = (Path(getattr(storage, "prefix", "") or "") / filename).as_posix()
            if name in assets:
                continue
            with storage.open(filename) as original:
                source_hash = hashlib.file_digest(original, "sha256").hexdigest()
            if source_hash != digest(Path(settings.STATIC_ROOT) / name):
                raise ValueError("Wrong static artifact")
            assets[name] = source_hash
    if "js/kmg-chat.js" not in assets:
        raise ValueError("Missing chat bundle")
    return assets


def request_id(value):
    try:
        return str(UUID(value)) if value else str(uuid4())
    except (ValueError, AttributeError):
        return str(uuid4())


def access_log(web, sha, logger):
    """Chỉ ghi thông tin đầu trả lời. Đường dẫn, nội dung, lỗi và người dùng đều không ghi."""
    def handle(environ, start_response):
        identifier = request_id(environ.get("HTTP_X_REQUEST_ID"))
        started = monotonic()

        def report(status, headers, exc_info=None):
            code = int(status[:3])
            event = dict(time=datetime.now(timezone.utc).isoformat(), component="waitress",
                         environment="QA", sha=sha, request_id=identifier, status=code,
                         event="response_headers", elapsed_ms=round((monotonic() - started) * 1000, 2))
            logger.log(logging.ERROR if code >= 500 else logging.INFO, json.dumps(event))
            clean = [(k, v) for k, v in headers if k.lower() != "x-request-id"]
            return start_response(status, [*clean, ("X-Request-ID", identifier)], exc_info)

        return web(environ, report)

    return handle


def application(web, manifest):
    version = json.dumps({**manifest, "pid": os.getpid(), "port": PORT}).encode()

    def handle(environ, start_response):
        host = environ.get("HTTP_HOST", "").split(":")[0]
        path = environ.get("PATH_INFO", "")
        headers = [("Content-Type", "application/json"), ("Cache-Control", "no-store")]
        if host not in {"127.0.0.1", "localhost"}:
            start_response("400 Bad Request", headers)
            return [b"{}"]
        if path in VERSION_PATHS or path == "/health/live/":
            if environ.get("REQUEST_METHOD") not in {"GET", "HEAD"}:
                start_response("405 Method Not Allowed", headers + [("Allow", "GET, HEAD")])
                return []
            if path in VERSION_PATHS and (
                environ.get("REMOTE_ADDR") != "127.0.0.1"
                or any(k.startswith(("HTTP_X_FORWARDED_", "HTTP_FORWARDED", "HTTP_CF_")) for k in environ)
            ):
                start_response("404 Not Found", headers)
                return [b"{}"]
            start_response("200 OK", headers)
            body = version if path in VERSION_PATHS else b'{"ok":true}'
            return [] if environ["REQUEST_METHOD"] == "HEAD" else [body]
        if path == "/health/ready/":
            environ = {**environ, "PATH_INFO": "/health/"}
        return web(environ, start_response)

    return handle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify", "serve"))
    parser.add_argument("--sha", required=True)
    args = parser.parse_args()
    if (os.environ.get("DJANGO_SETTINGS_MODULE") != "config.settings_v733_mysql_qa"
            or os.environ.get("KMG_V732_PROFILE") != "qa" or not __debug__):
        raise RuntimeError("Synthetic QA profile required")
    identity = build_manifest(args.sha)
    import django
    from deployment.v732.check_runtime import verify
    from deployment.v732.restore import home
    from django.conf import settings

    django.setup()
    verify()
    directory = home() / "v735-builds" / args.sha
    if directory.resolve() != directory:
        raise ValueError("Unexpected linked build directory")
    static = directory / "static"
    if static.resolve() != static:
        raise ValueError("Linked static directory")
    settings.STATIC_ROOT = static
    settings.SITE_URL = f"http://127.0.0.1:{PORT}"
    settings.CSRF_TRUSTED_ORIGINS = [settings.SITE_URL]
    manifest = directory / "release.json"
    if args.action == "prepare":
        static.mkdir(parents=True, exist_ok=True)
        assets = collect_assets()
        save_manifest(directory / "assets.json", assets)
        save_manifest(manifest, {**identity, "static_files": len(assets),
                                 "static_sha256": digest(directory / "assets.json")})
    recorded = json.loads(manifest.read_text(encoding="utf-8"))
    if any(recorded.get(key) != value for key, value in identity.items()):
        raise RuntimeError("Build identity mismatch")
    if digest(directory / "assets.json") != recorded["static_sha256"]:
        raise RuntimeError("Asset manifest mismatch")
    assets = json.loads((directory / "assets.json").read_text(encoding="utf-8"))
    if len(assets) != recorded["static_files"] or not assets:
        raise RuntimeError("Static files missing")
    for name, checksum in assets.items():
        path = (static / name).resolve(strict=True)
        if not path.is_relative_to(static) or digest(path) != checksum:
            raise RuntimeError("Static checksum mismatch")
    verify_source(args.sha, BRANCH)
    if args.action != "serve":
        print(json.dumps(recorded))
        return
    from django.core.wsgi import get_wsgi_application
    from waitress import serve
    from werkzeug.middleware.shared_data import SharedDataMiddleware
    web = SharedDataMiddleware(get_wsgi_application(), {"/media": str(settings.MEDIA_ROOT)}, cache=False)
    logger = logging.getLogger("kmg.qa.access")
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(RotatingFileHandler(directory / "access.log", encoding="utf-8",
                                          maxBytes=2 * 1024 * 1024, backupCount=4))
    serve(access_log(application(web, recorded), args.sha, logger), host="127.0.0.1", port=PORT, threads=6,
          connection_limit=100, channel_timeout=90, max_request_body_size=25 * 1024 * 1024,
          expose_tracebacks=False, ident="KMG-QA")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit("QA failed: " + type(error).__name__)
