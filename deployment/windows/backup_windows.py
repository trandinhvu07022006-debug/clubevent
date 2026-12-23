"""Capture the installed Windows runtime into a new, owner-protected EFS directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import zipfile

ROOT = Path(os.environ["LOCALAPPDATA"]) / "KMG/production-windows"
sys.path[:0] = [str(ROOT), str(ROOT / "packages")]
import release_config as release
import pymysql

BIN = Path(os.environ["ProgramFiles"]) / "MySQL/MySQL Server 8.4/bin"

def digest(file):
    return hashlib.file_digest(file, "sha256").hexdigest()

def counts(connection):
    with connection.cursor() as cursor:
        cursor.execute("SHOW FULL TABLES")
        tables = [name for name, kind in cursor.fetchall() if kind == "BASE TABLE"]
        result = {}
        for name in tables:
            if not re.fullmatch(r"[A-Za-z0-9_]+", name):
                raise ValueError("Invalid table name")
            cursor.execute(f"SELECT COUNT(*) FROM `{name}`")
            result[name] = cursor.fetchone()[0]
        return result

def require_efs(path):
    if not path.stat().st_file_attributes & 0x4000:
        raise RuntimeError("EFS is required before writing private material")

def client(command, user, password, port, args, **io):
    subprocess.run([BIN / (command+".exe"), "--no-defaults", "--protocol=TCP",
                    "--host=127.0.0.1", f"--port={port}", "--user="+user, *args],
                   env=dict(os.environ, MYSQL_PWD=password), check=True,
                   stderr=subprocess.DEVNULL, timeout=600, **io)

def capture(directory, *, code=None):
    code = release.CODE if code is None else code
    if any(directory.iterdir()): raise RuntimeError("Destination must be empty")
    require_efs(directory)
    dev, _ = release.sources()
    with release.dbconn(release.LIVE) as db:
        with db.cursor() as q:
            q.execute("SELECT DATABASE(),@@port,@@server_uuid")
            schema, port, uuid = q.fetchone()
            if schema != release.LIVE or port != 3306: raise RuntimeError("Source mismatch")
            q.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE' AND engine <> 'InnoDB'")
            if q.fetchone()[0]: raise RuntimeError("Snapshot requires InnoDB")
            q.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY")
        baseline = counts(db)
    sql = directory/"database.sql"
    with sql.open("xb") as out:
        require_efs(sql)
        client("mysqldump",dev["DB_USER"],dev["DB_PASSWORD"],port,["--single-transaction","--quick","--hex-blob","--no-tablespaces","--set-gtid-purged=OFF","--routines","--events","--triggers",schema],stdout=out)
    runtime_files = [*ROOT.glob("*.py"), *ROOT.glob("*.task"), ROOT/"redis-url", ROOT/"redis-local.conf", ROOT/"release-enabled"]
    sources = {f"runtime/{p.name}":p for p in runtime_files if p.is_file()}
    for name in [".env",".env.production"]: sources["config/"+name]=release.DATA/name
    for name in ["media","private_vault"]:
        root=release.DATA/name
        if not root.is_dir(): raise FileNotFoundError(name)
        for p in root.rglob("*"):
            if p.is_symlink() or p.is_junction(): raise ValueError("Linked storage")
            if p.is_file(): sources[name+"/"+p.relative_to(root).as_posix()]=p
    files = directory/"files.zip"
    with files.open("xb") as out:
        require_efs(files)
        with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as archive:
            for name,p in sources.items(): archive.write(p,name)
            xml=subprocess.check_output(["schtasks","/Query","/TN","KMG-Production-web","/XML"])
            archive.writestr("runtime/web-task.xml",xml)
    with zipfile.ZipFile(files) as archive:
        for name,p in sources.items():
            with archive.open(name) as a,p.open("rb") as b:
                if digest(a)!=digest(b): raise ValueError("File changed during backup")
    commit=subprocess.check_output(["git","-C",code,"rev-parse","HEAD"],text=True).strip()
    if subprocess.check_output(["git","-C",code,"status","--porcelain","--untracked-files=no"]): raise RuntimeError("Runtime has modified tracked files")
    subprocess.run(["git","-C",code,"archive","--format=zip","-o",directory/"source.zip",commit],check=True)
    manifest={"source_sha":commit,"source_uuid":uuid,"counts":baseline,"sha256":{}}
    for p in (sql,files,directory/"source.zip"):
        require_efs(p)
        with p.open("rb") as f: manifest["sha256"][p.name]=digest(f)
    (directory/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
    print("Captured",len(baseline),"tables and",len(sources),"files")

def rehearse(directory):
    require_efs(directory)
    started=time.monotonic()
    m=json.loads((directory/"manifest.json").read_text())
    for name in ["database.sql","files.zip","source.zip"]:
        with (directory/name).open("rb") as f:
            if digest(f)!=m["sha256"][name]: raise ValueError("Checksum mismatch")
    target=json.loads((ROOT.parent/"phase01-staging/restore-instance.json").read_text(encoding="utf-8"))
    target_root=Path(target["root"]).resolve(strict=True)
    access=(target_root/target["access"]).resolve(strict=True)
    if not access.is_relative_to(target_root) or not target_root.is_relative_to(ROOT) or target["port"]==3306:
        raise ValueError("Unexpected rehearsal configuration")
    stage_password=access.read_text()
    conn=pymysql.connect(host="127.0.0.1",port=target["port"],user="root",password=stage_password)
    schema="kmg_restore_"+time.strftime("%Y%m%d_%H%M%S")
    with conn,conn.cursor() as q:
        q.execute("SELECT @@port,@@server_uuid,@@datadir")
        port,uuid,datadir=q.fetchone()
        if port!=target["port"] or uuid==m["source_uuid"] or not Path(datadir).resolve().is_relative_to(target_root): raise ValueError("Isolated instance mismatch")
        q.execute("CREATE DATABASE "+schema+" CHARACTER SET utf8mb4")
        with (directory/"database.sql").open("rb") as f:
            client("mysql","root",stage_password,port,["--binary-mode",schema],stdin=f)
        conn.select_db(schema)
        if counts(conn)!=m["counts"]: raise ValueError("Record counts differ")
        with zipfile.ZipFile(directory/"files.zip") as archive:
            if archive.testzip(): raise ValueError("Archive CRC failure")
            restore=directory/("verify-"+schema)
            restore.mkdir()
            for name in archive.namelist():
                if name.startswith(("media/","private_vault/","config/")):
                    p=(restore/name).resolve()
                    if not p.is_relative_to(restore.resolve()): raise ValueError("Invalid path")
                    archive.extract(name,restore)
                    require_efs(p)
                    with p.open("rb") as out,archive.open(name) as original:
                        if digest(out)!=digest(original): raise ValueError("Restored file mismatch")
        values=release.read_env(restore/"config/.env")
        values.update(release.read_env(restore/"config/.env.production"))
        from django.conf import settings
        settings.configure(CHAT_MASTER_KEK=values["CHAT_MASTER_KEK"])
        sys.path.insert(0,str(release.CODE))
        from social.crypto import decrypt_message_text,unwrap_dek
        q.execute("SELECT c.encrypted_dek,m.iv_nonce,m.ciphertext,m.conversation_id,m.sender_id FROM social_chatmessage m JOIN social_conversation c ON c.id=m.conversation_id")
        checked=0
        for wrapped,nonce,ct,room,sender in q.fetchall():
            decrypt_message_text(dek=unwrap_dek(wrapped),iv_nonce=nonce,ciphertext=ct,conversation_id=room,sender_id=sender)
            checked+=1
    receipt={"tables":len(m["counts"]),"verified_messages":checked,"seconds":round(time.monotonic()-started,2),"schema":schema}
    (directory/"restore-result.json").write_text(json.dumps(receipt))
    print(receipt)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["capture","rehearse"])
    parser.add_argument("directory",type=Path)
    args=parser.parse_args()
    {"capture":capture,"rehearse":rehearse}[args.action](args.directory)
