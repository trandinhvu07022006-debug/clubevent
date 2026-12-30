"""Lệnh vận hành chỉ dành cho bản trình diễn riêng."""
import hashlib
import json
import os
import secrets
import ssl
import subprocess
import sys
import urllib.request
import uuid
import time
from pathlib import Path

from deployment.presentation import present as blue
from .environment import QA, SCHEMA_PREFIX, HOME, HOST, HTTPS_PORT, ORIGIN_PORT, private, verify
from .provision import start_cache

ROOT = Path(__file__).resolve().parents[2]
LOCAL = f"https://localhost:{HTTPS_PORT}/"


def sha():
    return subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()


def probe():
    verify(private())
    trace = str(uuid.uuid4())
    req = urllib.request.Request(LOCAL,headers={"X-Request-ID":trace})
    with urllib.request.urlopen(req,context=ssl.create_default_context(cafile=str(HOME/"localhost.crt")),timeout=12) as response:
        if response.status != 200 or response.url != LOCAL or b"</html>" not in response.read():
            raise RuntimeError("Sai trang chủ")
    if sha()+" "+trace not in (HOME/"logs/trace.log").read_text():
        raise RuntimeError("Sai SHA hoặc origin")
    print("GREEN HTTPS, MySQL, Redis, SHA OK",sha())


def start():
    if not blue.open_port(18951):
        if QA:
            raise RuntimeError("QA requires the existing isolated demo MySQL service")
        blue.services()
    start_cache(private())
    verify(private())
    for name,port,args,cwd in [
        ("web",ORIGIN_PORT,[sys.executable,"-B","-m","deployment.full_demo.server"],ROOT),
        ("tls",HTTPS_PORT,["node",str(ROOT/"deployment/full_demo/tls.cjs")],HOME)]:
        if not blue.open_port(port):
            with (HOME/f"logs/{name}.log").open("ab") as log:
                proc = subprocess.Popen(args,cwd=cwd,stdin=subprocess.DEVNULL,stdout=log,
                                        stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
            blue.ready(proc,port)
    probe()


def stop():
    for port,pattern in [(HTTPS_PORT, "deployment[\\\\/]full_demo[\\\\/]tls.cjs"),
                         (ORIGIN_PORT, "-m deployment[.]full_demo[.]server")]:
        if not blue.open_port(port):
            continue
        script = f"""
        $listener = @(Get-NetTCPConnection -State Listen -LocalPort {port})
        if ($listener.Count -ne 1 -or $listener[0].LocalAddress -ne '127.0.0.1') {{exit 1}}
        $process = Get-CimInstance Win32_Process -Filter ("ProcessId="+$listener[0].OwningProcess)
        if ($process.CommandLine -notmatch '{pattern}') {{exit 2}}
        if ((Invoke-CimMethod -InputObject $process -MethodName GetOwnerSid).Sid -ne [Security.Principal.WindowsIdentity]::GetCurrent().User.Value) {{exit 3}}
        Stop-Process -Id $process.ProcessId -ErrorAction Stop
        """
        subprocess.run(["powershell","-NoProfile","-Command",script],check=True)


def backup():
    data = private()
    verify(data)
    path = HOME/("green-"+secrets.token_hex(8)+".sql")
    with blue.database(schema=data["schema"]), path.open("xb") as output:
        subprocess.run([blue.MYSQL/"mysqldump.exe","--no-defaults","--host=127.0.0.1","--port=18951",
                        "--protocol=TCP","--user=root","--single-transaction","--set-gtid-purged=OFF",
                        "--no-tablespaces",data["schema"]],stdout=output,check=True,
                       env={**os.environ,"MYSQL_PWD":blue.config()["root"]})
    receipt = dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   counts=blue.counts(data["schema"]),schema=data["schema"])
    path.with_suffix(".json").write_text(json.dumps(receipt))
    print("Backup DEMO",receipt["sha256"])
    return receipt


def switch(data):
    staged = HOME/"runtime.new"
    staged.write_text(json.dumps(data),encoding="utf8")
    staged.replace(HOME/"runtime.json")


def reset():
    if input("Khôi phục dữ liệu mẫu sang schema mới. Nhập RESET DEMO để tiếp tục: ") != "RESET DEMO":
        return
    original = private()
    stop()
    try:
        backup()
        baseline = json.loads((HOME/"baseline.json").read_text())
        dump = HOME/baseline["file"]
        if dump.parent != HOME or hashlib.sha256(dump.read_bytes()).hexdigest() != baseline["sha256"]:
            raise RuntimeError("Backup không hợp lệ")
        schema = SCHEMA_PREFIX+secrets.token_hex(6)
        candidate = dict(original,schema=schema,password=secrets.token_hex(32))
        with blue.database() as conn, conn.cursor() as cur:
            cur.execute("CREATE DATABASE "+schema+" CHARACTER SET utf8mb4")
            cur.execute("CREATE USER %s@'localhost' IDENTIFIED BY %s",(schema,candidate["password"]))
            cur.execute(f"GRANT SELECT,INSERT,UPDATE,DELETE ON {schema}.* TO %s@'localhost'",(schema,))
        with dump.open("rb") as stream:
            subprocess.run([blue.MYSQL/"mysql.exe","--no-defaults","--host=127.0.0.1","--protocol=TCP",
                            "--port=18951","--user=root",schema],stdin=stream,check=True,
                           env={**os.environ,"MYSQL_PWD":blue.config()["root"]})
        verify(candidate)
        if blue.counts(schema) != baseline["counts"]:
            raise RuntimeError("Sai số dòng")
        with blue.database(schema=schema) as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM django_session")
        (HOME/(original["schema"]+".json")).write_text(json.dumps(original))
        switch(candidate)
        start()
    except Exception:
        stop()
        switch(original)
        start()
        raise


if __name__ == "__main__":
    action = sys.argv[1]
    if QA and action == "online":
        raise SystemExit("QA is available on localhost only")
    if sha() != (HOME/"release.txt").read_text().strip() or subprocess.check_output(["git","status","--porcelain"],cwd=ROOT):
        raise SystemExit("Sai bản phát hành GREEN")
    if action == "stop":
        stop()
    elif action == "reset":
        reset()
    elif action == "backup":
        backup()
    elif action == "accounts":
        os.startfile(HOME/"accounts.json")
    else:
        if action == "restart":
            stop()
        start()
        if action == "local":
            chrome = Path(os.environ["ProgramFiles"])/"Google/Chrome/Application/chrome.exe"
            subprocess.Popen([chrome,"--user-data-dir="+str(HOME/"browser"),"--ignore-certificate-errors-spki-list="+json.loads((HOME/"pin.json").read_text()),LOCAL])
        if not QA and action in ("online","check","restart"):
            from deployment.presentation.live import connector, EXE, TOKEN
            if not connector():
                blue.spawn([EXE,"tunnel","--metrics","127.0.0.1:19852","run","--token-file",TOKEN],"connector")
            for attempt in range(15):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:19852/ready",timeout=2) as health:
                        if health.status == 200 and connector():
                            break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise SystemExit("Tunnel chưa sẵn sàng. Dùng 02 để chạy local.")
            redirect = subprocess.check_output([
                "curl.exe", "--silent", "--show-error", "--max-time", "12",
                "--output", "NUL", "--write-out", "%{http_code} %{redirect_url}",
                "https://"+HOST+"/"
            ], text=True)
            if not redirect.startswith("302 https://"+blue.get("access-team.json")+"/"):
                raise SystemExit("Cần xác minh lại Cloudflare Access")
            print("Cloudflare Access và Tunnel OK")
            if action == "online":
                os.startfile("https://"+HOST+"/")
