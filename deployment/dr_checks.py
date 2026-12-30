"""Thu bằng chứng chỉ đọc về cơ sở dữ liệu và tệp cho gói khôi phục KMG."""

from collections import defaultdict
from contextlib import closing
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

from deployment.volume_archive import ROOTS, safe_name, safe_path, storage_inventory


ROOT = Path(__file__).resolve().parent.parent
FILE_FIELDS = {
    "accounts_user": ("avatar", "media"),
    "events_event": ("cover", "media"),
    "pages_clubofficer": ("photo", "media"),
    "finance_financialtransaction": ("receipt", "private_vault"),
    "operations_tasksubmission": ("attachment", "private_vault"),
    "organizing_expense": ("receipt", "private_vault"),
    "programs_departmentproposal": ("attachment", "private_vault"),
    "programs_documentversion": ("file", "private_vault"),
    "social_chatattachment": ("file", "private_vault"),
    "social_socialpostattachment": ("file", "private_vault"),
}


def app_roots():
    return [p for p in ROOT.iterdir() if p.is_dir() and (p / "__init__.py").is_file()]


def supported_tables():
    manifest = json.loads((ROOT / "docs/database/data_readiness/data_source_manifest.json").read_text(encoding="utf-8"))
    return {entry["table"] for entry in manifest["tables"]}


def application_identity():
    code = hashlib.sha256()
    schema = hashlib.sha256()
    paths = [ROOT / "requirements.txt", ROOT / "requirements-production.txt"]
    for directory in app_roots():
        paths.extend(p for p in directory.rglob("*.py")
                     if not p.name.startswith("test") and "tests" not in p.relative_to(ROOT).parts)
    migration_count = 0
    for path in sorted(paths, key=lambda p: p.relative_to(ROOT).as_posix()):
        relative = path.relative_to(ROOT).as_posix()
        record = relative.encode() + b"\0" + hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).digest()
        code.update(record)
        if "/migrations/" in relative and path.name != "__init__.py":
            schema.update(record)
            migration_count += 1
    if not migration_count:
        raise ValueError("Application migration files are unavailable")
    return {"application_sha256": code.hexdigest(), "migration_sha256": schema.hexdigest()}


def connect(*, host, port, database, user, password, timeout):
    import pymysql

    return pymysql.connect(host=host, port=int(port), database=database, user=user, password=password,
                           charset="utf8mb4", autocommit=True, local_infile=False,
                           connect_timeout=min(10, timeout), read_timeout=timeout, write_timeout=timeout)


def fetch(connection, statement, params=()):
    with connection.cursor() as cursor:
        cursor.execute(statement, params)
        return cursor.fetchall()


def mysql_identity(connection, expected_name, expected_uuid=None):
    rows = fetch(connection, "SELECT DATABASE(), @@server_uuid, VERSION(), @@foreign_key_checks, @@datadir")
    if len(rows) != 1 or len(rows[0]) != 5:
        raise ValueError("Unverified MySQL identity")
    name, uuid, version, foreign_keys, datadir = rows[0]
    if (name != expected_name or not re.fullmatch(r"[\da-f-]{36}", uuid or "")
            or (expected_uuid is not None and uuid != expected_uuid)
            or not re.fullmatch(r"8\.4\.[0-9]+(?:[-+].+)?", version or "")
            or foreign_keys != 1 or not datadir):
        raise ValueError("Unverified MySQL identity or foreign_key_checks")
    return {"database": name, "server_uuid": uuid, "version": version}, datadir


def database_objects(connection):
    return fetch(connection, """
        SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE()
        UNION ALL SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE()
        UNION ALL SELECT TRIGGER_NAME FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()
        UNION ALL SELECT EVENT_NAME FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE()
    """)


def require_empty_database(connection):
    if database_objects(connection):
        raise ValueError("Restore database is not empty")


def quote(identifier):
    return "`" + identifier.replace("`", "``") + "`"


def _check_references(table, names, row, roots, verified_files):
    field, kind = FILE_FIELDS[table]
    name = row[names.index(field)]
    if not name:
        return 0
    key = (kind, name)
    if key not in verified_files:
        path = safe_path(roots[kind].joinpath(*safe_name(name)))
        if not path.is_file():
            raise ValueError(f"Storage reference is missing in {table}")
        with path.open("rb") as source:
            verified_files[key] = hashlib.file_digest(source, "sha256").hexdigest()
    checksum_field = {"programs_documentversion": "checksum_sha256",
                      "finance_financialtransaction": "receipt_checksum_sha256"}.get(table)
    if checksum_field:
        expected = row[names.index(checksum_field)]
        if (expected or table == "programs_documentversion") and verified_files[key] != expected:
            raise ValueError("Vault checksum does not match its database reference")
    return 1


def snapshot(connection, roots, *, timeout):
    from pymysql.cursors import SSCursor
    from deployment.sqlite_to_mysql import _canonical_row_bytes, _update_row_sha256

    deadline = time.monotonic() + timeout
    roots = {kind: safe_path(path) for kind, path in roots.items()}
    storage = {kind: storage_inventory(path) for kind, path in roots.items()}
    rows = fetch(connection, """
        SELECT TABLE_NAME, ENGINE, TABLE_COLLATION, COALESCE(DATA_LENGTH,0)+COALESCE(INDEX_LENGTH,0)
        FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME
    """)
    if ({row[0] for row in rows} != supported_tables()
            or any(engine != "InnoDB" or not collation.startswith("utf8mb4_") for _, engine, collation, _ in rows)
            or len(database_objects(connection)) != len(rows)):
        raise ValueError("Database does not match the supported KMG schema")
    expected_migrations = {
        (app.name, path.stem)
        for app in app_roots()
        for path in (app / "migrations").glob("[0-9]*.py")
    }
    application_labels = {app for app, _ in expected_migrations}
    applied = set(fetch(connection, "SELECT app,name FROM django_migrations"))
    if {(app, name) for app, name in applied if app in application_labels} != expected_migrations:
        raise ValueError("Database application migrations differ from the checkout")
    columns = defaultdict(list)
    for table, column, kind in fetch(connection, """
        SELECT TABLE_NAME,COLUMN_NAME,DATA_TYPE FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,ORDINAL_POSITION
    """):
        columns[table].append((column, kind))
    keys = defaultdict(list)
    for table, key, col, parent_schema, parent, parent_col in fetch(connection, """
        SELECT TABLE_NAME,CONSTRAINT_NAME,COLUMN_NAME,REFERENCED_TABLE_SCHEMA,REFERENCED_TABLE_NAME,REFERENCED_COLUMN_NAME
        FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE()
        AND (CONSTRAINT_NAME='PRIMARY' OR REFERENCED_TABLE_NAME IS NOT NULL)
        ORDER BY TABLE_NAME,CONSTRAINT_NAME,ORDINAL_POSITION
    """):
        keys[table, key].append((col, parent_schema, parent, parent_col))

    foreign_keys = 0
    for (table, key), fields in keys.items():
        if key == "PRIMARY":
            continue
        foreign_keys += 1
        if any(schema != connection.db.decode("utf8") for _, schema, _, _ in fields):
            raise ValueError("Unexpected cross-schema foreign key")
        non_null = " AND ".join(f"c.{quote(col)} IS NOT NULL" for col, *_ in fields)
        pairs = " AND ".join(f"c.{quote(col)}=p.{quote(parent_col)}" for col, _, _, parent_col in fields)
        parent = quote(fields[0][2])
        if fetch(connection, f"SELECT 1 FROM {quote(table)} c WHERE {non_null} AND NOT EXISTS "
                             f"(SELECT 1 FROM {parent} p WHERE {pairs}) LIMIT 1"):
            raise ValueError(f"Orphan foreign key in {table}")

    verified_files = {}
    references = 0
    tables = {}
    with connection.cursor() as cursor:
        cursor.execute("SET time_zone = '+00:00'")
    for table, _, _, _ in rows:
        if time.monotonic() >= deadline:
            raise TimeoutError("Database reconciliation exceeded its deadline")
        definition = fetch(connection, f"SHOW CREATE TABLE {quote(table)}")[0][1]
        definition = re.sub(r"(?m)(^\) ENGINE=[^\n]*?) AUTO_INCREMENT=\d+", r"\1", definition)
        names = [column for column, _ in columns[table]]
        json_fields = {name for name, kind in columns[table] if kind == "json"}
        order_columns = keys[table, "PRIMARY"]
        if not order_columns:
            raise ValueError(f"Missing primary key in {table}")
        order = ",".join(quote(field[0]) for field in order_columns)
        content = hashlib.sha256()
        count = 0
        with connection.cursor(SSCursor) as cursor:
            cursor.execute(f"SELECT * FROM {quote(table)} ORDER BY {order}")
            for row in cursor:
                count += 1
                if count % 1000 == 0 and time.monotonic() >= deadline:
                    raise TimeoutError("Database reconciliation exceeded its deadline")
                _update_row_sha256(content, _canonical_row_bytes(names, row, {"json_cols": json_fields}))
                if table in FILE_FIELDS:
                    references += _check_references(table, names, row, roots, verified_files)
        tables[table] = {"rows": count, "sha256": content.hexdigest(),
                         "ddl_sha256": hashlib.sha256(definition.encode()).hexdigest()}
    return {
        "tables": tables, "foreign_keys": foreign_keys, "references": references, "storage": storage,
    }, sum(int(size) for _, _, _, size in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("identity", "snapshot", "empty"))
    parser.add_argument("--timeout", type=int, required=True)
    args = parser.parse_args()
    database = os.environ["DB_NAME"]
    with closing(connect(host=os.environ["DB_HOST"], port=os.environ["DB_PORT"], database=database,
                         user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"], timeout=args.timeout)) as connection:
        identity, _ = mysql_identity(connection, database)
        output = {"identity": identity, "application": application_identity()}
        if args.action == "snapshot":
            output["snapshot"], output["database_bytes"] = snapshot(connection, ROOTS, timeout=args.timeout)
        elif args.action == "empty":
            require_empty_database(connection)
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Trình điều khiển có thể đưa câu lệnh hoặc nội dung dòng vào thông báo lỗi.
        print(f"Recovery check failed: {type(error).__name__}", file=sys.stderr)
        raise SystemExit(1) from None
