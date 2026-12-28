"""Private Windows environment for GREEN. The demo MySQL instance also hosts BLUE."""
import json
import os
from pathlib import Path
import re

import pymysql
import redis

HOME = Path(os.environ["LOCALAPPDATA"]) / "KMG/full-demo-v7363-qa"
BLUE_DATA = HOME.parent / "presentation-v7351/mysql"
HOST = "kmg-presentation-v7351.vudz.workers.dev"
REDIS_PORT = 19963
ORIGIN_PORT = 19863
HTTPS_PORT = 18463


def private():
    data = json.loads((HOME / "runtime.json").read_text(encoding="utf8"))
    if data["marker"] != "KMG_QA_7363" or not re.fullmatch(r"kmg_qa63_[0-9a-f]{12}", data["schema"]):
        raise RuntimeError("Invalid GREEN identity")
    return data


def verify(data):
    for directory in [HOME, *(HOME / name for name in ("vault", "media", "mail", "static", "logs"))]:
        if directory.resolve() != directory or not directory.is_dir():
            raise RuntimeError("Unexpected GREEN storage")
    with pymysql.connect(host="127.0.0.1", port=18951, database=data["schema"],
                         user=data["schema"], password=data["password"], connect_timeout=3) as conn, conn.cursor() as cur:
        cur.execute("SELECT DATABASE(),CURRENT_USER(),@@port,@@datadir")
        schema, user, port, directory = cur.fetchone()
        if (schema, user, port, Path(directory).resolve()) != (data["schema"], data["schema"]+"@localhost", 18951, BLUE_DATA.resolve()):
            raise RuntimeError("Unexpected MySQL runtime")
    cache = redis.Redis(host="127.0.0.1", port=REDIS_PORT, db=1, password=data["cache"], socket_timeout=3)
    server = cache.info("server")
    if server["tcp_port"] != REDIS_PORT or cache.get("kmg:environment") != data["cache_marker"].encode():
        raise RuntimeError("Unexpected GREEN cache")


def configure():
    data = private()
    verify(data)
    os.environ.update(KMG_ENV_FILE="", KMG_ENV="staging", DEBUG="0", USE_HTTPS="1",
                      DB_ENGINE="mysql", DB_HOST="127.0.0.1", DB_PORT="18951", DB_NAME=data["schema"],
                      DB_USER=data["schema"], DB_PASSWORD=data["password"], DATABASE_URL="",
                      CACHE_URL=f"redis://:{data['cache']}@127.0.0.1:{REDIS_PORT}/1",
                      SECRET_KEY=data["secret"], CERT_SIGNING_KEY=data["cert"], CHAT_MASTER_KEK=data["chat"],
                      MEDIA_ROOT=str(HOME/"media"), PRIVATE_VAULT_ROOT=str(HOME/"vault"), LOG_ROOT=str(HOME/"logs"),
                      SITE_URL="https://"+HOST, ALLOWED_HOSTS="localhost,127.0.0.1,"+HOST,
                      CSRF_TRUSTED_ORIGINS=f"https://localhost:{HTTPS_PORT},https://{HOST}",
                      TRUST_PROXY_HEADERS="0", AI_PROVIDER="mock", AI_API_KEY="", AI_FALLBACK_PROVIDER="",
                      BANK_BIN="", BANK_NAME="", BANK_ACCOUNT="", BANK_ACCOUNT_NAME="", SEPAY_API_KEY="")
    return data
