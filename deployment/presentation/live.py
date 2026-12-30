"""Kiểm tra trước phát hành và điều khiển đầu nối của riêng bản trình diễn."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request

from .present import HOME, HOST, ROOT, database, get, open_port, spawn, start
from .bootstrap import verify_bootstrap

EXE = HOME.parent / "cloudflared-2026.12.2.exe"
TOKEN = HOME / "tunnel.token"
URL = "https://"+HOST+"/demo/"

def connector():
    if not open_port(19852):
        return None
    # Chỉ đọc thông tin tiến trình và SID của Windows, không đọc giá trị token.
    ps = """$l=@(Get-NetTCPConnection -State Listen -LocalPort 19852)
if($l.Count -ne 1 -or $l[0].LocalAddress -ne '127.0.0.1'){exit 1}
$p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$l[0].OwningProcess)
if((Invoke-CimMethod -InputObject $p -MethodName GetOwnerSid).Sid -ne [Security.Principal.WindowsIdentity]::GetCurrent().User.Value){exit 2}
@{pid=$p.ProcessId;exe=$p.ExecutablePath;cmd=$p.CommandLine}|ConvertTo-Json"""
    p=json.loads(subprocess.check_output(["powershell","-NoProfile","-Command",ps],text=True))
    expected=subprocess.list2cmdline(list(map(str,[EXE,"tunnel","--metrics","127.0.0.1:19852","run","--token-file",TOKEN])))
    if Path(p["exe"])!=EXE or p["cmd"].strip()!=expected:
        raise RuntimeError("Wrong connector")
    return int(p["pid"])

def check():
    from .present import config
    import redis
    ident=get("origin-identity.json")
    sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    changes=subprocess.check_output(["git","status","--porcelain"],cwd=ROOT)
    if sha!=ident["sha"] or changes or ident["schema"]!=get("active.json"):
        raise RuntimeError("Demo SHA/schema mismatch or dirty checkout")
    with database("present",get("active.json")) as conn:
        conn.ping(reconnect=False)
    print("MySQL 18951 OK")
    if not redis.Redis(host="127.0.0.1",port=19951,db=1,password=config()["cache"],socket_timeout=3).ping():
        raise RuntimeError("Demo cache failed")
    print("Redis 19951/1 OK")
    proc=subprocess.check_output(["powershell","-NoProfile","-Command","(Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort 19851).OwningProcess"],text=True)
    if int(proc.strip())!=ident["pid"]:
        raise RuntimeError("Unexpected web PID")
    trace=__import__('uuid').uuid4()
    req=urllib.request.Request("http://127.0.0.1:19851/demo/status/",headers={"X-Request-ID":str(trace)})
    with urllib.request.urlopen(req,timeout=5) as resp:
        if json.load(resp)["mode"]!="synthetic":raise RuntimeError("Wrong origin")
    if f"{sha} {trace}" not in (HOME/"trace.log").read_text():raise RuntimeError("Origin trace mismatch")
    print("Origin OK",sha,"Local backup: https://localhost:18451/demo/")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["open","stop","restart","check","bootstrap","stop-bootstrap"])
    action=parser.parse_args().action
    if action in ("stop","restart","stop-bootstrap"):
        pid=connector()
        if pid:subprocess.run(["taskkill","/F","/PID",str(pid)],check=True)
        if action=="stop-bootstrap":return 0
        subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(ROOT/"deployment/presentation/Demo.ps1"),"stop"],check=True)
        if action=="stop":return 0
    if action!="check":start()
    check()
    if action=="bootstrap":
        verify_bootstrap()
    elif not (HOME/"access-verified.json").is_file() or not TOKEN.is_file():
        print("ONLINE PENDING. Use OPEN_LOCAL_BACKUP.cmd.")
        return 2
    else:
        receipt=get("access-verified.json")
        if receipt.get("sha")!=get("origin-identity.json")["sha"] or receipt.get("url")!=URL or receipt.get("owner_verified") is not True:
            raise RuntimeError("Access acceptance receipt mismatch")
    if not connector() and action!="check":
        proc=spawn([EXE,"tunnel","--metrics","127.0.0.1:19852","run","--token-file",TOKEN],"connector")
        for _ in range(40):
            if proc.poll() is not None:raise RuntimeError("Connector exited")
            if open_port(19852):break
            time.sleep(.25)
    if not connector():raise RuntimeError("No demo connector")
    for attempt in range(20):
        try:
            with urllib.request.urlopen("http://127.0.0.1:19852/ready",timeout=5) as res:
                if res.status==200:break
        except OSError:
            if attempt==19:raise
        time.sleep(.5)
    else:raise RuntimeError("Tunnel unavailable")
    if action in ("open","restart"):os.startfile(URL)
    return 0

if __name__=="__main__":
    sys.exit(main())
