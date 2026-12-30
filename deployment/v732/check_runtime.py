"""Chạy trước khi mở bản kiểm thử hoặc quản lý bản sao tách riêng."""
import json
import os
from pathlib import Path

from .restore import home


def verify(ready=True):
    from django.conf import settings
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    import redis

    root = home()
    meta = json.loads((root / "profile.json").read_text())
    profile = os.environ["KMG_V732_PROFILE"]
    schema = "v732_qa" if profile == "qa" else meta["schema"]
    db = connection.settings_dict
    candidate = settings.SETTINGS_MODULE == "config.settings_v733_mysql_qa"
    if ((candidate and profile != "qa")
            or settings.SETTINGS_MODULE not in ("config.settings_v732_mysql_staging", "config.settings_v733_mysql_qa")
            or settings.AI_PROVIDER != "mock" or settings.AI_API_KEY
            or settings.EMAIL_BACKEND != "django.core.mail.backends.locmem.EmailBackend"
            or (connection.vendor, db["NAME"], db["HOST"], str(db["PORT"])) !=
            ("mysql", schema, "127.0.0.1", "18932")):
        raise RuntimeError("Unexpected application profile")
    for path, folder in [(settings.MEDIA_ROOT, "media"), (settings.PRIVATE_VAULT_ROOT, "private_vault"),
                         (settings.STATIC_ROOT, "static-v733" if candidate else "static")]:
        if Path(path).resolve(strict=True) != root / schema / folder:
            raise RuntimeError("Wrong storage")
    with connection.cursor() as q:
        q.execute("SELECT DATABASE(),@@port,@@server_uuid,@@datadir,@@bind_address")
        name, port, uuid, location, bind = q.fetchone()
        if ((name, port, uuid, bind) != (schema, 18932, meta["uuid"], "127.0.0.1")
                or Path(location).resolve() != root / "instance"):
            raise RuntimeError("Wrong server")
    cache = settings.CACHES["default"]
    if (cache["LOCATION"] != f"redis://:{(root / 'redis').read_text()}@127.0.0.1:19932/1"
            or cache["KEY_PREFIX"] != ("kmg733_" if candidate else "kmg732_") + schema
            or cache["BACKEND"] != "django.core.cache.backends.redis.RedisCache"):
        raise RuntimeError("Wrong Redis")
    client = redis.Redis.from_url(cache["LOCATION"], socket_timeout=2)
    if not client.ping() or client.info("server")["tcp_port"] != 19932:
        raise RuntimeError("Redis not available")
    ex = MigrationExecutor(connection)
    plan = ex.migration_plan(ex.loader.graph.leaf_nodes())
    if ready and plan:
        raise RuntimeError("Pending migrations")
    return [(m.app_label, m.name) for m, backward in plan]
