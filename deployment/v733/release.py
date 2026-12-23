"""Run only the pinned production checkout on the Windows installation."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
RUNTIME = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "KMG/production-windows"
STATE = RUNTIME / "approved-release"
REMOTE = "https://github.com/trandinhvu07022006-debug/clubevent"


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()


def selection():
    if os.name != "nt" or not os.environ.get("LOCALAPPDATA"):
        raise RuntimeError("Windows release directory required")
    manifest = json.loads((STATE / "current.json").read_text(encoding="utf-8-sig"))
    sha = manifest["sha"]
    python = ROOT.parent / "clubevent/venv/Scripts/python.exe"
    if (not re.fullmatch(r"[0-9a-f]{40}", sha) or manifest["profile"] != "PROD"
            or Path(manifest["checkout"]).resolve(strict=True) != ROOT
            or Path(sys.executable).resolve() != python.resolve(strict=True)
            or git("remote", "get-url", "origin").removesuffix(".git") != REMOTE
            or not manifest.get("branch") or git("branch", "--show-current") != manifest["branch"]
            or git("rev-parse", "HEAD") != sha or git("status", "--porcelain")):
        raise RuntimeError("Release identity mismatch")
    if not 1024 <= manifest["port"] <= 65535 or manifest["port"] in (19832, 19833, 19881):
        raise ValueError("Invalid production port")
    return manifest


def configure(m):
    sys.path.extend([str(RUNTIME / "packages"), str(RUNTIME / "coach-runtime"), str(RUNTIME)])
    from deployment.windows.backup_windows import release
    dev, prod = release.sources()
    redis_url = (RUNTIME / "redis-url").read_text().strip()
    address = urlsplit(redis_url)
    if (address.scheme, address.hostname, address.port, address.path) != ("redis", "127.0.0.1", 16379, "/0"):
        raise ValueError("Unexpected production Redis")
    site = urlsplit(m["url"])
    if site.path not in ("", "/") or site.query or site.fragment or site.username or site.password:
        raise ValueError("Invalid production URL")
    public = site.scheme == "https"
    if not public and (site.scheme, site.hostname, site.port) != ("http", "127.0.0.1", m["port"]):
        raise ValueError("Local HTTP must use the production loopback port")
    if not site.hostname or not re.fullmatch(r"[a-zA-Z0-9.-]+", site.hostname):
        raise ValueError("Invalid production hostname")
    os.environ.update(dev)
    os.environ.update({k: prod[k] for k in ("SECRET_KEY", "CERT_SIGNING_KEY", "CHAT_MASTER_KEK")})
    os.environ.update(KMG_ENV="prod", DEBUG="False", ALLOW_DEMO_SEED="False", KMG_ENV_FILE="",
                      DJANGO_SETTINGS_MODULE="deployment.v733.windows_settings", DB_ENGINE="mysql",
                      DB_NAME=release.LIVE, DB_HOST="127.0.0.1", DB_PORT="3306", DATABASE_URL="",
                      CACHE_URL=redis_url, ALLOWED_HOSTS="127.0.0.1,localhost," + site.hostname,
                      SITE_URL=m["url"], CSRF_TRUSTED_ORIGINS=m["url"], USE_HTTPS=str(public),
                      TRUST_PROXY_HEADERS="False", TRUST_X_FORWARDED_FOR="False",
                      TRUST_X_FORWARDED_HOST="False", ALLOW_WILDCARD_ALLOWED_HOSTS="False",
                      SESSION_COOKIE_SECURE=str(public), CSRF_COOKIE_SECURE=str(public),
                      SECURE_HSTS_SECONDS="31536000" if public else "0",
                      MUSIC_COACH_ENABLED="True", MUSIC_COACH_RESEARCH_ENABLED="False",
                      MUSIC_COACH_MODEL_PATH=str(RUNTIME / "hand_landmarker.task"),
                      MEDIA_ROOT=str(release.DATA / "media"), PRIVATE_VAULT_ROOT=str(release.DATA / "private_vault"),
                      KMG_RELEASE_STATIC=str(STATE / "static" / m["sha"]), LOG_ROOT=str(RUNTIME / "logs"))
    import django
    django.setup()
    from django.conf import settings
    from django.db import connection
    import redis
    if connection.vendor != "mysql" or settings.DEBUG or settings.ALLOW_DEMO_SEED:
        raise ValueError("Production profile required")
    with connection.cursor() as q:
        q.execute("SELECT DATABASE(), @@port, @@server_uuid, @@datadir")
        name, port, uuid, datadir = q.fetchone()
        if (name, port, uuid) != (release.LIVE, 3306, m["mysql_uuid"]) or Path(datadir).resolve() != Path(m["mysql_datadir"]).resolve():
            raise ValueError("Production database identity mismatch")
    if any(not path.is_dir() or path != path.resolve() for path in (settings.MEDIA_ROOT, settings.PRIVATE_VAULT_ROOT)):
        raise ValueError("Production storage mismatch")
    if not redis.Redis.from_url(redis_url, socket_timeout=3).ping():
        raise RuntimeError("Production Redis unavailable")
    return release, settings


def verify_static():
    from django.conf import settings
    from django.contrib.staticfiles import finders
    from django.contrib.staticfiles.storage import staticfiles_storage
    seen = set()
    for finder in finders.get_finders():
        for name, storage in finder.list(["CVS", ".*", "*~"]):
            relative = (Path(getattr(storage, "prefix", None) or "") / name).as_posix()
            if relative in seen:
                continue
            with storage.open(name) as src, (settings.STATIC_ROOT / relative).open("rb") as dst:
                if hashlib.file_digest(src, "sha256").digest() != hashlib.file_digest(dst, "sha256").digest():
                    raise RuntimeError("Collected static differs")
            if not (settings.STATIC_ROOT / staticfiles_storage.stored_name(relative)).is_file():
                raise RuntimeError("Missing static manifest target")
            seen.add(relative)
    if not seen:
        raise ValueError("No static sources")
    return len(seen)


def check_chat_schema(connection, applied):
    """A MySQL DDL interruption must not trigger an automatic retry."""
    with connection.cursor() as q:
        q.execute("SELECT column_name, is_nullable FROM information_schema.columns "
                  "WHERE table_schema=DATABASE() AND table_name='social_chatmessage' "
                  "AND column_name IN ('client_nonce','edited_at')")
        columns = dict(q.fetchall())
        q.execute("SELECT column_name,non_unique FROM information_schema.statistics "
                  "WHERE table_schema=DATABASE() AND table_name='social_chatmessage' "
                  "AND index_name='chat_send_once' ORDER BY seq_in_index")
        index = list(q.fetchall())
    expected = [("sender_id", 0), ("conversation_id", 0), ("client_nonce", 0)]
    if applied:
        if columns != {"client_nonce": "YES", "edited_at": "YES"} or index != expected:
            raise ValueError("Recorded chat migration does not match schema")
    elif columns or index:
        raise ValueError("Partial chat DDL detected. Stop and reconcile on an isolated clone.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "prepare", "migrate", "check", "web", "backup"))
    action = parser.parse_args().action
    m = selection()
    release, settings = configure(m)
    from django.core.management import call_command
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    ex = MigrationExecutor(connection)
    pending = ex.migration_plan(ex.loader.graph.leaf_nodes())
    if action == "plan":
        call_command("migrate", "--plan")
        return
    if action == "backup":
        from deployment.windows.backup_windows import capture, require_efs
        dest = Path("D:/KMG-Backups") / ("production-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        dest.mkdir()
        subprocess.run(["icacls", str(dest), "/inheritance:r", "/grant:r",
                        os.environ["USERDOMAIN"] + chr(92) + os.environ["USERNAME"] + ":(OI)(CI)F"], check=True)
        subprocess.run(["cipher", "/e", str(dest)], check=True)
        require_efs(dest)
        capture(dest, code=ROOT)
        return
    check_chat_schema(connection, ("social", "0002_chat_delivery") in ex.loader.applied_migrations)
    if action == "migrate":
        approved = json.loads((STATE / "migration-approval.json").read_text(encoding="utf-8-sig"))
        if ((STATE / "maintenance").is_file() and approved["sha"] == m["sha"]
                and approved["uuid"] == m["mysql_uuid"]
                and approved["plan"] == [f"{step.app_label}/{step.name}" for step, back in pending if not back]
                and not any(back for step, back in pending)):
            call_command("migrate", interactive=False)
            check_chat_schema(connection, True)
            return
        raise ValueError("Migration approval does not match plan")
    if pending:
        raise ValueError("Pending production migrations")
    if action == "prepare":
        call_command("collectstatic", interactive=False)
    count = verify_static()
    info = dict(version="V7.3.3", branch=m["branch"], commit=m["sha"], environment="PROD", database="MySQL",
                connection="verified", migrations="applied", redis="connected", ai=settings.AI_PROVIDER,
                static=count, pid=os.getpid(), port=m["port"])
    if action != "web":
        print(json.dumps(info))
        return
    from django.core.wsgi import get_wsgi_application
    from waitress import serve
    from werkzeug.middleware.shared_data import SharedDataMiddleware
    web = SharedDataMiddleware(get_wsgi_application(), {"/media": str(settings.MEDIA_ROOT)}, cache=False)
    content = json.dumps(info).encode()
    template = (ROOT / "deployment/nginx.conf.template").read_text(encoding="utf8")
    policies = {
        name: re.search(r'add_header ' + name + r' "([^"]+)"', template).group(1)
        for name in ("Content-Security-Policy", "Content-Security-Policy-Report-Only")
    }
    def application(environ, start_response):
        host = environ.get("HTTP_HOST", "").split(":")[0].lower()
        if host not in settings.ALLOWED_HOSTS:
            start_response("400 Bad Request", [])
            return [b"Invalid host"]
        path = environ.get("PATH_INFO", "")
        if path == "/__kmg_version__/":
            if host not in ("127.0.0.1", "localhost"):
                start_response("404 Not Found", [])
                return []
            start_response("200 OK", [("Content-Type", "application/json"), ("Cache-Control", "no-store")])
            return [content]
        if (STATE / "maintenance").exists():
            start_response("503 Service Unavailable", [("Cache-Control", "no-store"), ("Retry-After", "30")])
            return [b"Maintenance"]
        media = path.startswith("/media/")
        if media and not (settings.MEDIA_ROOT / path[7:]).resolve().is_relative_to(settings.MEDIA_ROOT):
            start_response("404 Not Found", [])
            return []
        def protected_start(status, headers, exc_info=None):
            protected = dict(policies)
            if media:
                protected = {"Content-Security-Policy": "sandbox; default-src 'none'"}
            protected.update({"Referrer-Policy": "same-origin", "X-Content-Type-Options": "nosniff"})
            replaced = {name.lower() for name in protected}
            headers = [(key, value) for key, value in headers if key.lower() not in replaced]
            return start_response(status, [*headers, *protected.items()], exc_info)
        return web(environ, protected_start)
    # The edge has sole responsibility for HTTPS on a public-host deployment.
    serve(application, host="127.0.0.1", port=m["port"], threads=12,
          url_scheme=urlsplit(m["url"]).scheme, clear_untrusted_proxy_headers=True)


if __name__ == "__main__":
    main()
