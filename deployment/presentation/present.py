"""Lệnh vận hành cho bản trình diễn riêng trên Windows."""
import argparse
import base64
import datetime
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import time

import pymysql
import redis

ROOT = Path(__file__).resolve().parents[2]
HOME = Path(os.environ["LOCALAPPDATA"]) / "KMG" / "presentation-v7351"
MYSQL = Path(os.environ["ProgramFiles"]) / "MySQL/MySQL Server 8.4/bin"
REDIS = HOME.parent / "production-windows/redis/redis-server.exe"
HOST = "kmg-presentation-v7351.vudz.workers.dev"
ROLES = ["chunhiem", "covan", "truongban_cm", "thanhvien_daban", "ungvien_guest"]
HIDDEN = subprocess.CREATE_NO_WINDOW

def put(name, value):
    temp = HOME / (name + ".new")
    temp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf8")
    temp.replace(HOME / name)

def get(name):
    return json.loads((HOME / name).read_text(encoding="utf8"))

def spawn(args, name, cwd=HOME):
    with (HOME / (name + ".log")).open("ab") as log:
        return subprocess.Popen(list(map(str, args)), cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, creationflags=HIDDEN)

def open_port(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0

def ready(proc, port):
    for _ in range(150):
        if proc.poll() is not None:
            raise RuntimeError("Service exited before ready: " + str(port))
        if open_port(port):
            return
        time.sleep(.2)
    raise RuntimeError("Startup timeout: " + str(port))

def config():
    return get("private.json")

def database(user="root", schema=None):
    cfg = config()
    conn = pymysql.connect(host="127.0.0.1", port=18951, user=user,
                           password=cfg[user], database=schema, autocommit=True)
    with conn.cursor() as cur:
        cur.execute("SELECT @@port,@@datadir")
        port, datadir = cur.fetchone()
        if port != 18951 or Path(datadir).resolve() != (HOME / "mysql").resolve():
            conn.close()
            raise RuntimeError("Unexpected data directory")
    return conn

def services():
    if not open_port(18951):
        args = [MYSQL / "mysqld.exe", "--no-defaults", "--datadir="+str(HOME/"mysql"),
                "--port=18951", "--bind-address=127.0.0.1", "--mysqlx=0", "--skip-log-bin",
                "--event-scheduler=OFF", "--local-infile=0", "--secure-file-priv=NULL",
                "--innodb-buffer-pool-size=64M"]
        if (HOME/"bootstrap.sql").exists():
            args += ["--init-file="+str(HOME/"bootstrap.sql")]
        ready(spawn(args, "mysql-server"), 18951)
    for _ in range(40):
        try:
            database().close()
            break
        except pymysql.OperationalError:
            time.sleep(.25)
    else:
        raise RuntimeError("Cannot verify demo instance")
    (HOME/"bootstrap.sql").unlink(missing_ok=True)
    if not open_port(19951):
        ready(spawn([REDIS,"redis.conf"],"redis-server"),19951)
    client=redis.Redis(host="127.0.0.1",port=19951,db=1,password=config()["cache"],socket_timeout=3)
    if client.info("server")["tcp_port"]!=19951 or not client.ping():
        raise RuntimeError("Demo Redis identity failed")

def setup():
    if HOME.exists():
        raise RuntimeError("Demo directory exists. Use start or inspect the existing setup.")
    if any(open_port(n) for n in [18951,19951,19851,18451]):
        raise RuntimeError("Port already occupied")
    HOME.mkdir(parents=True)
    sid=subprocess.check_output(["whoami","/user","/fo","csv","/nh"],text=True)
    principal=re.search(r"S-1-[0-9-]+",sid).group()
    subprocess.run(["icacls",str(HOME),"/inheritance:r","/grant:r","*"+principal+":(OI)(CI)F","*S-1-5-18:(OI)(CI)F"],check=True,stdout=subprocess.DEVNULL)
    cfg={k:secrets.token_hex(32) for k in ["root","present","cache","secret","chat","cert"]}
    put("private.json",cfg)
    (HOME/"redis.conf").write_text("bind 127.0.0.1\nport 19951\nprotected-mode yes\nrequirepass "+cfg["cache"]+'\nsave ""\nappendonly no\n',encoding="ascii")
    subprocess.run([MYSQL/"mysqld.exe","--no-defaults","--initialize-insecure","--datadir="+str(HOME/"mysql")],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    (HOME/"bootstrap.sql").write_text("ALTER USER 'root'@'localhost' IDENTIFIED BY '"+cfg["root"]+"';\nCREATE USER 'present'@'localhost' IDENTIFIED BY '"+cfg["present"]+"';\n",encoding="ascii")
    services()
    keys()
    fresh(seed=True)

def keys():
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"KMG presentation localhost")])
    now=datetime.datetime.now(datetime.timezone.utc)
    crt=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
         .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5))
         .not_valid_after(now+datetime.timedelta(days=14)).add_extension(x509.SubjectAlternativeName(
             [x509.DNSName("localhost"),x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),False)
         .sign(key,hashes.SHA256()))
    (HOME/"localhost.crt").write_bytes(crt.public_bytes(serialization.Encoding.PEM))
    (HOME/"localhost.key").write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    spki=key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    put("pin.json",base64.b64encode(hashlib.sha256(spki).digest()).decode())

def validate(schema):
    if not re.fullmatch("kmg_present_[a-f0-9]{12}",schema):
        raise ValueError("Not a presentation schema")

def configure(schema, admin=False):
    validate(schema)
    c=config()
    os.environ.update(KMG_ENV_FILE="",DJANGO_SETTINGS_MODULE="deployment.presentation.settings",
        KMG_ENV="staging",DEBUG="0",USE_HTTPS="1",TRUST_PROXY_HEADERS="0",DB_ENGINE="mysql",
        DB_HOST="127.0.0.1",DB_PORT="18951",DB_NAME=schema,DB_USER="root" if admin else "present",
        DB_PASSWORD=c["root" if admin else "present"],DATABASE_URL="",ALLOW_DEMO_SEED="False",
        SITE_URL="https://"+HOST,ALLOWED_HOSTS="localhost,127.0.0.1,"+HOST,
        CSRF_TRUSTED_ORIGINS="https://"+HOST+",https://localhost:18451",
        SECRET_KEY=c["secret"],CHAT_MASTER_KEK=c["chat"],CERT_SIGNING_KEY=c["cert"],
        CACHE_URL="redis://:"+c["cache"]+"@127.0.0.1:19951/1",AI_PROVIDER="local",
        MEDIA_ROOT=str(HOME/"media"),PRIVATE_VAULT_ROOT=str(HOME/"vault"),LOG_ROOT=str(HOME/"logs"))
    import django
    django.setup()

def fresh(seed):
    services()
    schema="kmg_present_"+secrets.token_hex(6)
    with database() as db, db.cursor() as c:
        c.execute("CREATE DATABASE "+schema+" CHARACTER SET utf8mb4")
        c.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON "+schema+".* TO 'present'@'localhost'")
    configure(schema,True)
    from django.conf import settings
    from django.core.management import call_command
    from django.contrib.auth import get_user_model
    if seed:
        from django.test.utils import override_settings
        call_command("migrate",interactive=False,verbosity=0)
        with override_settings(ALLOW_DEMO_SEED=True):
            for command in ("seed_kmg","seed_demo","seed_staging","seed_ai_knowledge"):
                call_command(command,stdout=open(os.devnull,"w"))
        accounts={}
        for user in get_user_model().objects.all():
            if user.username in ROLES:
                accounts[user.username]=secrets.token_urlsafe(18)
                user.set_password(accounts[user.username])
                user.is_superuser=False
                user.is_staff=False
            else:
                user.set_unusable_password()
            user.email=""
            user.save()
        if set(accounts)!=set(ROLES):
            raise RuntimeError("Missing demo role")
        put("accounts.json",accounts)
        call_command("collectstatic",interactive=False,verbosity=0)
    else:
        snap=get("backup.json")
        dump=HOME/snap["filename"]
        if hashlib.sha256(dump.read_bytes()).hexdigest()!=snap["sha256"]:
            raise RuntimeError("Backup hash mismatch")
        with dump.open("rb") as data:
            mysql_client("mysql",schema,stdin=data)
        if counts(schema)!=snap["counts"]:
            raise RuntimeError("Row reconciliation failed")
        from django.contrib.sessions.models import Session
        Session.objects.all().delete()
    put("active.json",schema)
    print("Selected a verified demo schema. Start the web process to use it.")

def counts(schema):
    with database(schema=schema) as db,db.cursor() as c:
        c.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
        names=[r[0] for r in c.fetchall()]
        rows={}
        for n in names:
            if not re.fullmatch(r"\w+",n):
                raise ValueError("Unexpected table name")
            c.execute("SELECT COUNT(*) FROM "+n)
            rows[n]=c.fetchone()[0]
        return rows

def mysql_client(tool,schema,**streams):
    validate(schema)
    env={**os.environ,"MYSQL_PWD":config()["root"]}
    flags=["--single-transaction","--set-gtid-purged=OFF","--no-tablespaces"] if tool=="mysqldump" else []
    subprocess.run([MYSQL/(tool+".exe"),"--no-defaults","--host=127.0.0.1","--port=18951","--protocol=TCP","--user=root",*flags,schema],check=True,env=env,**streams)

def backup():
    schema=get("active.json");validate(schema)
    rows=counts(schema)
    path=HOME/("snapshot-"+secrets.token_hex(6)+".sql")
    with path.open("xb") as f:
        mysql_client("mysqldump",schema,stdout=f)
    put("backup.json",dict(filename=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),counts=rows))
    print("Backup stored privately.",len(rows),"tables")

def web():
    schema=get("active.json")
    services()
    database("present",schema).close()
    configure(schema)
    from django.core.wsgi import get_wsgi_application
    from waitress import serve
    application = get_wsgi_application()
    sha = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    put("origin-identity.json", {"sha":sha,"pid":os.getpid(),"schema":schema})
    from logging.handlers import RotatingFileHandler
    import logging
    audit = logging.getLogger("kmg.presentation.trace")
    audit.setLevel(logging.INFO)
    audit.propagate = False
    audit.addHandler(RotatingFileHandler(HOME/"trace.log",maxBytes=262144,backupCount=2))
    def traced(environ,start_response):
        trace = environ.get("HTTP_X_REQUEST_ID","")
        if re.fullmatch(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}",trace):
            audit.info("%s %s",sha,trace)
        return application(environ,start_response)
    serve(traced,host="127.0.0.1",port=19851,url_scheme="https",threads=6,
          max_request_body_size=32768)

def start():
    services()
    if not open_port(19851):
        ready(spawn([sys.executable,"-B","-m","deployment.presentation.present","web"],"origin",ROOT),19851)
    if not open_port(18451):
        ready(spawn(["node",ROOT/"deployment/presentation/tls.cjs"],"tls"),18451)
    # Chứng thư đã ghim và câu trả lời riêng của bản phát hành cho biết cổng có bị chương trình khác chiếm không.
    import ssl, urllib.request
    ctx=ssl.create_default_context(cafile=str(HOME/"localhost.crt"))
    with urllib.request.urlopen("https://localhost:18451/demo/status/",context=ctx,timeout=8) as response:
        if json.load(response)!={"version":"V7.3.5.1","mode":"synthetic"}:
            raise RuntimeError("Unexpected local origin")
    print("Ready https://localhost:18451/demo/")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["setup","web","start","backup","reset","open"])
    action=parser.parse_args().action
    if action in ("backup","reset") and open_port(19851):
        raise SystemExit("Stop the demo origin before backup/reset.")
    if action=="reset":fresh(False)
    elif action=="open":
        start()
        chrome=Path(os.environ["ProgramFiles"])/"Google/Chrome/Application/chrome.exe"
        subprocess.Popen([chrome,"--user-data-dir="+str(HOME/"browser"),"--ignore-certificate-errors-spki-list="+get("pin.json"),"https://localhost:18451/demo/"])
    else:globals()[action]()
