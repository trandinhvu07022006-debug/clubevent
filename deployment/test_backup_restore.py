"""Backup integrity, safe extraction and refusal to overwrite existing deployments."""
from copy import deepcopy
from datetime import timedelta
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from deployment import backup_restore as backups, dr_checks, mysql_backup, volume_archive


def archive_bytes(entries):
    output = BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as archive:
        for name, value in entries:
            info = tarfile.TarInfo(name)
            if isinstance(value, bytes):
                info.size = len(value)
                archive.addfile(info, BytesIO(value))
            else:
                info.type = value[1]
                info.linkname = "../../outside" if info.type in (tarfile.SYMTYPE, tarfile.LNKTYPE) else ""
                archive.addfile(info)
    return output.getvalue()


def configuration(project):
    def volume(source, target):
        return {"source": source, "target": target, "type": "volume"}

    return {
        "name": project,
        "services": {
            "db": {"environment": {"MYSQL_DATABASE": "kmg_ci"},
                   "volumes": [volume("mysql_data", "/var/lib/mysql")]},
            "redis": {"volumes": [volume("redis_data", "/data")]},
            "web": {"image": "kmg-app:local",
                    "volumes": [volume("media_data", "/app/media"), volume("vault_data", "/app/private_vault")],
                    "environment": {
                        **{key: key + "-test-only-" + "x" * 40 for key in backups.KEYS},
                        "DB_NAME": "kmg_ci", "DB_HOST": "db", "MEDIA_ROOT": "/app/media",
                        "PRIVATE_VAULT_ROOT": "/app/private_vault", "KMG_DR_TARGET": "true",
                    }},
        },
        "volumes": {key: {"name": f"{project}_{key}"} for key in backups.STATE_VOLUMES},
    }


class FakeCompose:
    def __init__(self, project="pilot", *, fail_dump=False, running="db\nweb\nnginx\nscheduler\n"):
        self.project = project
        self.fail_dump = fail_dump
        self.running = set(running.splitlines())
        self.calls = []
        self.containers = ""
        self.effective = configuration(project)
        self.fail_restore = False
        self.volumes = ""
        self.free = 2**30
        self.drift = False
        self.snapshots = 0

    def config(self):
        return self.effective

    def capture(self, arguments):
        self.calls.append(list(arguments))
        return "\n".join(sorted(self.running)) if "--services" in arguments else self.containers

    def docker(self, arguments):
        if arguments[1] == "ls":
            return self.volumes
        name = arguments[-1]
        return json.dumps({"com.docker.compose.project": self.project,
                           "com.docker.compose.volume": name.removeprefix(self.project + "_")})

    def image_id(self, configuration):
        return "sha256:" + "a" * 64

    def free_bytes(self, image):
        return self.free

    def inspect(self, action):
        uuid_digit = "0" if self.project == "pilot" else "1"
        identity = {"database": "kmg_ci", "server_uuid": f"00000000-0000-4000-a000-{uuid_digit * 12}",
                    "version": "8.4.13"}
        info = {"identity": identity, "application": dr_checks.application_identity()}
        if action == "snapshot":
            self.snapshots += 1
            content = b"sample\x00data"
            files = [("nested/file.bin", len(content), hashlib.sha256(content).hexdigest())]
            info["snapshot"] = {
                "foreign_keys": 255, "references": int(self.drift and self.snapshots > 1),
                "tables": {name: {"rows": 0, "sha256": "b" * 64, "ddl_sha256": "c" * 64}
                           for name in dr_checks.supported_tables()},
                "storage": {kind: volume_archive.summarize(files) for kind in ("media", "private_vault")},
            }
            info["database_bytes"] = 1024
        return info

    def run(self, arguments, **kwargs):
        self.calls.append(list(arguments))
        if arguments[0] == "stop":
            self.running.difference_update(arguments[3:])
        if arguments[0] == "start":
            self.running.update(arguments[1:])
        if "stdout" in kwargs:
            if "exec" in arguments:
                if self.fail_dump:
                    raise subprocess.CalledProcessError(1, ["fake-dump"])
                kwargs["stdout"].write(b"CREATE TABLE restore_check (id int);\n")
            else:
                kwargs["stdout"].write(archive_bytes([("nested/file.bin", b"sample\x00data")]))
        if "stdin" in kwargs:
            self.last_input = kwargs["stdin"].read()
            if self.fail_restore and "restore" in arguments:
                raise subprocess.TimeoutExpired(["fake-restore"], 5)


class StorageArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="kmg-archive-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.archive = self.root / "storage.tar.gz"
        self.destination = self.root / "target"
        self.destination.mkdir()

    def test_roundtrip_preserves_binary_files_and_empty_directories(self):
        source = self.root / "source"
        (source / "empty").mkdir(parents=True)
        (source / "nested").mkdir()
        (source / "nested" / "file.bin").write_bytes(b"\x00\xff\x01content")
        with self.archive.open("wb") as output:
            volume_archive.export_archive(source, output, public=True)
        volume_archive.restore_archive(self.archive, self.destination, public=True)
        self.assertEqual((self.destination / "nested" / "file.bin").read_bytes(), b"\x00\xff\x01content")
        self.assertTrue((self.destination / "empty").is_dir())
        with tarfile.open(self.archive) as archive:
            self.assertEqual(archive.getmember("nested/file.bin").mode, 0o644)
            self.assertEqual(archive.getmember("nested").mode, 0o755)
            self.assertEqual(archive.getmember("nested/file.bin").uname, "")

    def test_public_and_private_permissions_are_explicit(self):
        self.archive.write_bytes(archive_bytes([("nested/deeper/file", b"content")]))
        for public, directory_mode, file_mode in ((True, 0o755, 0o644), (False, 0o700, 0o600)):
            target = self.root / str(public)
            target.mkdir()
            with patch.object(Path, "chmod", autospec=True) as chmod:
                volume_archive.restore_archive(self.archive, target, public=public)
                calls = [(call.args[0], call.args[1]) for call in chmod.call_args_list]
                self.assertIn((target, directory_mode), calls)
                self.assertIn((target / "nested", directory_mode), calls)
                self.assertIn((target / "nested/deeper", directory_mode), calls)
                self.assertIn((target / "nested/deeper/file", file_mode), calls)

    def test_unsafe_archive_rejected_before_any_extraction(self):
        invalid_entries = [
            [("../outside", b"bad")], [("/absolute", b"bad")],
            [("C:/outside", b"bad")], [("file:stream", b"bad")],
            [("folder\\outside", b"bad")], [("folder//file", b"bad")],
            [("folder/./file", b"bad")], [("folder/../file", b"bad")],
            [("CON.txt", b"bad")], [("file.", b"bad")], [("file", b"one"), ("FILE", b"two")],
            [("same", b"one"), ("same", b"two")],
            [("parent", b"file"), ("parent/child", b"bad")],
            [("link", ("type", tarfile.SYMTYPE))], [("link", ("type", tarfile.LNKTYPE))],
            [("device", ("type", tarfile.CHRTYPE))],
        ]
        for entries in invalid_entries:
            with self.subTest(entries=entries):
                self.archive.write_bytes(archive_bytes(entries))
                with self.assertRaises(ValueError):
                    volume_archive.restore_archive(self.archive, self.destination)
                self.assertEqual(list(self.destination.iterdir()), [])

    def test_restore_refuses_nonempty_storage(self):
        existing = self.destination / "keep.txt"
        existing.write_text("keep", encoding="utf-8")
        self.archive.write_bytes(archive_bytes([("new.txt", b"new")]))
        with self.assertRaisesRegex(ValueError, "empty"):
            volume_archive.restore_archive(self.archive, self.destination)
        self.assertEqual(existing.read_text(), "keep")
        self.assertFalse((self.destination / "new.txt").exists())

    def test_export_rejects_missing_root(self):
        with self.assertRaises(ValueError):
            volume_archive.export_archive(self.root / "missing", BytesIO())

    def test_export_refuses_symlinks(self):
        linked = self.destination / "link"
        try:
            linked.symlink_to(self.root / "elsewhere")
        except OSError:
            self.skipTest("Symlink creation unavailable on this host")
        with self.assertRaises(ValueError):
            volume_archive.export_archive(self.destination, BytesIO())


class BackupRestoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="kmg-backup-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.output = self.root / "snapshot"
        self.stdout = patch("sys.stdout", new_callable=StringIO)
        self.stdout.start()
        self.addCleanup(self.stdout.stop)

    def make_backup(self):
        compose = FakeCompose()
        backups.backup(compose, self.output, maintenance=True)
        return compose, backups.validate_backup(self.output)

    def test_backup_stops_writers_before_reading_and_resumes_them(self):
        compose, manifest = self.make_backup()
        self.assertIn(["stop", "--timeout", "60", "web", "scheduler", "nginx"], compose.calls)
        self.assertIn(["start", "web", "scheduler", "nginx"], compose.calls)
        self.assertEqual(set(manifest["artifacts"]), set(backups.ARTIFACTS))
        serialized = (self.output / "manifest.json").read_text()
        for key in backups.KEYS:
            self.assertNotIn(compose.effective["services"]["web"]["environment"][key], serialized)
        self.assertFalse((self.output / "manifest.pending.json").exists())

    def test_dump_failure_resumes_only_previously_running_services(self):
        compose = FakeCompose(fail_dump=True, running="db\nweb\n")
        with self.assertRaises(subprocess.CalledProcessError):
            backups.backup(compose, self.output, maintenance=True)
        self.assertIn(["start", "web"], compose.calls)
        self.assertEqual(compose.running, {"db", "web"})
        self.assertFalse((self.output / "manifest.json").exists())
        self.assertEqual(json.loads((self.output / "backup-state.json").read_text())["state"], "FAILED")

    def test_backup_refuses_existing_directory_without_stopping_source(self):
        self.output.mkdir()
        compose = FakeCompose()
        with self.assertRaises(FileExistsError):
            backups.backup(compose, self.output, maintenance=True)
        self.assertFalse(any(command[0] == "stop" for command in compose.calls))

    def test_second_recovery_operation_for_same_project_fails_before_checks(self):
        compose = FakeCompose("kmg-dr-lock-test")
        with backups.project_operation(compose.project), patch.object(compose, "config") as config:
            with self.assertRaisesRegex(ValueError, "Another recovery operation"):
                backups.backup(compose, self.output, maintenance=True)
            config.assert_not_called()
        with backups.project_operation(compose.project):
            self.assertFalse(self.output.exists())

    def test_tampering_fails_before_docker_or_restore(self):
        self.make_backup()
        (self.output / "database.sql").write_bytes(b"tampered")
        target = FakeCompose("kmg-dr-new")
        with patch.object(target, "config") as config, patch("subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "checksum"):
                backups.restore(target, self.output, state_dir=self.root / "restore")
            config.assert_not_called()
            run.assert_not_called()

    def test_malformed_manifest_rejected(self):
        self.output.mkdir()
        for payload in ([], {}, {"format_version": 1, "artifacts": []}):
            (self.output / "manifest.json").write_text(json.dumps(payload))
            with self.assertRaises(ValueError):
                backups.validate_backup(self.output)

    def test_restore_refuses_source_project_existing_volumes_and_containers(self):
        _, manifest = self.make_backup()
        source = FakeCompose()
        with self.assertRaisesRegex(ValueError, "different"):
            backups.require_fresh_target(source, source.config(), manifest, set())
        target = FakeCompose("kmg-dr-new")
        with self.assertRaisesRegex(ValueError, "existing volumes"):
            backups.require_fresh_target(target, target.config(), manifest, {"kmg-dr-new_mysql_data"})
        target.containers = "existing-container-id"
        with self.assertRaisesRegex(ValueError, "existing containers"):
            backups.require_fresh_target(target, target.config(), manifest, set())

    def test_restore_refuses_wrong_keys_or_external_or_custom_volume(self):
        _, manifest = self.make_backup()
        target = FakeCompose("kmg-dr-new")
        config = deepcopy(target.config())
        config["services"]["web"]["environment"]["CHAT_MASTER_KEK"] = "different-key-" + "z" * 40
        with self.assertRaisesRegex(ValueError, "keys differ"):
            backups.require_fresh_target(target, config, manifest, set())
        for volume_change in ({"external": True}, {"name": "pilot_mysql_data"}):
            config = deepcopy(target.config())
            config["volumes"]["mysql_data"].update(volume_change)
            with self.assertRaisesRegex(ValueError, "storage volumes"):
                backups.require_fresh_target(target, config, manifest, set())

    def test_restore_loads_only_new_storage_without_starting_writers(self):
        self.make_backup()
        target = FakeCompose("kmg-dr-new", running="db\nredis\n")
        backups.restore(target, self.output, state_dir=self.root / "restore")
        up = next(command for command in target.calls if command[0] == "up")
        self.assertEqual(up[-2:], ["db", "redis"])
        self.assertFalse(any(command[0] == "start" for command in target.calls))
        self.assertEqual(len([command for command in target.calls if command[0] == "run"]), 2)
        self.assertEqual(json.loads((self.root / "restore/restore-state.json").read_text())["state"], "RECONCILED")

    def test_restore_interruption_records_phase_and_keeps_partial_target_isolated(self):
        self.make_backup()
        target = FakeCompose("kmg-dr-new", running="db\nredis\n")
        target.fail_restore = True
        receipt = self.root / "restore"
        with self.assertRaises(subprocess.TimeoutExpired):
            backups.restore(target, self.output, state_dir=receipt)
        state = json.loads((receipt / "restore-state.json").read_text())
        self.assertEqual((state["state"], state["phase"]), ("FAILED", "restore_storage"))
        self.assertTrue(any(command[0] == "exec" for command in target.calls))
        self.assertFalse(any(command[0] in ("start", "down") or "rm" in command[:1] for command in target.calls))
        backups.validate_backup(self.output)

    def test_drift_never_publishes_backup_and_restores_writer_state(self):
        compose = FakeCompose()
        compose.drift = True
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            backups.backup(compose, self.output, maintenance=True)
        self.assertEqual(compose.running, {"db", "nginx", "scheduler", "web"})
        self.assertFalse((self.output / "manifest.json").exists())

    def test_wrong_application_space_or_target_marker_never_starts_target(self):
        self.make_backup()
        target = FakeCompose("kmg-dr-new", running="")
        receipt = self.root / "restore"
        with patch.object(dr_checks, "application_identity", return_value={}):
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                backups.restore(target, self.output, state_dir=receipt)
        target.free = 0
        with self.assertRaisesRegex(ValueError, "space"):
            backups.restore(target, self.output, state_dir=receipt)
        del target.effective["services"]["web"]["environment"]["KMG_DR_TARGET"]
        with self.assertRaisesRegex(ValueError, "dedicated"):
            backups.restore(target, self.output, state_dir=receipt)
        self.assertFalse(receipt.exists())
        self.assertFalse(any(command[0] == "up" for command in target.calls))

    def test_required_keys_and_manifest_age_use_recovery_point(self):
        _, manifest = self.make_backup()
        point = backups.timestamp(manifest["recovery_point"])
        late = point + timedelta(hours=24, seconds=1)
        self.assertEqual(backups.recovery_age_seconds(self.output, incident=late), 86401)
        manifest["key_fingerprints"]["CHAT_MASTER_KEK"] = ""
        (self.output / "manifest.json").write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "fingerprints"):
            backups.validate_backup(self.output)

    def test_standalone_writer_plan_restores_preexisting_state(self):
        states = {"web": True, "scheduler": False}
        writers = mysql_backup.WriterMaintenance(
            lambda: states, lambda service: states.update({service: False}),
            lambda service: states.update({service: True}),
        )
        with self.assertRaises(InterruptedError):
            with writers.pause():
                self.assertEqual(states, {"web": False, "scheduler": False})
                raise InterruptedError
        self.assertEqual(states, {"web": True, "scheduler": False})

    def test_standalone_missing_wrong_or_unreadable_source_fails_before_connect_or_output(self):
        original = self.root / "source"
        original.mkdir()
        media = original / "media"
        media.mkdir()
        vault = original / "private_vault"
        args = {
            "destination": self.output, "db_name": "source", "db_user": "backup", "db_password": "",
            "source_server_uuid": "00000000-0000-4000-a000-000000000000",
            "storage_root": original, "media_root": media, "vault_root": vault,
            "key_env": configuration("pilot")["services"]["web"]["environment"],
            "writers": mysql_backup.WriterMaintenance(lambda: {"web": False}, lambda name: None, lambda name: None),
            "maintenance": True,
        }
        with patch.object(dr_checks, "connect") as connect:
            with self.assertRaisesRegex(ValueError, "exist and be readable"):
                mysql_backup.create_mysql_backup(**args)
            with self.assertRaisesRegex(ValueError, "configured"):
                mysql_backup.create_mysql_backup(**(args | {"vault_root": self.root}))
            vault.mkdir()
            with patch.object(mysql_backup.os, "access", return_value=False):
                with self.assertRaisesRegex(ValueError, "readable"):
                    mysql_backup.create_mysql_backup(**args)
            connect.assert_not_called()
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
