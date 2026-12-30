"""Sao lưu MySQL, media và kho riêng khi hệ thống đã dừng ghi, hoặc khôi phục vào một dự án Compose mới."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from time import monotonic

from deployment import dr_checks
from deployment.volume_archive import safe_path, validate_archive


ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ("database.sql", "media.tar.gz", "private_vault.tar.gz")
KEYS = ("SECRET_KEY", "CERT_SIGNING_KEY", "CHAT_MASTER_KEK")
STATE_VOLUMES = ("mysql_data", "redis_data", "media_data", "vault_data")
WRITERS = ("nginx", "scheduler", "web", "migrate")
FORMAT_VERSION = 2
DEFAULT_TIMEOUT = 600
SLACK_BYTES = 16 * 1024 * 1024
SHA = re.compile(r"[0-9a-f]{64}")
UUID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}")
IDENTIFIER = re.compile(r"[a-zA-Z0-9_]{1,64}")
DUMP_OPTIONS = (
    "--single-transaction", "--quick", "--skip-lock-tables", "--skip-add-locks",
    "--skip-add-drop-table", "--no-tablespaces", "--set-gtid-purged=OFF", "--triggers", "--hex-blob",
)
CLIENT_OPTIONS = ("--no-defaults", "--no-login-paths", "--protocol=TCP", "--default-character-set=utf8mb4")
IMPORT_OPTIONS = ("--binary-mode", "--local-infile=0")
CONTAINER_PREFIX = 'MYSQL_PWD="$MYSQL_PASSWORD" exec '
CONTAINER_DB = ' -h 127.0.0.1 -u "$MYSQL_USER" '
DUMP = CONTAINER_PREFIX + "mysqldump " + " ".join(CLIENT_OPTIONS + DUMP_OPTIONS) + CONTAINER_DB + '"$MYSQL_DATABASE"'
IMPORT = CONTAINER_PREFIX + "mysql " + " ".join(CLIENT_OPTIONS + IMPORT_OPTIONS) + CONTAINER_DB + '"$MYSQL_DATABASE"'


def now():
    return datetime.now(timezone.utc)


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Invalid recovery timestamp")
    time = datetime.fromisoformat(value)
    if time.utcoffset() != timezone.utc.utcoffset(None):
        raise ValueError("Recovery timestamps must use UTC")
    return time


def timeout_seconds(value):
    value = int(value)
    if not 5 <= value <= 3600:
        raise ValueError("Timeout must be between 5 and 3600 seconds")
    return value


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def key_fingerprints(environment):
    values = [(environment or {}).get(key) for key in KEYS]
    if any(not isinstance(value, str) or len(value.strip()) < 32 or value.strip() != value for value in values):
        raise ValueError("Provide three independent keys of at least 32 characters")
    if len(set(values)) != len(KEYS):
        raise ValueError("Provide three independent keys of at least 32 characters")
    return {key: hashlib.sha256(value.encode()).hexdigest() for key, value in zip(KEYS, values)}


def _valid_hash(value):
    return isinstance(value, str) and SHA.fullmatch(value)


def _size(value):
    return type(value) is int and value >= 0


def _valid_identity(value):
    return (isinstance(value, dict) and set(value) == {"database", "server_uuid", "version"}
            and all(isinstance(part, str) for part in value.values())
            and IDENTIFIER.fullmatch(value["database"]) and UUID.fullmatch(value["server_uuid"])
            and re.fullmatch(r"8\.4\.\d+(?:[-+].+)?", value["version"]))


def require_capacity(path, required):
    parent = Path(path)
    while not parent.exists():
        parent = parent.parent
    if shutil.disk_usage(parent).free < required:
        raise ValueError("Insufficient available space for recovery operation")


def distinct_paths(*paths):
    for index, path in enumerate(paths):
        for other in paths[:index]:
            if path.is_relative_to(other) or other.is_relative_to(path):
                raise ValueError("Recovery paths must be distinct and must not overlap")


def reserve_directory(path):
    path = safe_path(path)
    if not path.parent.is_dir() or not os.access(path.parent, os.W_OK | os.X_OK):
        raise ValueError("Recovery directory requires an existing writable parent")
    path.mkdir(mode=0o700, parents=False, exist_ok=False)
    return path


def _write_json(path, payload):
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as output:
            temp_path = Path(output.name)
            json.dump(payload, output, sort_keys=True, indent=2)
            output.flush()
            os.fsync(output.fileno())
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def status(directory, operation, state, phase, **evidence):
    _write_json(directory / f"{operation}-state.json", {
        "state": state, "phase": phase, "updated_at": now().isoformat(), **evidence,
    })


def failed(directory, operation, phase, error, **evidence):
    try:
        status(directory, operation, "FAILED", phase, error_type=type(error).__name__, **evidence)
    except OSError:
        # Dấu IN_PROGRESS vẫn nằm lại nếu ổ đĩa đầy hoặc bị ngắt.
        print("Unable to record failure on recovery storage; treat this attempt as incomplete.", file=sys.stderr)


def _read_json(path):
    path = safe_path(path)
    if not path.is_file() or path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Missing or invalid recovery metadata file")
    return json.loads(path.read_text(encoding="utf-8"))


def check_payload(directory, manifest):
    for name in ARTIFACTS:
        path = safe_path(directory / name)
        expected = manifest["artifacts"][name]
        if not (isinstance(expected, dict) and _size(expected.get("bytes"))
                and expected["bytes"] > 0 and _valid_hash(expected.get("sha256"))):
            raise ValueError(f"Invalid backup metadata: {name}")
        if not path.is_file() or path.stat().st_size != expected["bytes"] or digest(path) != expected["sha256"]:
            raise ValueError(f"Backup checksum or size mismatch: {name}")
    storage = manifest["reconciliation"]["storage"]
    for name in ARTIFACTS[1:]:
        if validate_archive(directory / name) != storage[name.removesuffix(".tar.gz")]:
            raise ValueError("Archive contents differ from reconciled storage")


def validate_backup(directory):
    directory = safe_path(directory)
    manifest = _read_json(directory / "manifest.json")
    if not isinstance(manifest, dict) or manifest.get("format_version") != FORMAT_VERSION:
        raise ValueError("Unsupported or incomplete backup manifest. Format 1 requires offline review and a fresh backup.")
    state = _read_json(directory / "backup-state.json")
    if not isinstance(state, dict) or state.get("state") != "COMPLETE":
        raise ValueError("Backup is incomplete")
    if manifest.get("mode") not in ("compose", "standalone_mysql") or not _valid_identity(manifest.get("source_db")):
        raise ValueError("Invalid source database metadata")
    if not _size(manifest.get("database_bytes")) or not _size(manifest.get("database_free_bytes")):
        raise ValueError("Invalid database size metadata")
    if timestamp(manifest.get("recovery_point")) > timestamp(manifest.get("completed_at")):
        raise ValueError("Recovery point comes after backup completion")
    keys = manifest.get("key_fingerprints")
    if (not isinstance(keys, dict) or set(keys) != set(KEYS)
            or not all(_valid_hash(value) for value in keys.values()) or len(set(keys.values())) != len(KEYS)):
        raise ValueError("Missing or invalid key fingerprints")
    app = manifest.get("application")
    if (not isinstance(app, dict) or set(app) != {"application_sha256", "migration_sha256"}
            or not all(_valid_hash(value) for value in app.values())):
        raise ValueError("Missing application or migration fingerprint")
    if manifest["mode"] == "compose":
        if (not isinstance(manifest.get("source_project"), str)
                or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", manifest["source_project"])
                or not isinstance(manifest.get("source_image"), str)
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", manifest["source_image"])):
            raise ValueError("Invalid Compose source metadata")
    else:
        storage_ids = manifest.get("source_storage")
        if (not isinstance(storage_ids, dict) or set(storage_ids) != {"media", "private_vault"}
                or not all(_valid_hash(value) for value in storage_ids.values())):
            raise ValueError("Missing standalone source storage identity")
    if not isinstance(manifest.get("artifacts"), dict) or set(manifest["artifacts"]) != set(ARTIFACTS):
        raise ValueError("Incomplete backup artifacts")
    reconciled = manifest.get("reconciliation")
    if (not isinstance(reconciled, dict) or set(reconciled) != {"tables", "foreign_keys", "references", "storage"}
            or not _size(reconciled["foreign_keys"]) or not _size(reconciled["references"])
            or not isinstance(reconciled["tables"], dict) or set(reconciled["tables"]) != dr_checks.supported_tables()
            or not isinstance(reconciled["storage"], dict) or set(reconciled["storage"]) != {"media", "private_vault"}):
        raise ValueError("Invalid reconciliation metadata")
    for table in reconciled["tables"].values():
        if (not isinstance(table, dict) or not _size(table.get("rows"))
                or not _valid_hash(table.get("sha256")) or not _valid_hash(table.get("ddl_sha256"))):
            raise ValueError("Invalid table reconciliation metadata")
    for storage in reconciled["storage"].values():
        if (not isinstance(storage, dict) or not _size(storage.get("expanded_bytes"))
                or not _size(storage.get("files")) or not _valid_hash(storage.get("tree_sha256"))):
            raise ValueError("Invalid storage reconciliation metadata")
    check_payload(directory, manifest)
    return manifest


def recovery_age_seconds(directory, *, incident=None):
    incident = incident or now()
    point = timestamp(validate_backup(directory)["recovery_point"])
    if incident < point:
        raise ValueError("Recovery point is later than the incident")
    return (incident - point).total_seconds()


def require_compatible(manifest, keys, mode):
    if manifest["mode"] != mode:
        raise ValueError("Backup and restore deployment modes differ")
    if key_fingerprints(keys) != manifest["key_fingerprints"]:
        raise ValueError("Restore keys differ from the backup")
    if dr_checks.application_identity() != manifest["application"]:
        raise ValueError("Restore application or migration fingerprint differs from the backup")


def backup_manifest(directory, *, point, source_db, reconciled, database_bytes, database_free_bytes, keys, **identity):
    manifest = {
        "format_version": FORMAT_VERSION, "recovery_point": point.isoformat(), "completed_at": now().isoformat(),
        "source_db": source_db, "database_bytes": database_bytes, "database_free_bytes": database_free_bytes,
        "reconciliation": reconciled, "application": dr_checks.application_identity(), "key_fingerprints": keys,
        **identity,
        "artifacts": {name: {"bytes": (directory / name).stat().st_size, "sha256": digest(directory / name)}
                      for name in ARTIFACTS},
    }
    check_payload(directory, manifest)
    return manifest


def finish_backup(directory, manifest):
    manifest["completed_at"] = now().isoformat()
    _write_json(directory / "manifest.json", manifest)
    status(directory, "backup", "COMPLETE", "published")


def storage_bytes(reconciled):
    return sum(store["expanded_bytes"] for store in reconciled["storage"].values())


def compare_snapshot(expected, actual):
    if expected != actual:
        raise ValueError("Recovery reconciliation mismatch (table content, schema, FK or storage)")


class Compose:
    def __init__(self, *, project, env_file, timeout=DEFAULT_TIMEOUT):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project):
            raise ValueError("Invalid Compose project name")
        self.project = project
        self.timeout = timeout_seconds(timeout)
        env_file = safe_path(env_file)
        if not env_file.is_file():
            raise ValueError("Missing Compose environment file")
        self.environment = dict(os.environ, KMG_ENV_FILE=str(env_file))
        self.prefix = ["docker", "compose", "--project-name", project, "--env-file", str(env_file),
                       "--file", str(ROOT / "compose.yaml")]

    def run(self, arguments, **kwargs):
        return subprocess.run(self.prefix + list(arguments), cwd=ROOT, env=self.environment, check=True,
                              timeout=self.timeout, stderr=subprocess.DEVNULL, **kwargs)

    def capture(self, arguments):
        return self.run(arguments, stdout=subprocess.PIPE, text=True).stdout.strip()

    def docker(self, arguments):
        return subprocess.run(["docker", *arguments], cwd=ROOT, env=self.environment, check=True,
                              timeout=self.timeout, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.strip()

    def config(self):
        return json.loads(self.capture(["config", "--format", "json"]))

    def inspect(self, action):
        output = self.capture(["run", "--rm", "--no-deps", "-T", "web", "python", "-m", "deployment.dr_checks",
                               action, "--timeout", str(self.timeout)])
        return json.loads(output)

    def image_id(self, configuration):
        image = configuration["services"]["web"]["image"]
        identifier = self.docker(["image", "inspect", "--format", "{{.Id}}", image])
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", identifier):
            raise ValueError("Missing immutable application image identity")
        return identifier

    def free_bytes(self, image):
        return int(self.docker(["run", "--rm", "--read-only", "--network", "none", image, "python", "-c",
                                "import shutil; print(shutil.disk_usage('/').free)"]))


def check_configuration(compose, config):
    if config.get("name") != compose.project:
        raise ValueError("Compose project identity mismatch")
    for key in STATE_VOLUMES:
        volume = config["volumes"][key]
        if volume.get("external") or volume.get("driver_opts") or volume.get("name") != f"{compose.project}_{key}":
            raise ValueError("Compose refuses external or non-project storage volumes")
    for service, target, source in (("db", "/var/lib/mysql", "mysql_data"), ("web", "/app/media", "media_data"),
                                    ("web", "/app/private_vault", "vault_data"), ("redis", "/data", "redis_data")):
        mounts = [volume for volume in config["services"][service]["volumes"] if volume.get("target") == target]
        if len(mounts) != 1 or mounts[0].get("source") != source or mounts[0].get("type") != "volume" or mounts[0].get("read_only"):
            raise ValueError("Unexpected Compose volume mount")
    services = config["services"]
    env = services["web"]["environment"]
    db_env = services["db"]["environment"]
    if (services["db"].get("ports") or env.get("DB_HOST") != "db" or env.get("DATABASE_URL")
            or env.get("DB_NAME") != db_env.get("MYSQL_DATABASE")
            or env.get("MEDIA_ROOT") != "/app/media" or env.get("PRIVATE_VAULT_ROOT") != "/app/private_vault"):
        raise ValueError("Unexpected Compose database or storage settings")


def require_fresh_target(compose, config, manifest, existing_volumes):
    check_configuration(compose, config)
    if compose.project == manifest.get("source_project"):
        raise ValueError("Restore requires a different, fresh Compose project")
    env = config["services"]["web"]["environment"]
    if not compose.project.startswith("kmg-dr-") or env.get("KMG_DR_TARGET") != "true":
        raise ValueError("Restore requires a dedicated kmg-dr- project and KMG_DR_TARGET=true")
    require_compatible(manifest, env, "compose")
    if compose.image_id(config) != manifest["source_image"]:
        raise ValueError("Restore image differs from the backup")
    if any(config["volumes"][key]["name"] in existing_volumes for key in STATE_VOLUMES):
        raise ValueError("Restore target has existing volumes; choose a fresh project")
    if compose.capture(["ps", "--all", "--quiet"]):
        raise ValueError("Restore target has existing containers; choose a fresh project")


def _running(compose):
    return set(compose.capture(["ps", "--services", "--status", "running"]).splitlines())


@contextmanager
def project_operation(project):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project):
        raise ValueError("Invalid Compose project name")
    owner = os.getuid() if hasattr(os, "getuid") else 0
    root = safe_path(Path(tempfile.gettempdir()) / f"kmg-dr-locks-{owner}")
    root.mkdir(mode=0o700, exist_ok=True)
    if hasattr(os, "getuid") and (root.stat().st_uid != owner or root.stat().st_mode & 0o077):
        raise ValueError("Recovery lock directory is not private")
    path = safe_path(root / project)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "rb+") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("Another recovery operation owns this Compose project") from None
        # Đóng tệp là nhả khóa, kể cả khi bị ngắt giữa chừng.
        yield


@contextmanager
def stopped_compose_writers(compose):
    running = _running(compose)
    if "db" not in running or "migrate" in running or running.difference(("db", "redis", *WRITERS)):
        raise ValueError("Unverified Compose writers or database state")
    resume = [service for service in reversed(WRITERS) if service in running]
    try:
        if resume:
            compose.run(["stop", "--timeout", "60", *resume])
        if _running(compose).intersection(WRITERS):
            raise ValueError("Compose writers are still running")
        yield
        if _running(compose).intersection(WRITERS):
            raise ValueError("Compose writers resumed during the backup")
    finally:
        if resume:
            compose.run(["start", *resume])
        if _running(compose).intersection(WRITERS) != set(resume):
            raise ValueError("Original writer state could not be re-established")


def backup(compose, destination, *, maintenance=False):
    with project_operation(compose.project):
        return _backup(compose, destination, maintenance=maintenance)


def _backup(compose, destination, *, maintenance):
    if maintenance is not True:
        raise ValueError("Confirm maintenance and pause external DB/file writers first")
    config = compose.config()
    check_configuration(compose, config)
    keys = key_fingerprints(config["services"]["web"]["environment"])
    image = compose.image_id(config)
    for service in ("web", "scheduler", "migrate"):
        for container in compose.capture(["ps", "--all", "--quiet", service]).splitlines():
            if compose.docker(["inspect", "--format", "{{.Image}}", container]) != image:
                raise ValueError("Compose running application image differs from the configured image")
    for key in ("mysql_data", "media_data", "vault_data"):
        volume = config["volumes"][key]["name"]
        labels = json.loads(compose.docker(["volume", "inspect", "--format", "{{json .Labels}}", volume]))
        if not labels or labels.get("com.docker.compose.project") != compose.project or labels.get("com.docker.compose.volume") != key:
            raise ValueError("Required source volume is missing or belongs to a different project")
    directory = reserve_directory(destination)
    phase = "quiesce"
    status(directory, "backup", "IN_PROGRESS", phase)
    try:
        with stopped_compose_writers(compose):
            point = now()
            phase = "source_reconciliation"
            source = compose.inspect("snapshot")
            if (not _valid_identity(source["identity"])
                    or source["application"] != dr_checks.application_identity()):
                raise ValueError("Compose source database or application identity is invalid")
            snapshot = source["snapshot"]
            database_bytes = source["database_bytes"]
            require_capacity(directory, 3 * database_bytes + storage_bytes(snapshot) + SLACK_BYTES)
            free = compose.free_bytes(image)
            phase = "capture"
            for name in ARTIFACTS:
                with (directory / name).open("xb") as output:
                    (directory / name).chmod(0o600)
                    if name == "database.sql":
                        compose.run(["exec", "-T", "db", "sh", "-c", DUMP], stdout=output)
                    else:
                        storage = name.removesuffix(".tar.gz")
                        compose.run(["run", "--rm", "--no-deps", "-T", "web", "python", "-m",
                                     "deployment.volume_archive", "export", storage], stdout=output)
            phase = "verify_capture"
            after = compose.inspect("snapshot")
            if after["identity"] != source["identity"] or after["application"] != source["application"]:
                raise ValueError("Source database identity changed during backup")
            compare_snapshot(snapshot, after["snapshot"])
            manifest = backup_manifest(directory, point=point, source_db=source["identity"], reconciled=snapshot,
                                       database_bytes=database_bytes, database_free_bytes=free, keys=keys,
                                       mode="compose", source_project=compose.project, source_image=image)
            phase = "resume_writers"
        finish_backup(directory, manifest)
    except BaseException as error:
        failed(directory, "backup", phase, error)
        raise
    print(f"Verified backup: {directory}")
    return manifest


def restore(compose, source, *, state_dir):
    with project_operation(compose.project):
        return _restore(compose, source, state_dir=state_dir)


def _restore(compose, source, *, state_dir):
    source = safe_path(source)
    manifest = validate_backup(source)
    state_dir = safe_path(state_dir)
    distinct_paths(source, state_dir)
    config = compose.config()
    volumes = set(compose.docker(["volume", "ls", "--format", "{{.Name}}"]).splitlines())
    require_fresh_target(compose, config, manifest, volumes)
    required = 2 * manifest["database_bytes"] + sum(row["bytes"] for row in manifest["artifacts"].values())
    required += storage_bytes(manifest["reconciliation"]) + SLACK_BYTES
    if compose.free_bytes(manifest["source_image"]) < required:
        raise ValueError("Insufficient space for Compose restore")
    receipt = reserve_directory(state_dir)
    started = monotonic()
    phase = "start_target"
    timings = {}
    status(receipt, "restore", "IN_PROGRESS", phase, project=compose.project)
    try:
        compose.run(["up", "-d", "--wait", "--wait-timeout", "180", "db", "redis"])
        target = compose.inspect("empty")
        identity = target["identity"]
        if (not _valid_identity(identity) or identity["server_uuid"] == manifest["source_db"]["server_uuid"]
                or target["application"] != manifest["application"]):
            raise ValueError("Restore database identity is invalid or matches the source")
        phase = "import_sql"
        stage = monotonic()
        with (source / "database.sql").open("rb") as sql:
            compose.run(["exec", "-T", "db", "sh", "-c", IMPORT], stdin=sql)
        timings["database_seconds"] = monotonic() - stage
        phase = "restore_storage"
        stage = monotonic()
        for name in ARTIFACTS[1:]:
            storage = name.removesuffix(".tar.gz")
            with (source / name).open("rb") as archive:
                compose.run(["run", "--rm", "--no-deps", "-T", "web", "python", "-m",
                             "deployment.volume_archive", "restore", storage], stdin=archive)
        timings["storage_seconds"] = monotonic() - stage
        phase = "reconcile"
        stage = monotonic()
        checked = compose.inspect("snapshot")
        if checked["identity"] != identity or _running(compose).intersection(WRITERS):
            raise ValueError("Restore target changed or writers are running")
        compare_snapshot(manifest["reconciliation"], checked["snapshot"])
        timings["reconciliation_seconds"] = monotonic() - stage
        status(receipt, "restore", "RECONCILED", phase, project=compose.project,
               total_seconds=monotonic() - started, **timings)
    except BaseException as error:
        isolated = False
        try:
            writers = sorted(_running(compose).intersection(WRITERS))
            if writers:
                compose.run(["stop", "--timeout", "60", *writers])
            isolated = not _running(compose).intersection(WRITERS)
        except Exception:
            pass
        failed(receipt, "restore", phase, error, project=compose.project, writers_stopped=isolated, **timings)
        raise
    print(f"Reconciled new project {compose.project}. Run application smoke checks before enabling writers.")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("backup", "restore"):
        command = subparsers.add_parser(action)
        command.add_argument("--project", required=True)
        command.add_argument("--env-file", required=True)
        command.add_argument("--timeout", type=timeout_seconds, default=DEFAULT_TIMEOUT)
        if action == "backup":
            command.add_argument("--output", required=True)
            command.add_argument("--maintenance", required=True, action="store_true",
                                 help="Confirm window and quiescence of external writers")
        else:
            command.add_argument("--input", required=True)
            command.add_argument("--state-dir", required=True, help="New directory for the restore receipt")
    check = subparsers.add_parser("check", help="Validate a backup and its RPO age")
    check.add_argument("--input", required=True)
    check.add_argument("--incident-utc", type=timestamp)
    args = parser.parse_args()
    try:
        if args.action == "check":
            age = recovery_age_seconds(args.input, incident=args.incident_utc)
            print(f"backup_age_seconds={age:.0f} rpo_status={'PASS' if age <= 86400 else 'EXPIRED'}")
            return 0 if age <= 86400 else 1
        compose = Compose(project=args.project, env_file=args.env_file, timeout=args.timeout)
        if args.action == "backup":
            backup(compose, args.output, maintenance=args.maintenance)
        else:
            restore(compose, args.input, state_dir=args.state_dir)
    except (Exception, KeyboardInterrupt) as error:
        # Lỗi của tiến trình con có thể chứa biến môi trường hoặc giá trị trong cơ sở dữ liệu.
        print(f"{args.action} failed: {type(error).__name__}. Check the recovery receipt and choose a fresh target.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
