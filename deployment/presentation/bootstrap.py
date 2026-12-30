"""Kiểm tra trước khi gắn đầu nối trình diễn đầu tiên vào Tunnel; không chắc chắn thì dừng."""
import base64
import json
import os
from pathlib import Path
import subprocess
import urllib.request
from uuid import UUID

from .present import HOME, HOST, get

NAME = HOST.split(".")[0]

def verify_bootstrap():
    connector = json.loads(base64.b64decode((HOME/"tunnel.token").read_bytes(),validate=True))
    tunnel = str(UUID(get("tunnel7361.json")["id"]))
    service = str(UUID(get("vpc7361.json")["id"]))
    if connector["t"] != tunnel or get("tunnel7361.json")["name"] != NAME:
        raise RuntimeError("Wrong demo tunnel token")
    tools = Path(os.environ["LOCALAPPDATA"])/"KMG/cloudflare-staging-tools"
    env = {**os.environ,"npm_config_prefix":str(tools)}
    def command(*args):
        data=subprocess.check_output(["node",str(tools/"node_modules/wrangler/bin/wrangler.js"),*args],
                                     env=env,stderr=subprocess.DEVNULL,timeout=30)
        return json.loads(data)
    accounts=command("whoami","--json")["accounts"]
    if len(accounts)!=1 or accounts[0]["id"]!=connector["a"]:
        raise RuntimeError("Demo account mismatch")
    auth=command("auth","token","--json")
    token=next((v for k,v in auth.items() if "token" in k.lower() and isinstance(v,str) and len(v)>25),None)
    if not token:raise RuntimeError("Wrangler OAuth unavailable")
    def read(path):
        url="https://api.cloudflare.com/client/v4/accounts/"+accounts[0]["id"]+"/"+path
        req=urllib.request.Request(url,headers={"Authorization":"Bearer "+token})
        with urllib.request.urlopen(req,timeout=15) as res:
            return json.load(res)["result"]
    worker="workers/scripts/"+NAME
    bindings={b["name"]:b for b in read(worker+"/settings")["bindings"]}
    remote=read("connectivity/directory/services/"+service)
    h=remote["host"]
    if not (bindings["PUBLIC_HOST"].get("text")==HOST and bindings["MAINTENANCE"].get("text")=="1"
            and bindings["VPC_SERVICE"].get("service_id")==service and remote["name"]==NAME
            and remote["type"]=="http" and remote["http_port"]==19851 and h["ipv4"]=="127.0.0.1"
            and not h.get("hostname") and not h.get("ipv6") and h["network"]["tunnel_id"]==tunnel
            and read("cfd_tunnel/"+tunnel)["name"]==NAME
            and read("cfd_tunnel/"+tunnel+"/configurations")["config"]["ingress"]==[{"service":"http_status:404"}]
            and read(worker+"/subdomain")=={"enabled":True,"previews_enabled":False}):
        raise RuntimeError("Demo bootstrap isolation not verified")
