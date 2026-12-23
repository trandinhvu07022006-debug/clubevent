"""Restore a Windows EFS snapshot into a fresh V7.3.2 schema only."""
import json
import os
from pathlib import Path
import re
import secrets
import time
import zipfile

from deployment.windows import backup_windows as backup


def home():
    root = Path(os.environ["KMG_V732_HOME"]).resolve(strict=True)
    if root.parent != Path("D:/KMG-Backups") or not re.fullmatch(r"v732-\d{8}-\d{6}", root.name):
        raise ValueError("Unexpected backup location")
    backup.require_efs(root)
    return root


def isolated():
    root = home()
    backup.require_efs(root / "admin")
    db = backup.pymysql.connect(host="127.0.0.1", port=18932, user="root",
                                password=(root / "admin").read_text(), autocommit=True)
    with db.cursor() as q:
        q.execute("SELECT @@server_uuid,@@port,@@datadir,@@bind_address,@@event_scheduler")
        uuid, port, location, bind, events = q.fetchone()
        if (uuid == json.loads((root / "manifest.json").read_text())["source_uuid"]
                or (port, bind, events) != (18932, "127.0.0.1", "OFF")
                or Path(location).resolve() != root / "instance"):
            raise ValueError("Wrong MySQL instance")
    return db, uuid


def restore():
    start = time.monotonic()
    root = home()
    manifest = json.loads((root / "manifest.json").read_text())
    schema = "v732_restore_" + secrets.token_hex(6)
    dest = root / schema
    dest.mkdir()
    backup.require_efs(dest)
    for name in ("database.sql", "source.zip", "files.zip"):
        with (root / name).open("rb") as f:
            if backup.digest(f) != manifest["sha256"][name]:
                raise ValueError("Digest mismatch")
    with zipfile.ZipFile(root / "source.zip") as source:
        if source.testzip():
            raise ValueError("Source CRC failure")
    with zipfile.ZipFile(root / "files.zip") as z:
        if z.testzip():
            raise ValueError("CRC failure")
        for name in z.namelist():
            if name.startswith(("config/", "media/", "private_vault/")):
                file = (dest / name).resolve()
                if not file.is_relative_to(dest):
                    raise ValueError("Invalid archive path")
                z.extract(name, dest)
                backup.require_efs(file)
                with file.open("rb") as f, z.open(name) as original:
                    if backup.digest(f) != backup.digest(original):
                        raise ValueError("Storage mismatch")
    db, uuid = isolated()
    with db, db.cursor() as q:
        q.execute("CREATE DATABASE " + schema + " CHARACTER SET utf8mb4")
        with (root / "database.sql").open("rb") as f:
            backup.client("mysql", "root", (root / "admin").read_text(), 18932,
                          ["--binary-mode", schema], stdin=f)
        db.select_db(schema)
        if backup.counts(db) != manifest["counts"]:
            raise ValueError("Table counts differ")
        from django.conf import settings
        from social.crypto import decrypt_message_text, unwrap_dek
        values = backup.release.read_env(dest / "config/.env.production")
        settings.configure(CHAT_MASTER_KEK=values["CHAT_MASTER_KEK"])
        q.execute("SELECT c.encrypted_dek,m.iv_nonce,m.ciphertext,m.conversation_id,m.sender_id "
                  "FROM social_chatmessage m JOIN social_conversation c ON c.id=m.conversation_id")
        messages = q.fetchall()
        for wrapped, nonce, ct, room, sender in messages:
            decrypt_message_text(dek=unwrap_dek(wrapped), iv_nonce=nonce, ciphertext=ct,
                                 conversation_id=room, sender_id=sender)
        if len(messages) != manifest["counts"]["social_chatmessage"]:
            raise ValueError("Orphaned message")
    receipt = dict(schema=schema, uuid=uuid, messages=len(messages), tables=len(manifest["counts"]),
                   seconds=round(time.monotonic() - start, 2))
    (dest / "receipt.json").write_text(json.dumps(receipt))
    print(schema, len(messages), receipt["seconds"])


if __name__ == "__main__":
    restore()
