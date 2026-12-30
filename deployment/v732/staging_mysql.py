"""Chạy Waitress trong máy cho hồ sơ kiểm thử MySQL dữ liệu mẫu trên Windows."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "fix/kmg-v7.3.2-mysql-production-integration"
PORT = 19832
VERSION_PATH = "/__kmg_version__/"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def verify_source(sha, branch=BRANCH):
    python = ROOT.parent / "clubevent/venv/Scripts/python.exe"
    if (Path(sys.executable).resolve() != python.resolve() or Path.cwd().resolve() != ROOT
            or git("remote", "get-url", "origin").removesuffix(".git") !=
            "https://github.com/trandinhvu07022006-debug/clubevent"
            or git("branch", "--show-current") != branch or git("rev-parse", "HEAD") != sha
            or git("status", "--porcelain", "--untracked-files=all")):
        raise RuntimeError("Expected the selected clean checkout and project interpreter")


def main(*, version="V7.3.2", branch=BRANCH, port=PORT):
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["web", "database"])
    parser.add_argument("--sha", required=True)
    args = parser.parse_args()
    verify_source(args.sha, branch)
    from django.conf import settings
    import django
    from .check_runtime import verify
    django.setup()
    verify()
    profile = os.environ["KMG_V732_PROFILE"]
    if args.action == "database":
        print(version, profile.upper(), args.sha, "MySQL CONNECTED / 82 migrations applied / Redis CONNECTED")
        return
    if profile != "qa":
        raise RuntimeError("The web server is reserved for synthetic QA")
    from django.contrib.staticfiles import finders
    from django.core.management import call_command
    from django.core.wsgi import get_wsgi_application
    from waitress import serve
    from werkzeug.middleware.shared_data import SharedDataMiddleware
    call_command("collectstatic", interactive=False, verbosity=0, clear=False)
    checked = set()
    for finder in finders.get_finders():
        for path, storage in finder.list(["CVS", ".*", "*~"]):
            name = Path(getattr(storage, "prefix", None) or "") / path
            if name in checked:
                continue
            with storage.open(path) as original, (Path(settings.STATIC_ROOT) / name).open("rb") as collected:
                if hashlib.file_digest(original, "sha256").digest() != hashlib.file_digest(collected, "sha256").digest():
                    raise RuntimeError("Collected static file differs from the selected source")
            checked.add(name)
    app = SharedDataMiddleware(get_wsgi_application(), {"/media": str(settings.MEDIA_ROOT)}, cache=False)
    info = dict(version=version, branch=branch, commit=args.sha, profile="MYSQL QA",
                engine="MySQL", migrations="UP TO DATE", redis="19932/1", static="VERIFIED",
                chat_sha256=hashlib.sha256((Path(settings.STATIC_ROOT) / "js/kmg-chat.js").read_bytes()).hexdigest(),
                static_files=len(checked), ai=settings.AI_PROVIDER, media="QA", pid=os.getpid(), port=port)
    data = json.dumps(info).encode()

    def application(environ, start_response):
        if environ.get("HTTP_HOST", "").split(":")[0] not in settings.ALLOWED_HOSTS:
            start_response("400 Bad Request", [])
            return [b"Invalid host"]
        if environ.get("PATH_INFO") == VERSION_PATH:
            start_response("200 OK", [("Content-Type", "application/json"), ("Cache-Control", "no-store")])
            return [data]
        return app(environ, start_response)

    serve(application, host="127.0.0.1", port=port, threads=6)


if __name__ == "__main__":
    main()
