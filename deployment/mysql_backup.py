"""Backup and restore on a dedicated, local MySQL 8.4 host."""

from contextlib import closing, contextmanager
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from time import monotonic
from typing import Callable

from deployment import backup_restore as recovery, dr_checks, volume_archive


WIN_MYSQL_BIN = Path(r"C:\Program Files\MySQL\MySQL Server 8.4\bin")
SYSTEM_SCHEMAS = {"mysql", "sys", "information_schema", "performance_schema"}


def resolve_mysql_tool(binary_name: str) -> str:
    found = shutil.which(binary_name)
    if found:
        return found
    for suffix in (".exe", ""):
        candidate = WIN_MYSQL_BIN / f"{binary_name}{suffix}"
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError(f"Missing MySQL client tool: {binary_name}")


@dataclass(frozen=True)
class WriterMaintenance:
    """Operator adapter for all DB/file writers, with bounded probes and stop/start calls."""

    probe: Callable[[], dict[str, bool]]
    stop: Callable[[str], None]
    start: Callable[[str], None]

    def states(self):
        states = self.probe()
        if (not isinstance(states, dict) or not states
                or any(not isinstance(name, str) or not name or type(value) is not bool for name, value in states.items())):
            raise ValueError("Writer states could not be verified")
        return dict(states)

    @contextmanager
    def pause(self):
        original = self.states()
        expected = dict.fromkeys(original, False)
        attempted = []
        try:
            for name, running in original.items():
                if running:
                    attempted.append(name)
                    self.stop(name)
            if self.states() != expected:
                raise ValueError("Standalone writers are not quiesced")
            yield
            if self.states() != expected:
                raise ValueError("Standalone writers resumed during backup")
        finally:
            resume_failed = False
            for name in reversed(attempted):
                try:
                    self.start(name)
                except Exception:
                    resume_failed = True
            if resume_failed or self.states() != original:
                raise ValueError("Original standalone writer state could not be re-established")


def _storage_roots(storage_root, media, vault, *, empty=False):
    base = volume_archive.safe_path(storage_root)
    roots = {"media": volume_archive.safe_path(media), "private_vault": volume_archive.safe_path(vault)}
    if set(roots.values()) != {base / "media", base / "private_vault"} or any(
        roots[kind] != base / kind for kind in roots
    ):
        raise ValueError("Media and Vault must match the configured recovery storage root")
    for path in roots.values():
        if not path.is_dir() or not os.access(path, os.R_OK | os.X_OK):
            raise ValueError("Required storage directory must exist and be readable")
        if empty and (not os.access(path, os.W_OK) or any(path.iterdir())):
            raise ValueError("Restore requires writable empty storage directories")
    return roots


def _storage_ids(roots):
    return {kind: hashlib.sha256(os.path.normcase(str(path)).encode()).hexdigest()
            for kind, path in roots.items()}


def _connection_settings(db_name, db_user, db_password, db_host, db_port, server_uuid, timeout):
    if (db_host not in ("127.0.0.1", "::1") or not isinstance(db_name, str)
            or not recovery.IDENTIFIER.fullmatch(db_name) or db_name.lower() in SYSTEM_SCHEMAS
            or not isinstance(server_uuid, str) or not recovery.UUID.fullmatch(server_uuid)
            or not 1 <= int(db_port) <= 65535 or not db_user):
        raise ValueError("Specify a dedicated loopback MySQL database and its expected server UUID")
    return dict(host=db_host, port=int(db_port), database=db_name, user=db_user, password=db_password,
                timeout=recovery.timeout_seconds(timeout))


def _mysql_command(binary, config, options, **streams):
    executable = resolve_mysql_tool(binary)
    args = [
        executable, *recovery.CLIENT_OPTIONS, f"--host={config['host']}", f"--port={config['port']}",
        f"--user={config['user']}", *options, config["database"],
    ]
    env = dict(os.environ, MYSQL_PWD=config["password"] or "")
    return subprocess.run(args, env=env, check=True, timeout=config["timeout"], stderr=subprocess.DEVNULL, **streams)


@contextmanager
def _read_lock(connection, timeout):
    with connection.cursor() as cursor:
        cursor.execute("SET SESSION lock_wait_timeout=%s", (min(30, timeout),))
        cursor.execute("FLUSH TABLES WITH READ LOCK")
    try:
        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute("UNLOCK TABLES")


@contextmanager
def _verified_instance(config, uuid):
    with closing(dr_checks.connect(**config)) as db:
        identity, datadir = dr_checks.mysql_identity(db, config["database"], uuid)
        if dr_checks.fetch(db, "SELECT GET_LOCK('kmg-disaster-recovery', 0)") != ((1,),):
            raise ValueError("Another recovery operation owns this MySQL instance")
        yield db, identity, datadir


def create_mysql_backup(
    *, destination, db_name, db_user, db_password, source_server_uuid, storage_root, media_root, vault_root,
    key_env, writers: WriterMaintenance, maintenance=False, db_host="127.0.0.1", db_port="3306",
    timeout=recovery.DEFAULT_TIMEOUT,
) -> Path:
    """Quiesce every app/file writer and hold a verified database read lock while capturing."""
    if maintenance is not True or not isinstance(writers, WriterMaintenance):
        raise ValueError("A confirmed maintenance window and writer controls are required")
    keys = recovery.key_fingerprints(key_env)
    cfg = _connection_settings(db_name, db_user, db_password, db_host, db_port, source_server_uuid, timeout)
    roots = _storage_roots(storage_root, media_root, vault_root)
    destination = volume_archive.safe_path(destination)
    with _verified_instance(cfg, source_server_uuid) as (db, identity, datadir):
        db_root = volume_archive.safe_path(datadir)
        recovery.distinct_paths(destination, db_root, *roots.values())
        directory = recovery.reserve_directory(destination)
        phase = "quiesce"
        recovery.status(directory, "backup", "IN_PROGRESS", phase)
        try:
            with writers.pause():
                with _read_lock(db, cfg["timeout"]):
                    point = recovery.now()
                    phase = "source_reconciliation"
                    checked, _ = dr_checks.mysql_identity(db, db_name, source_server_uuid)
                    if checked != identity:
                        raise ValueError("Source database identity changed")
                    snapshot, database_bytes = dr_checks.snapshot(db, roots, timeout=cfg["timeout"])
                    recovery.require_capacity(directory, 3 * database_bytes + recovery.storage_bytes(snapshot) + recovery.SLACK_BYTES)
                    free = shutil.disk_usage(db_root).free
                    phase = "capture"
                    with (directory / "database.sql").open("xb") as output:
                        (directory / "database.sql").chmod(0o600)
                        _mysql_command("mysqldump", cfg, recovery.DUMP_OPTIONS, stdout=output)
                    for kind, root in roots.items():
                        path = directory / f"{kind}.tar.gz"
                        with path.open("xb") as output:
                            path.chmod(0o600)
                            volume_archive.export_archive(root, output, public=kind == "media")
                    phase = "verify_capture"
                    if {kind: volume_archive.storage_inventory(root) for kind, root in roots.items()} != snapshot["storage"]:
                        raise ValueError("Source storage changed during backup")
                    manifest = recovery.backup_manifest(
                        directory, point=point, source_db=identity, reconciled=snapshot, database_bytes=database_bytes,
                        database_free_bytes=free, keys=keys, mode="standalone_mysql", source_storage=_storage_ids(roots),
                    )
                    phase = "resume_writers"
            recovery.finish_backup(directory, manifest)
        except BaseException as error:
            recovery.failed(directory, "backup", phase, error)
            raise
    return directory


def restore_mysql_backup(
    *, source_dir, target_db, db_user, db_password, target_server_uuid, storage_root, target_media, target_vault,
    state_dir, key_env, isolated_target=False, db_host="127.0.0.1", db_port="3306", timeout=recovery.DEFAULT_TIMEOUT,
) -> dict:
    """Restore into an independently provisioned host and storage, then reconcile."""
    if isolated_target is not True or not isinstance(target_db, str) or not target_db.startswith(("kmg_restore_", "test_kmg_dr_")):
        raise ValueError("Restore requires a confirmed dedicated recovery database")
    source = volume_archive.safe_path(source_dir)
    manifest = recovery.validate_backup(source)
    recovery.require_compatible(manifest, key_env, "standalone_mysql")
    if target_server_uuid == manifest["source_db"]["server_uuid"]:
        raise ValueError("Restore server must differ from the source server")
    cfg = _connection_settings(target_db, db_user, db_password, db_host, db_port, target_server_uuid, timeout)
    roots = _storage_roots(storage_root, target_media, target_vault, empty=True)
    if set(_storage_ids(roots).values()) & set(manifest["source_storage"].values()):
        raise ValueError("Restore storage matches source storage")
    receipt = volume_archive.safe_path(state_dir)
    with _verified_instance(cfg, target_server_uuid) as (db, identity, datadir):
        source_patch = int(manifest["source_db"]["version"].split(".")[2].split("-")[0].split("+")[0])
        target_patch = int(identity["version"].split(".")[2].split("-")[0].split("+")[0])
        if target_patch < source_patch:
            raise ValueError("Restore MySQL patch version is older than the source")
        db_root = volume_archive.safe_path(datadir)
        recovery.distinct_paths(source, receipt, db_root, *roots.values())
        dr_checks.require_empty_database(db)
        required = manifest["artifacts"]["database.sql"]["bytes"] + 2 * manifest["database_bytes"]
        required += recovery.storage_bytes(manifest["reconciliation"]) + recovery.SLACK_BYTES
        for path in (db_root, *roots.values()):
            recovery.require_capacity(path, required)
        receipt = recovery.reserve_directory(receipt)
        begun = monotonic()
        phase = "import_sql"
        timings = {}
        recovery.status(receipt, "restore", "IN_PROGRESS", phase, target_db=identity)
        try:
            stage = monotonic()
            with (source / "database.sql").open("rb") as sql:
                _mysql_command("mysql", cfg, recovery.IMPORT_OPTIONS, stdin=sql)
            timings["database_seconds"] = monotonic() - stage
            phase = "restore_storage"
            stage = monotonic()
            for kind, root in roots.items():
                volume_archive.restore_archive(source / f"{kind}.tar.gz", root, public=kind == "media")
            timings["storage_seconds"] = monotonic() - stage
            phase = "reconcile"
            stage = monotonic()
            checked, _ = dr_checks.mysql_identity(db, target_db, target_server_uuid)
            if checked != identity:
                raise ValueError("Restore database identity changed")
            actual, _ = dr_checks.snapshot(db, roots, timeout=cfg["timeout"])
            recovery.compare_snapshot(manifest["reconciliation"], actual)
            timings["reconciliation_seconds"] = monotonic() - stage
            recovery.status(receipt, "restore", "RECONCILED", phase, target_db=identity,
                            total_seconds=monotonic() - begun, **timings)
        except BaseException as error:
            recovery.failed(receipt, "restore", phase, error, target_db=identity, **timings)
            raise
    return manifest
