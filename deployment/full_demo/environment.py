"""Private Windows environment for GREEN. The demo MySQL instance also hosts BLUE."""
import json
import os
from pathlib import Path
import re

import pymysql

QA = os.environ.get("KMG_V7364_QA") == "1"
SCHEMA_PREFIX = "kmg_qa64_" if QA else "kmg_green_"
MARKER = "KMG_QA_7364" if QA else "KMG_FULL_DEMO"
# Ngoài Windows (CI) thì trỏ vào thư mục người dùng; private()/verify() vẫn từ chối nếu thiếu hồ sơ.
HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share") / "KMG" / ("full-demo-v7364-qa" if QA else "full-demo-v737")
BLUE_DATA = HOME.parent / "presentation-v7351/mysql"
HOST = "kmg-presentation-v7351.vudz.workers.dev"
REDIS_PORT = 19968 if QA else 19937
ORIGIN_PORT = 19864 if QA else 19837
HTTPS_PORT = 18464 if QA else 18437


def private():
    data = json.loads((HOME / "runtime.json").read_text(encoding="utf8"))
    if data["marker"] != MARKER or not re.fullmatch(SCHEMA_PREFIX + r"[0-9a-f]{12}", data["schema"]):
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
    import redis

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
                      SITE_URL=f"https://localhost:{HTTPS_PORT}" if QA else "https://"+HOST, ALLOWED_HOSTS="localhost,127.0.0.1,"+HOST,
                      CSRF_TRUSTED_ORIGINS=f"https://localhost:{HTTPS_PORT},https://{HOST}",
                      TRUST_PROXY_HEADERS="0", AI_PROVIDER="mock", AI_API_KEY="", AI_FALLBACK_PROVIDER="",
                      BANK_BIN="", BANK_NAME="", BANK_ACCOUNT="", BANK_ACCOUNT_NAME="", SEPAY_API_KEY="")
    return data
