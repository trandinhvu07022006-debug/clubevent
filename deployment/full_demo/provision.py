"""Provision a new GREEN schema from a verified private BLUE synthetic snapshot."""
import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys

from deployment.presentation import present as blue
from .environment import HOME, MARKER, SCHEMA_PREFIX, REDIS_PORT, private, verify
import redis


def write_private(name, value):
    with (HOME/name).open("x", encoding="utf8") as output:
        json.dump(value, output)


def start_cache(data):
    client = redis.Redis(host="127.0.0.1", port=REDIS_PORT, db=1,
                         password=data["cache"], socket_timeout=3)
    if not blue.open_port(REDIS_PORT):
        with (HOME/"redis.log").open("ab") as log:
            process = subprocess.Popen([blue.REDIS, "redis.conf"], cwd=HOME, stdout=log, stderr=log,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
        blue.ready(process, REDIS_PORT)
        client.set("kmg:environment", data["cache_marker"], nx=True)
    if client.get("kmg:environment") != data["cache_marker"].encode():
        raise RuntimeError("Redis identity failed")


def provision(receipt):
    from pathlib import Path
    report = json.loads(Path(receipt).read_text(encoding="utf8"))
    folder = report["private_snapshot"]
    if not re.fullmatch(r"v737-blue-[0-9a-f]{16}", folder) or report["source"] != blue.get("active.json"):
        raise RuntimeError("Unexpected source")
    dump = blue.HOME / folder / "blue.sql"
    if hashlib.sha256(dump.read_bytes()).hexdigest() != report["sha256"] or not report["row_counts_match"]:
        raise RuntimeError("Snapshot verification failed")
    HOME.mkdir()
    principal = re.search(r"S-1-[0-9-]+", subprocess.check_output(["whoami","/user","/fo","csv","/nh"],text=True)).group()
    subprocess.run(["icacls",str(HOME),"/inheritance:r","/grant:r","*"+principal+":(OI)(CI)F","*S-1-5-18:(OI)(CI)F"],check=True)
    for directory in ("media","vault","mail","static","logs"):
        (HOME/directory).mkdir()
    data = {name: secrets.token_hex(32) for name in ("password","cache","cache_marker","secret","chat","cert")}
    schema = SCHEMA_PREFIX + secrets.token_hex(6)
    data.update(marker=MARKER,schema=schema)
    write_private("runtime.json", data)
    (HOME/"redis.conf").write_text(f'bind 127.0.0.1\nport {REDIS_PORT}\nprotected-mode yes\nrequirepass {data["cache"]}\nsave ""\nappendonly no\n',encoding="ascii")
    with blue.database() as conn, conn.cursor() as cur:
        cur.execute("CREATE DATABASE "+schema+" CHARACTER SET utf8mb4")
        cur.execute("CREATE USER %s@'localhost' IDENTIFIED BY %s", (schema,data["password"]))
        cur.execute(f"GRANT SELECT,INSERT,UPDATE,DELETE ON {schema}.* TO %s@'localhost'", (schema,))
    with dump.open("rb") as stream:
        subprocess.run([blue.MYSQL/"mysql.exe","--no-defaults","--host=127.0.0.1","--protocol=TCP","--port=18951","--user=root",schema],
                       stdin=stream,env={**os.environ,"MYSQL_PWD":blue.config()["root"]}, check=True)
    start_cache(data)
    configure_app()
    from django.contrib.auth import get_user_model
    from django.contrib.sessions.models import Session
    from django.core.management import call_command
    from django.db import transaction
    from .fixtures import rotate_fixture_keys
    rotate_fixture_keys()
    accounts = {}
    with transaction.atomic():
        Session.objects.all().delete()
        for user in get_user_model().objects.all():
            if user.username in blue.ROLES:
                accounts[user.username] = secrets.token_urlsafe(20)
                user.set_password(accounts[user.username])
            else:
                user.set_unusable_password()
            user.email = ""
            user.save(update_fields=["email","password"])
        if set(accounts) != set(blue.ROLES):
            raise RuntimeError("Missing synthetic role")
    write_private("accounts.json", accounts)
    call_command("migrate",check_unapplied=True,interactive=False,verbosity=0)
    call_command("collectstatic",interactive=False,verbosity=0)
    call_command("check")
    print("GREEN provisioned", schema)


def configure_app():
    import django
    os.environ["DJANGO_SETTINGS_MODULE"] = "deployment.full_demo.settings"
    django.setup()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt")
    provision(parser.parse_args().receipt)

