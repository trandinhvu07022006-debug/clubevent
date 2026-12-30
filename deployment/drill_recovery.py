"""Diễn tập khôi phục KMG trên hai máy chủ MySQL 8.4 tạm, chỉ trong máy."""

import argparse
from contextlib import closing, contextmanager
from datetime import timedelta
import errno
from io import StringIO
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile
from time import monotonic, sleep
from unittest.mock import patch

from deployment import backup_restore as recovery, dr_checks, mysql_backup, volume_archive


@contextmanager
def disposable_mysql(directory):
    from pymysql.err import OperationalError

    datadir = directory / "data"
    if datadir.exists():
        raise RuntimeError("A new drill data directory is required")
    directory.mkdir()
    executable = mysql_backup.resolve_mysql_tool("mysqld")
    options = [executable, "--no-defaults", f"--datadir={datadir}"]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        options += ["--user=root"]
    subprocess.run([*options, "--initialize-insecure", f"--log-error={directory / 'init.log'}"],
                   timeout=120, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    pid_file = directory / "mysqld.pid"
    server = subprocess.Popen(
        [*options, f"--port={port}", "--bind-address=127.0.0.1", "--mysqlx=OFF",
         f"--log-error={directory / 'server.log'}", f"--pid-file={pid_file}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    credentials = dict(host="127.0.0.1", port=port, database=None, user="root", password="", timeout=5)
    verified = False
    try:
        deadline = monotonic() + 60
        while True:
            try:
                admin = dr_checks.connect(**credentials)
                break
            except (OSError, OperationalError):
                if monotonic() > deadline or server.poll() is not None:
                    raise RuntimeError("Disposable MySQL did not start") from None
                sleep(0.25)
        with closing(admin):
            with admin.cursor() as cursor:
                cursor.execute("SELECT @@datadir, @@server_uuid, VERSION()")
                actual_path, uuid, version = cursor.fetchone()
                if Path(actual_path).resolve() != datadir.resolve() or not version.startswith("8.4."):
                    raise RuntimeError("Unexpected MySQL server. No database was touched.")
                verified = True
                password = secrets.token_hex(32)
                cursor.execute("ALTER USER 'root'@'localhost' IDENTIFIED BY %s", (password,))
                credentials["password"] = password
        yield credentials, uuid, version
    finally:
        # Windows có thể thay tiến trình khởi động bằng tiến trình máy chủ thứ hai. Tắt máy chủ
        # theo đúng danh tính đã xác minh trước, rồi mới động tới tiến trình khởi động.
        if verified:
            try:
                with closing(dr_checks.connect(**credentials)) as admin, admin.cursor() as cursor:
                    cursor.execute("SELECT @@datadir")
                    if Path(cursor.fetchone()[0]).resolve() != datadir.resolve():
                        raise RuntimeError("Refusing to shut down a server outside the drill directory")
                    cursor.execute("SHUTDOWN")
            except OperationalError:
                # MySQL có thể ngắt kết nối ngay khi nhận lệnh SHUTDOWN.
                pass
            until = monotonic() + 20
            while pid_file.exists() and monotonic() < until:
                sleep(0.2)
            if pid_file.exists():
                raise RuntimeError("Disposable MySQL did not stop; keep its directory isolated")
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=20)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=10)


def new_database(credentials, name):
    if not name.startswith("test_kmg_dr_") or not recovery.IDENTIFIER.fullmatch(name):
        raise ValueError("Only synthetic recovery schemas are supported")
    with closing(dr_checks.connect(**credentials)) as admin, admin.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE {dr_checks.quote(name)} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")


def storage(directory):
    directory.mkdir()
    for kind in ("media", "private_vault"):
        (directory / kind).mkdir()
    return {"storage_root": directory, "media_root": directory / "media", "vault_root": directory / "private_vault"}


@contextmanager
def django_target(credentials, name, roots, keys):
    from django.db import connection
    from django.test import override_settings

    original = dict(connection.settings_dict)
    connection.close()
    connection.settings_dict.update(NAME=name, HOST=credentials["host"], PORT=str(credentials["port"]),
                                    USER=credentials["user"], PASSWORD=credentials["password"])
    try:
        with override_settings(MEDIA_ROOT=roots["media_root"], PRIVATE_VAULT_ROOT=roots["vault_root"], **keys):
            yield
    finally:
        connection.close()
        connection.settings_dict.update(original)


def seed_application(scale, roots):
    from django.core.management import call_command
    from django.utils import timezone
    from accounts.models import User
    from events.models import Event, EventStatus
    from events.services import cert_token
    from music_coach_data.models import Instrument
    from registrations.models import Ticket, TicketStatus, TicketType
    from social.crypto import encrypt_message_text, generate_wrapped_dek, unwrap_dek
    from social.models import ChatMessage, Conversation, ConversationMember, ConversationType

    sink = StringIO()
    call_command("migrate", interactive=False, verbosity=0, stdout=sink)
    call_command("bootstrap_kmg", stdout=sink)
    call_command("seed_kmg", stdout=sink)
    output = StringIO()
    call_command("seed_staging", scale=scale, seed=2026, stdout=output)
    counts = json.loads(output.getvalue().splitlines()[-1])["counts"]
    user = User.objects.get(username="thanhvien_daban")
    password = secrets.token_urlsafe(32)
    user.set_password(password)
    user.save(update_fields=["password"])
    media_name = "dr-avatar.png"
    (roots["media_root"] / media_name).write_bytes(b"synthetic media content\x00\xff")
    User.objects.filter(pk=user.pk).update(avatar=media_name)
    (roots["vault_root"] / "dr-vault.bin").write_bytes(b"synthetic private content\x00")
    instrument = Instrument.objects.create(code="dr-synthetic", name="DR synthetic instrument", tuning=["E", "A"])
    wrapped = generate_wrapped_dek()
    conversation = Conversation.objects.create(title="DR synthetic canary", conv_type=ConversationType.CUSTOM_GROUP,
                                                encrypted_dek=wrapped, created_by=user)
    ConversationMember.objects.create(conversation=conversation, user=user)
    plaintext = "KMG DR synthetic history"
    nonce, encrypted = encrypt_message_text(dek=unwrap_dek(wrapped), plaintext=plaintext,
                                             conversation_id=conversation.pk, sender_id=user.pk)
    message = ChatMessage.objects.create(conversation=conversation, sender=user, ciphertext=encrypted, iv_nonce=nonce)
    point = timezone.now()
    event = Event.objects.create(name="DR synthetic certificate", location="DR lab", capacity=5, status=EventStatus.DONE,
                                 starts_at=point - timedelta(days=1), register_deadline=point - timedelta(days=2))
    kind = TicketType.objects.create(event=event, name="DR laboratory", price=0, quota=5)
    ticket = Ticket.objects.create(user=user, event=event, ticket_type=kind, status=TicketStatus.CHECKED_IN,
                                   checked_in_at=point - timedelta(days=1))
    return counts, {"user": user.pk, "password": password, "media": media_name, "message": message.pk, "plaintext": plaintext,
                    "cert_code": ticket.code, "cert_token": cert_token(ticket), "business": business_evidence(user),
                    "instrument": instrument.pk}


def business_evidence(user):
    from django.db.models import Count, Sum
    from finance.models import FinancialTransaction
    from operations.models import EventAttendance
    from organization.permissions import PermissionEngine
    from programs.services import _iter_accessible_document_ids
    from registrations.models import Ticket

    ledger = list(FinancialTransaction.objects.order_by().values("status", "tx_type")
                  .annotate(entries=Count("pk"), amount=Sum("amount")).order_by("status", "tx_type"))
    return {
        "ledger": ledger, "tickets": list(Ticket.objects.order_by().values("status")
                                          .annotate(entries=Count("pk")).order_by("status")),
        "attendance": EventAttendance.objects.count(), "departments": PermissionEngine.get_active_department_ids(user),
        "appointments": {appt.pk for appt in PermissionEngine.get_active_appointments(user)},
        "documents": set(_iter_accessible_document_ids(user)),
    }


def verify_application(fixture, roots):
    from django.core.management import call_command
    from django.test import Client
    from django.urls import reverse
    from accounts.models import User
    from events.services import verify_certificate
    from music_coach_data.models import Instrument
    from social.crypto import decrypt_message_text, unwrap_dek
    from social.models import ChatMessage

    sink = StringIO()
    call_command("check", stdout=sink)
    call_command("migrate", check_unapplied=True, interactive=False, verbosity=0, stdout=sink)
    message = ChatMessage.objects.select_related("conversation").get(pk=fixture["message"])
    plaintext = decrypt_message_text(dek=unwrap_dek(message.conversation.encrypted_dek), iv_nonce=bytes(message.iv_nonce),
                                    ciphertext=bytes(message.ciphertext), conversation_id=message.conversation_id,
                                    sender_id=message.sender_id)
    if plaintext != fixture["plaintext"] or verify_certificate(fixture["cert_code"], fixture["cert_token"]) is None:
        raise ValueError("Restored chat or certificate is unusable")
    user = User.objects.get(pk=fixture["user"])
    if not user.check_password(fixture["password"]) or business_evidence(user) != fixture["business"]:
        raise ValueError("Restored ticket, ledger or permission evidence differs")
    if user.avatar.name != fixture["media"] or user.avatar.read() != b"synthetic media content\x00\xff":
        raise ValueError("Restored linked media is unusable")
    user.avatar.close()
    if (roots["vault_root"] / "dr-vault.bin").read_bytes() != b"synthetic private content\x00":
        raise ValueError("Restored Vault canary is unusable")
    if Instrument.objects.get(pk=fixture["instrument"]).tuning != ["E", "A"]:
        raise ValueError("Restored Music Coach canary differs")
    client = Client()
    if client.get("/health/").status_code != 200 or client.get(reverse("events:list")).status_code != 200:
        raise RuntimeError("Public UAT smoke failed")
    client.force_login(user)
    if client.get(reverse("organization:workspace_home")).status_code != 200:
        raise RuntimeError("Workspace UAT smoke failed")


def run_drill(root, source, target, scale):
    import django
    from pymysql.err import OperationalError

    source_cfg, source_uuid, version = source
    target_cfg, target_uuid, _ = target
    if source_uuid == target_uuid:
        raise RuntimeError("Drill requires independent source and restore servers")
    source_name = "test_kmg_dr_source"
    new_database(source_cfg, source_name)
    os.environ.update(
        DJANGO_SETTINGS_MODULE="config.settings_test", KMG_ENV="dev", KMG_TEST_DB_ENGINE="mysql",
        KMG_TEST_DB_NAME=source_name, KMG_TEST_DB_TEST_NAME=source_name, KMG_TEST_DB_HOST=source_cfg["host"],
        KMG_TEST_DB_PORT=str(source_cfg["port"]), KMG_TEST_DB_USER=source_cfg["user"],
        KMG_TEST_DB_PASSWORD=source_cfg["password"], KMG_TEST_REDIS_URL="",
    )
    django.setup()
    keys = {name: secrets.token_hex(32) for name in recovery.KEYS}
    roots = storage(root / "source-storage")
    with django_target(source_cfg, source_name, roots, keys):
        count, fixture = seed_application(scale, roots)
    states = {"web": True, "scheduler": False}
    adapters = mysql_backup.WriterMaintenance(lambda: states, lambda name: states.update({name: False}),
                                               lambda name: states.update({name: True}))
    package = root / "backup"
    backup_args = dict(destination=package, db_name=source_name, db_user=source_cfg["user"],
                       db_password=source_cfg["password"], db_port=source_cfg["port"], source_server_uuid=source_uuid,
                       **roots, key_env=keys, writers=adapters, maintenance=True)
    backup_start = recovery.now()
    mysql_backup.create_mysql_backup(**backup_args)
    manifest = recovery.validate_backup(package)
    incident = recovery.now()
    rpo = recovery.recovery_age_seconds(package, incident=incident)
    results = {}

    def prepared(label):
        name = f"test_kmg_dr_{label}"
        new_database(target_cfg, name)
        target_roots = storage(root / f"storage-{label}")
        args = dict(source_dir=package, target_db=name, target_server_uuid=target_uuid, db_user=target_cfg["user"],
                    db_password=target_cfg["password"], db_port=target_cfg["port"], key_env=keys,
                    state_dir=root / f"receipt-{label}", storage_root=target_roots["storage_root"],
                    target_media=target_roots["media_root"], target_vault=target_roots["vault_root"], isolated_target=True)
        return name, target_roots, args

    def target_objects(name):
        with closing(dr_checks.connect(**(target_cfg | {"database": name}))) as database:
            return len(dr_checks.database_objects(database))

    def restore_and_check(label):
        name, target_roots, args = prepared(label)
        start = recovery.now()
        mysql_backup.restore_mysql_backup(**args)
        receipt = json.loads((args["state_dir"] / "restore-state.json").read_text(encoding="utf-8"))
        receipt.pop("target_db", None)
        application_start = monotonic()
        with django_target(target_cfg, name, target_roots, keys):
            verify_application(fixture, target_roots)
        ready = recovery.now()
        receipt.update(start=start.isoformat(), ready=ready.isoformat(),
                       application_seconds=monotonic() - application_start,
                       recovery_seconds=(ready - start).total_seconds(), tables=target_objects(name))
        return receipt

    base = restore_and_check("stack")
    rto = (recovery.timestamp(base["ready"]) - incident).total_seconds()
    if not 0 <= rpo <= 86400 or not 0 <= rto <= 7200:
        raise ValueError("Synthetic recovery missed its RPO/RTO targets")
    results["DR-T04"] = {"state": base["state"], "tables": base["tables"], "smoke": "PASS"}
    if scale == "smoke":
        for number, label in (("01", "database"), ("02", "media"), ("03", "vault"), ("13", "repeat")):
            observed = restore_and_check(label)
            results[f"DR-T{number}"] = {"state": observed["state"], "tables": observed["tables"], "smoke": "PASS"}
        blank_name, blank, blank_args = prepared("refused")

        def rejected(number, args, *, exception=ValueError):
            try:
                mysql_backup.restore_mysql_backup(**args)
            except exception:
                if target_objects(blank_name) or any(blank["media_root"].iterdir()) or any(blank["vault_root"].iterdir()):
                    raise RuntimeError("Restore changed an empty target during preflight")
                results[f"DR-T{number}"] = {"state": "REJECTED", "target_tables": 0, "target_files": 0}
            else:
                raise RuntimeError(f"Restore unexpectedly accepted DR-T{number}")

        corrupt = root / "modified-package"
        shutil.copytree(package, corrupt)
        with (corrupt / "database.sql").open("ab") as output:
            output.write(b"\n-- modified synthetic content\n")
        rejected("05", blank_args | {"source_dir": corrupt})
        (corrupt / "database.sql").unlink()
        rejected("06", blank_args | {"source_dir": corrupt})
        (corrupt / "manifest.json").unlink()
        rejected("06", blank_args | {"source_dir": corrupt})
        rejected("07", blank_args | {"key_env": keys | {"CHAT_MASTER_KEK": secrets.token_hex(32)}})
        rejected("07", blank_args | {"key_env": None})
        name, _, args = prepared("nonempty")
        with closing(dr_checks.connect(**(target_cfg | {"database": name}))) as db, db.cursor() as cursor:
            cursor.execute("CREATE TABLE keep_existing (id INT PRIMARY KEY)")
        try:
            mysql_backup.restore_mysql_backup(**args)
        except ValueError:
            if target_objects(name) != 1:
                raise RuntimeError("Existing target database was changed")
        else:
            raise RuntimeError("Non-empty target database was accepted")
        marker = blank["vault_root"] / "keep"
        marker.write_text("fixture")
        try:
            mysql_backup.restore_mysql_backup(**blank_args)
        except ValueError:
            if marker.read_text() != "fixture" or target_objects(blank_name):
                raise RuntimeError("Existing target storage was changed")
        else:
            raise RuntimeError("Non-empty target storage was accepted")
        marker.unlink()
        results["DR-T08"] = {"state": "REJECTED", "existing_tables_preserved": 1, "existing_files_preserved": 1}
        with patch.object(recovery, "require_capacity", side_effect=OSError(errno.ENOSPC, "synthetic disk full")):
            rejected("09", blank_args, exception=OSError)
        with socket.socket() as offline:
            offline.bind(("127.0.0.1", 0))
            rejected("09", blank_args | {"db_port": offline.getsockname()[1]}, exception=OperationalError)
        damaged = root / "interrupted-backup"
        with patch.object(volume_archive, "export_archive", side_effect=InterruptedError("synthetic interruption")):
            try:
                mysql_backup.create_mysql_backup(**(backup_args | {"destination": damaged}))
            except InterruptedError:
                if states != {"web": True, "scheduler": False} or (damaged / "manifest.json").exists():
                    raise RuntimeError("Interrupted backup did not preserve writer state")
            else:
                raise RuntimeError("Backup interruption was not observed")
        partial_name, _, partial_args = prepared("partial")
        expected_tables = len(dr_checks.supported_tables())
        with patch.object(volume_archive, "restore_archive", side_effect=InterruptedError("synthetic interruption")):
            try:
                mysql_backup.restore_mysql_backup(**partial_args)
            except InterruptedError:
                partial = json.loads((partial_args["state_dir"] / "restore-state.json").read_text())
                if partial["state"] != "FAILED" or target_objects(partial_name) != expected_tables:
                    raise RuntimeError("Interrupted restore did not preserve isolated partial state")
            else:
                raise RuntimeError("Restore interruption was not observed")
        try:
            mysql_backup.restore_mysql_backup(**partial_args)
        except ValueError:
            pass
        else:
            raise RuntimeError("Retry reused a partial target")
        results["DR-T10"] = {
            "state": "FAILED_ISOLATED", "partial_tables": expected_tables,
            "good_backup": bool(recovery.validate_backup(package)),
        }

        import tarfile
        unsafe = root / "unsafe-package"
        shutil.copytree(package, unsafe)
        tar = unsafe / "media.tar.gz"
        with tarfile.open(tar, "w:gz") as archive:
            archive.addfile(tarfile.TarInfo("../perimeter"))
        bad_manifest = json.loads((unsafe / "manifest.json").read_text())
        bad_manifest["artifacts"][tar.name] = {"bytes": tar.stat().st_size, "sha256": recovery.digest(tar)}
        (unsafe / "manifest.json").write_text(json.dumps(bad_manifest))
        rejected("11", blank_args | {"source_dir": unsafe})

        media = roots["media_root"] / fixture["media"]
        moved = root / "withheld-media.bin"
        media.rename(moved)
        inconsistent = root / "inconsistent-package"
        try:
            try:
                mysql_backup.create_mysql_backup(**(backup_args | {"destination": inconsistent}))
            except ValueError:
                if (inconsistent / "manifest.json").exists() or states != {"web": True, "scheduler": False}:
                    raise RuntimeError("Inconsistent capture was accepted or writers were left stopped")
            else:
                raise RuntimeError("Backup accepted a dangling reference")
        finally:
            moved.rename(media)
        results["DR-T12"] = {"state": "REJECTED", "good_backup": bool(recovery.validate_backup(package))}
        versioned = root / "wrong-version"
        shutil.copytree(package, versioned)
        bad_manifest = json.loads((versioned / "manifest.json").read_text())
        for key in ("application_sha256", "migration_sha256"):
            payload = bad_manifest | {"application": bad_manifest["application"] | {key: "0" * 64}}
            (versioned / "manifest.json").write_text(json.dumps(payload))
            rejected("14", blank_args | {"source_dir": versioned})
        old_point = recovery.timestamp(manifest["recovery_point"]) + timedelta(days=1, seconds=1)
        results["DR-T15"] = {"state": "EXPIRED", "rpo_seconds": recovery.recovery_age_seconds(package, incident=old_point)}

    return {"scale": scale, "seed": 2026, "mysql": version, "counts": count,
            "tables": len(manifest["reconciliation"]["tables"]), "foreign_keys": manifest["reconciliation"]["foreign_keys"],
            "references": manifest["reconciliation"]["references"],
            "file_bytes": recovery.storage_bytes(manifest["reconciliation"]),
            "backup_bytes": sum(item["bytes"] for item in manifest["artifacts"].values()),
            "backup_start": backup_start.isoformat(), "recovery_point": manifest["recovery_point"],
            "backup_completed": manifest["completed_at"], "incident": incident.isoformat(), "rpo_seconds": rpo,
            "rto_seconds": rto, "source_disk_free": manifest["database_free_bytes"],
            "restore": base, "scenarios": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", choices=("smoke", "medium", "full"), default="smoke")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="kmg-drill-", ignore_cleanup_errors=True) as temporary:
        root = Path(temporary).resolve()
        with disposable_mysql(root / "source-mysql") as source, disposable_mysql(root / "target-mysql") as target:
            result = run_drill(root, source, target, args.scale)
    print("DR_PUBLIC_RESULT=" + json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
