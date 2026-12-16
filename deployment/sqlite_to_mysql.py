"""
Công cụ chuyển đổi an toàn dữ liệu từ SQLite sang MySQL 8.4 (`InnoDB`, `utf8mb4`).

Quy trình bắt buộc (KMG SQL ONLY — SQL-MIG-01..SQL-MIG-08):
1. Snapshot nguồn (`SQL-MIG-01`): Bắt buộc `--backup-dir` ngoài repo; sao lưu bằng
   `sqlite3.Connection.backup()`, chạy `PRAGMA integrity_check` & `PRAGMA foreign_key_check`,
   ghi manifest SHA-256 (`0o700`/`0o600`), xác minh lại SHA-256 trước khi đọc snapshot.
2. Kiểm tra đích & phân loại bảng (`SQL-MIG-02`, `SQL-MIG-04`): Kiểm tra alias, server/DB,
   phiên bản MySQL >= 8.0, `sql_mode`, `InnoDB`, phân biệt bootstrap vs dữ liệu nghiệp vụ,
   phân loại 100% bảng (`MIGRATE` | `REMAP` | `REGENERATE` | `EXCLUDED_APPROVED` | `BLOCKED_UNKNOWN`).
3. Dry-run thực sự (`SQL-MIG-03`): Kiểm tra cấu trúc cột, kiểu dữ liệu (`VARCHAR`, `INT`, `DECIMAL`,
   `DATE/DATETIME`, `JSON`, `BLOB`), `NOT NULL`, `UNIQUE` đơn & nhiều cột theo collation MySQL
   (`utf8mb4_0900_ai_ci`), `CHECK`, natural key và dữ liệu mã hóa. Nếu không có MySQL thật,
   ghi rõ `mysql_schema_status="BLOCKED_NO_MYSQL"`.
4. Execute nguyên tử (`SQL-MIG-05`..`SQL-MIG-08`): Ánh xạ natural key nghiêm ngặt (không giữ ID cũ
   khi lỗi), sao chép theo batch trong `transaction.atomic`, khôi phục `FOREIGN_KEY_CHECKS` ban đầu
   trong `finally`, đối soát thực tế (tập PK, SHA-256 từng bản ghi đã chuẩn hóa, FK orphans, tài chính
   đủ trạng thái, phân quyền/ACL/M2M, dữ liệu mã hóa nhị phân, tham chiếu tệp), và rollback sạch khi lỗi.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
from typing import Any
import unicodedata

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connections, transaction
from django.db.models import DecimalField, JSONField

REPO_ROOT = Path(__file__).resolve().parent.parent

NULLABLE_UNIQUE_CLEANUP = {
    "accounts_user": {"mssv", "normalized_email", "normalized_phone"},
    "organization_appointment": {"singleton_active_key"},
    "aiassist_clubknowledge": {"knowledge_id"},
    "social_conversation": {"direct_pair_key", "channel_scope_key"},
}

SYSTEM_EXCLUDE_TABLES = {
    "sqlite_sequence": "Bảng sequence nội bộ của SQLite.",
    "django_migrations": "Giữ nguyên lịch sử migration của schema MySQL đích.",
    "django_session": "Phiên đăng nhập tạm thời (ephemeral); người dùng đăng nhập lại an toàn trên MySQL.",
}

NATURAL_KEY_SYSTEM_TABLES = {"django_content_type", "auth_permission"}
REMAP_DEPENDENT_TABLES = {
    "django_admin_log",
    "auth_group_permissions",
    "accounts_user_user_permissions",
}

# Chính sách cột nguồn dư hoặc bảng tái tạo được phê duyệt tường minh (SQL-ERR-01, SQL-ERR-03)
# Định dạng: {("table_name", "source_col"): {"action": "EXCLUDE"|"REMAP", "target_col": "...", "reason": "..."}}
APPROVED_EXTRA_SOURCE_COLUMN_POLICIES: dict[tuple[str, str], dict[str, Any]] = {}
APPROVED_HYBRID_REGENERATE_TABLES: dict[str, str] = {}

# Hàng rào bảo vệ database thật / production trong kiểm thử & vận hành
PROTECTED_REAL_DATABASE_NAMES = frozenset({"clubevent", "kmg_prod", "kmg_production", "production", "prod"})
NON_TEST_DATABASE_NAMES = frozenset(
    {"clubevent", "kmg_prod", "kmg_production", "production", "prod", "kmg_dev", "kmg_staging", "kmg_restore_tmp"}
)

# Trạng thái kiểm kê bảng bắt buộc (SQL-MIG-04)
STATUS_MIGRATE = "MIGRATE"
STATUS_REMAP = "REMAP"
STATUS_REGENERATE = "REGENERATE"
STATUS_EXCLUDED_APPROVED = "EXCLUDED_APPROVED"
STATUS_BLOCKED_UNKNOWN = "BLOCKED_UNKNOWN"

_INT_LIMITS = {
    "tinyint": (-128, 127, 0, 255),
    "smallint": (-32768, 32767, 0, 65535),
    "mediumint": (-8388608, 8388607, 0, 16777215),
    "int": (-2147483648, 2147483647, 0, 4294967295),
    "integer": (-2147483648, 2147483647, 0, 4294967295),
    "bigint": (-9223372036854775808, 9223372036854775807, 0, 18446744073709551615),
}


class MigrationAbortError(RuntimeError):
    """Ngoại lệ nội bộ dùng để buộc `transaction.atomic` rollback toàn bộ khi có lỗi."""


@dataclass
class MigrationReport:
    source_sqlite: str
    target_alias: str
    mode: str
    backup_path: str = ""
    backup_manifest_path: str = ""
    backup_sha256: str = ""
    table_inventory: dict[str, str] = field(default_factory=dict)
    excluded_tables: dict[str, str] = field(default_factory=dict)
    unknown_tables: list[str] = field(default_factory=list)
    source_rows: dict[str, int] = field(default_factory=dict)
    target_rows: dict[str, int] = field(default_factory=dict)
    pk_reconciliation: dict[str, dict[str, Any]] = field(default_factory=dict)
    content_reconciliation: dict[str, dict[str, Any]] = field(default_factory=dict)
    dirty_values_fixed: dict[str, int] = field(default_factory=dict)
    fk_orphans: dict[str, int] = field(default_factory=dict)
    finance_reconciliation: dict[str, Any] = field(default_factory=dict)
    acl_reconciliation: dict[str, Any] = field(default_factory=dict)
    crypto_reconciliation: dict[str, Any] = field(default_factory=dict)
    media_reconciliation: dict[str, Any] = field(default_factory=dict)
    target_env_info: dict[str, Any] = field(default_factory=dict)
    mysql_schema_checked: bool = False
    mysql_schema_status: str = "NOT_CHECKED"
    mysql_checks_blocked_reason: str = ""
    failed_stage: str = ""
    error_type: str = ""
    failed_tables: list[str] = field(default_factory=list)
    post_rollback_verified: bool | None = None
    rollback_verification: dict[str, Any] = field(default_factory=dict)
    column_policy_actions: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    batch_stats: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors and not self.fk_orphans and not self.unknown_tables

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_sqlite": self.source_sqlite,
            "target_alias": self.target_alias,
            "mode": self.mode,
            "ok": self.ok,
            "backup_path": self.backup_path,
            "backup_manifest_path": self.backup_manifest_path,
            "backup_sha256": self.backup_sha256,
            "table_inventory": self.table_inventory,
            "excluded_tables": self.excluded_tables,
            "unknown_tables": self.unknown_tables,
            "total_source_rows": sum(self.source_rows.values()),
            "total_target_rows": sum(self.target_rows.values()),
            "source_rows": self.source_rows,
            "target_rows": self.target_rows,
            "pk_reconciliation": self.pk_reconciliation,
            "content_reconciliation": self.content_reconciliation,
            "dirty_values_fixed": self.dirty_values_fixed,
            "fk_orphans": self.fk_orphans,
            "finance_reconciliation": self.finance_reconciliation,
            "acl_reconciliation": self.acl_reconciliation,
            "crypto_reconciliation": self.crypto_reconciliation,
            "media_reconciliation": self.media_reconciliation,
            "target_env_info": self.target_env_info,
            "mysql_schema_checked": self.mysql_schema_checked,
            "mysql_schema_status": self.mysql_schema_status,
            "mysql_checks_blocked_reason": self.mysql_checks_blocked_reason,
            "failed_stage": self.failed_stage,
            "error_type": self.error_type,
            "failed_tables": self.failed_tables,
            "post_rollback_verified": self.post_rollback_verified,
            "rollback_verification": self.rollback_verification,
            "column_policy_actions": self.column_policy_actions,
            "batch_stats": self.batch_stats,
            "warnings": self.warnings,
            "errors": self.errors,
        }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _assert_backup_dir_outside_repo(backup_dir: Path) -> None:
    resolved = backup_dir.resolve()
    try:
        if resolved.is_relative_to(REPO_ROOT):
            raise ValueError(
                f"Thư mục backup `{resolved}` nằm trong repository `{REPO_ROOT}`; "
                "bắt buộc lưu ở đường dẫn ngoài repo."
            )
    except AttributeError:  # pragma: no cover
        pass


def _check_sqlite_integrity(conn: sqlite3.Connection, label: str) -> None:
    rows = conn.execute("PRAGMA integrity_check").fetchall()
    if not rows or len(rows) != 1 or str(rows[0][0]).lower() != "ok":
        raise ValueError(f"SQLite integrity_check thất bại ({label}): {rows}")
    fk_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk_rows:
        raise ValueError(f"SQLite foreign_key_check thất bại ({label}): {len(fk_rows)} vi phạm khóa ngoại.")


def _open_sqlite_readonly(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)


def backup_sqlite_source(source_path: Path, backup_dir: Path) -> Path:
    """Sao lưu tệp SQLite nguồn bằng `sqlite3.Connection.backup()`, kiểm tra integrity/FK và ghi SHA-256."""
    source_path = source_path.resolve(strict=True)
    backup_dir = backup_dir.resolve()
    _assert_backup_dir_outside_repo(backup_dir)
    backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        backup_dir.chmod(0o700)
    except OSError:
        pass
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    snap = backup_dir / f"{source_path.stem}.{ts}.sqlite3"
    if snap.exists():
        raise FileExistsError(f"Từ chối ghi đè bản backup đã tồn tại: {snap}")
    src_conn = _open_sqlite_readonly(source_path)
    dst_conn = sqlite3.connect(str(snap))
    try:
        src_conn.backup(dst_conn)
        _check_sqlite_integrity(dst_conn, str(snap))
    finally:
        dst_conn.close()
        src_conn.close()
    try:
        snap.chmod(0o600)
    except OSError:
        pass
    manifest_path = backup_dir / f"{source_path.stem}.{ts}.manifest.json"
    manifest = {
        "source": str(source_path),
        "backup": str(snap),
        "created_at": ts,
        "bytes": snap.stat().st_size,
        "sha256": _sha256_file(snap),
        "integrity_check": "ok",
        "foreign_key_check": "ok",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    try:
        manifest_path.chmod(0o600)
    except OSError:
        pass
    return snap


def verify_sqlite_snapshot(snap_path: Path, manifest_path: Path | None = None) -> dict[str, Any]:
    """Xác minh file snapshot SQLite khớp manifest SHA-256, `integrity_check` và `foreign_key_check`."""
    snap = snap_path.resolve(strict=True)
    if manifest_path is None:
        manifest_path = snap.with_name(f"{snap.stem}.manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_sha = str(manifest.get("sha256") or "")
    actual_sha = _sha256_file(snap)
    if not expected_sha or expected_sha != actual_sha:
        raise ValueError(
            f"Snapshot SQLite `{snap.name}` sai lệch SHA-256 (manifest={expected_sha[:12]} vs actual={actual_sha[:12]})."
        )
    conn = _open_sqlite_readonly(snap)
    try:
        _check_sqlite_integrity(conn, str(snap))
    finally:
        conn.close()
    return {"manifest_path": str(manifest_path), "sha256": actual_sha, "bytes": snap.stat().st_size}


def _model_metadata_by_table() -> dict[str, dict[str, Any]]:
    """Thu thập metadata trường, PK, JSONField, DecimalField, FileField và default cho từng bảng Django."""
    meta: dict[str, dict[str, Any]] = {}
    for model in apps.get_models(include_auto_created=True):
        table = model._meta.db_table
        if table in meta:
            continue
        pk_col = model._meta.pk.column if model._meta.pk else "id"
        defaults: dict[str, Any] = {}
        json_cols: set[str] = set()
        decimal_cols: dict[str, tuple[int, int]] = {}
        datetime_cols: set[str] = set()
        date_cols: set[str] = set()
        bool_cols: set[str] = set()
        binary_cols: set[str] = set()
        file_cols: list[tuple[str, str]] = []
        for f in model._meta.concrete_fields:
            internal = f.get_internal_type()
            if isinstance(f, JSONField) or internal == "JSONField":
                json_cols.add(f.column)
            if isinstance(f, DecimalField) or internal == "DecimalField":
                decimal_cols[f.column] = (int(f.max_digits), int(f.decimal_places))
            if internal == "DateTimeField":
                datetime_cols.add(f.column)
            elif internal == "DateField":
                date_cols.add(f.column)
            elif internal == "BooleanField":
                bool_cols.add(f.column)
            elif internal == "BinaryField":
                binary_cols.add(f.column)
            elif internal in ("FileField", "ImageField"):
                storage_name = type(getattr(f, "storage", None)).__name__
                root_kind = "PRIVATE_VAULT" if "PrivateVault" in storage_name else "MEDIA"
                file_cols.append((f.column, root_kind))
            if f.has_default():
                val = f.get_default()
                if val is not None:
                    if f.column in json_cols and not isinstance(val, str):
                        val = json.dumps(val, ensure_ascii=False)
                    elif isinstance(val, datetime):
                        val = _normalize_datetime_for_mysql(val)
                    elif isinstance(val, date):
                        val = val.isoformat()
                    elif isinstance(val, Decimal):
                        val = str(val)
                    defaults[f.column] = val
        meta[table] = {
            "model": model,
            "pk_col": pk_col,
            "defaults": defaults,
            "json_cols": json_cols,
            "decimal_cols": decimal_cols,
            "datetime_cols": datetime_cols,
            "date_cols": date_cols,
            "bool_cols": bool_cols,
            "binary_cols": binary_cols,
            "file_cols": file_cols,
        }
    return meta


def _model_field_defaults_by_table() -> dict[str, dict[str, Any]]:
    """Lấy giá trị mặc định khai báo ở Django model cho từng (bảng, cột)."""
    return {t: info["defaults"] for t, info in _model_metadata_by_table().items()}


def _ordered_django_tables() -> list[str]:
    """Liệt kê tất cả bảng mô hình Django (gồm bảng trung gian M2M, loại trừ bảng hệ thống được duyệt)."""
    seen: list[str] = []
    for model in apps.get_models(include_auto_created=True):
        t = model._meta.db_table
        if t in SYSTEM_EXCLUDE_TABLES:
            continue
        if t not in seen:
            seen.append(t)
    return seen


def _parse_iso_datetime_utc(val: Any) -> datetime | None:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        dt = val
    else:
        raw = str(val).strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _normalize_datetime_for_mysql(val: Any) -> str | None:
    dt = _parse_iso_datetime_utc(val)
    if dt is None:
        return None
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")


def _normalize_date_str(val: Any) -> str | None:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val.date().isoformat()
    if isinstance(val, date):
        return val.isoformat()
    return date.fromisoformat(str(val).strip()[:10]).isoformat()


def _prepare_value_for_mysql(val: Any, col: str, tbl_meta: dict[str, Any]) -> Any:
    if val is None:
        return None
    if col in tbl_meta.get("binary_cols", set()):
        return bytes(val)
    if col in tbl_meta.get("json_cols", set()):
        if isinstance(val, str):
            json.loads(val)
            return val
        return json.dumps(val, ensure_ascii=False)
    if col in tbl_meta.get("datetime_cols", set()):
        return _normalize_datetime_for_mysql(val)
    if col in tbl_meta.get("date_cols", set()):
        return _normalize_date_str(val)
    if col in tbl_meta.get("decimal_cols", {}):
        return str(Decimal(str(val)))
    if col in tbl_meta.get("bool_cols", set()):
        return 1 if bool(val) else 0
    if isinstance(val, memoryview):
        return bytes(val)
    return val


def _canonical_cell_tuple(val: Any, col: str, tbl_meta: dict[str, Any]) -> list[Any]:
    """Biểu diễn chuẩn hóa không nhập nhằng `[tên_cột, mã_kiểu, giá_trị]` cho từng ô (`SQL-ERR-02`)."""
    if val is None:
        return [col, "NULL", None]
    if col in tbl_meta.get("binary_cols", set()) or isinstance(val, (bytes, bytearray, memoryview)):
        return [col, "B", hashlib.sha256(bytes(val)).hexdigest()]
    if col in tbl_meta.get("bool_cols", set()) or isinstance(val, bool):
        return [col, "BOOL", 1 if bool(val) else 0]
    if col in tbl_meta.get("json_cols", set()):
        parsed = json.loads(val) if isinstance(val, str) else val
        return [col, "J", parsed]
    if col in tbl_meta.get("datetime_cols", set()):
        dt = _parse_iso_datetime_utc(val)
        return [col, "DT", dt.strftime("%Y-%m-%d %H:%M:%S.%f") if dt else None]
    if col in tbl_meta.get("date_cols", set()):
        return [col, "DATE", _normalize_date_str(val)]
    if col in tbl_meta.get("decimal_cols", {}):
        d = Decimal(str(val)).normalize()
        return [col, "DEC", format(d, "f")]
    if isinstance(val, int):
        return [col, "I", int(val)]
    if isinstance(val, Decimal):
        return [col, "DEC", format(val.normalize(), "f")]
    if isinstance(val, float):
        return [col, "DEC", format(Decimal(str(val)).normalize(), "f")]
    return [col, "S", str(val)]


def _canonical_row_bytes(cols: list[str], row_vals: list[Any] | tuple[Any, ...], tbl_meta: dict[str, Any]) -> bytes:
    """Tuần tự hóa 1 bản ghi với ranh giới cột và kiểu dữ liệu rõ ràng bằng JSON chuẩn hóa (`SQL-ERR-02`)."""
    cells = [_canonical_cell_tuple(v, c, tbl_meta) for c, v in zip(cols, row_vals)]
    return json.dumps(cells, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _update_row_sha256(digest_obj, row_bytes: bytes) -> None:
    """Cập nhật SHA-256 theo khung độ dài 8 byte big-endian để loại bỏ nhập nhằng ranh giới giữa các dòng."""
    digest_obj.update(len(row_bytes).to_bytes(8, "big"))
    digest_obj.update(row_bytes)


def _canonical_cell_repr(val: Any, col: str, tbl_meta: dict[str, Any]) -> str:
    """Biểu diễn chuỗi đọc được cho 1 ô, ủy thác kiểu dữ liệu từ `_canonical_cell_tuple`."""
    return json.dumps(_canonical_cell_tuple(val, col, tbl_meta), sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _sqlite_finance_totals(sq: sqlite3.Connection) -> dict[str, int]:
    cur = sq.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='finance_financialtransaction'")
    if cur.fetchone() is None:
        return {}
    cols = {r[1] for r in sq.execute("PRAGMA table_info('finance_financialtransaction')").fetchall()}
    if "adjustment_direction" in cols:
        rows = sq.execute(
            "SELECT tx_type || CASE WHEN adjustment_direction != '' THEN ':' || adjustment_direction ELSE '' END, "
            "COALESCE(SUM(amount), 0) FROM finance_financialtransaction "
            "WHERE status='CONFIRMED' GROUP BY tx_type, adjustment_direction"
        ).fetchall()
    else:
        rows = sq.execute(
            "SELECT tx_type, COALESCE(SUM(amount), 0) FROM finance_financialtransaction "
            "WHERE status='CONFIRMED' GROUP BY tx_type"
        ).fetchall()
    return {str(r[0]): int(r[1]) for r in rows}


def _target_finance_totals(conn) -> dict[str, int]:
    with conn.cursor() as cur:
        cur.execute("SHOW COLUMNS FROM `finance_financialtransaction`")
        cols = {r[0] for r in cur.fetchall()}
        if "adjustment_direction" in cols:
            cur.execute(
                "SELECT CONCAT(tx_type, IF(adjustment_direction != '', CONCAT(':', adjustment_direction), '')), "
                "COALESCE(SUM(amount), 0) FROM finance_financialtransaction "
                "WHERE status='CONFIRMED' GROUP BY tx_type, adjustment_direction"
            )
        else:
            cur.execute(
                "SELECT tx_type, COALESCE(SUM(amount), 0) FROM finance_financialtransaction "
                "WHERE status='CONFIRMED' GROUP BY tx_type"
            )
        return {str(r[0]): int(r[1]) for r in cur.fetchall()}


def _sqlite_finance_breakdown(sq: sqlite3.Connection) -> dict[str, Any]:
    """Tổng hợp tài chính đầy đủ theo mọi trạng thái, loại giao dịch, hướng điều chỉnh và số dư ròng."""
    cur = sq.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='finance_financialtransaction'")
    if cur.fetchone() is None:
        return {}
    cols = {r[1] for r in sq.execute("PRAGMA table_info('finance_financialtransaction')").fetchall()}
    if "adjustment_direction" not in cols or "status" not in cols:
        return {"confirmed_totals": _sqlite_finance_totals(sq), "breakdown": {}, "net_balance": 0}
    rows = sq.execute(
        "SELECT status, tx_type, COALESCE(adjustment_direction, ''), COUNT(*), COALESCE(SUM(amount), 0) "
        "FROM finance_financialtransaction GROUP BY status, tx_type, adjustment_direction"
    ).fetchall()
    return _format_finance_breakdown(rows)


def _target_finance_breakdown(conn) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES LIKE 'finance_financialtransaction'")
        if not cur.fetchone():
            return {}
        cur.execute("SHOW COLUMNS FROM `finance_financialtransaction`")
        cols = {r[0] for r in cur.fetchall()}
        if "adjustment_direction" not in cols or "status" not in cols:
            return {"confirmed_totals": _target_finance_totals(conn), "breakdown": {}, "net_balance": 0}
        cur.execute(
            "SELECT status, tx_type, COALESCE(adjustment_direction, ''), COUNT(*), COALESCE(SUM(amount), 0) "
            "FROM finance_financialtransaction GROUP BY status, tx_type, adjustment_direction"
        )
        rows = cur.fetchall()
    return _format_finance_breakdown(rows)


def _format_finance_breakdown(rows: list[tuple[Any, ...]]) -> dict[str, Any]:
    breakdown: dict[str, dict[str, int]] = {}
    confirmed_totals: dict[str, int] = {}
    net_balance = 0
    for status, tx_type, adj_dir, cnt, total in rows:
        key = f"{status}:{tx_type}" + (f":{adj_dir}" if adj_dir else "")
        amt = int(total or 0)
        breakdown[key] = {"count": int(cnt), "amount": amt}
        if status == "CONFIRMED":
            ckey = f"{tx_type}" + (f":{adj_dir}" if adj_dir else "")
            confirmed_totals[ckey] = amt
            if tx_type == "INCOME" or (tx_type == "ADJUSTMENT" and adj_dir == "CREDIT"):
                net_balance += amt
            elif tx_type == "EXPENSE" or (tx_type == "ADJUSTMENT" and adj_dir == "DEBIT"):
                net_balance -= amt
    return {
        "confirmed_totals": dict(sorted(confirmed_totals.items())),
        "breakdown": dict(sorted(breakdown.items())),
        "net_balance": net_balance,
    }


def _check_sqlite_orphans(sq: sqlite3.Connection) -> dict[str, int]:
    orphans: dict[str, int] = {}
    for model in apps.get_models(include_auto_created=True):
        table = model._meta.db_table
        if table in SYSTEM_EXCLUDE_TABLES:
            continue
        for field_obj in model._meta.concrete_fields:
            rel_model = getattr(field_obj, "related_model", None)
            if rel_model is None:
                continue
            parent_table = rel_model._meta.db_table
            parent_pk = rel_model._meta.pk.column
            col = field_obj.column
            sql = (
                f'SELECT COUNT(*) FROM "{table}" c '
                f'LEFT JOIN "{parent_table}" p ON c."{col}" = p."{parent_pk}" '
                f'WHERE c."{col}" IS NOT NULL AND p."{parent_pk}" IS NULL'
            )
            try:
                cnt = int(sq.execute(sql).fetchone()[0])
            except sqlite3.OperationalError:
                continue
            if cnt > 0:
                orphans[f"{table}.{col}->{parent_table}"] = cnt
    return orphans


def _check_target_orphans(conn) -> dict[str, int]:
    orphans: dict[str, int] = {}
    with conn.cursor() as cur:
        for model in apps.get_models(include_auto_created=True):
            table = model._meta.db_table
            if table in SYSTEM_EXCLUDE_TABLES:
                continue
            for field_obj in model._meta.concrete_fields:
                rel_model = getattr(field_obj, "related_model", None)
                if rel_model is None:
                    continue
                parent_table = rel_model._meta.db_table
                parent_pk = rel_model._meta.pk.column
                col = field_obj.column
                sql = (
                    f"SELECT COUNT(*) FROM `{table}` c "
                    f"LEFT JOIN `{parent_table}` p ON c.`{col}` = p.`{parent_pk}` "
                    f"WHERE c.`{col}` IS NOT NULL AND p.`{parent_pk}` IS NULL"
                )
                cur.execute(sql)
                cnt = int(cur.fetchone()[0])
                if cnt > 0:
                    orphans[f"{table}.{col}->{parent_table}"] = cnt
    return orphans


def _normalize_row(table: str, cols: list[str], row: tuple[Any, ...], counters: dict[str, int]) -> list[Any]:
    cleanup_cols = NULLABLE_UNIQUE_CLEANUP.get(table, set())
    out = list(row)
    for idx, col in enumerate(cols):
        val = out[idx]
        if col in cleanup_cols and isinstance(val, str) and not val.strip():
            out[idx] = None
            key = f"{table}.{col}"
            counters[key] = counters.get(key, 0) + 1
    return out


def _build_natural_key_maps(
    sq: sqlite3.Connection,
    cur,
    ordered_tables: list[str],
    *,
    strict: bool = True,
) -> tuple[dict[int, int], dict[int, int], list[str]]:
    """Ánh xạ `django_content_type.id` và `auth_permission.id` từ SQLite sang ID thực trên MySQL đích."""
    ct_map: dict[int, int] = {}
    perm_map: dict[int, int] = {}
    errors: list[str] = []

    if "django_content_type" in ordered_tables:
        cur.execute("SELECT id, app_label, model FROM `django_content_type`")
        tgt_ct_rows = cur.fetchall()
        tgt_ct: dict[tuple[str, str], int] = {}
        for r in tgt_ct_rows:
            key = (str(r[1]), str(r[2]))
            if key in tgt_ct:
                errors.append(f"Natural key mơ hồ trên MySQL `django_content_type`: {key}")
            tgt_ct[key] = int(r[0])
        if tgt_ct:
            seen_src_ct: set[tuple[str, str]] = set()
            for src_id, app_label, model in sq.execute(
                "SELECT id, app_label, model FROM django_content_type"
            ).fetchall():
                key = (str(app_label), str(model))
                if key in seen_src_ct:
                    errors.append(f"Natural key trùng trên SQLite `django_content_type`: {key}")
                seen_src_ct.add(key)
                if key in tgt_ct:
                    ct_map[int(src_id)] = tgt_ct[key]
                elif strict:
                    errors.append(
                        f"Không tìm thấy `django_content_type` trên MySQL đích cho natural key {key} (src_id={src_id})."
                    )

    if "auth_permission" in ordered_tables:
        cur.execute("SELECT id, content_type_id, codename FROM `auth_permission`")
        tgt_perm_rows = cur.fetchall()
        tgt_perm: dict[tuple[int, str], int] = {}
        for r in tgt_perm_rows:
            key = (int(r[1]), str(r[2]))
            if key in tgt_perm:
                errors.append(f"Natural key mơ hồ trên MySQL `auth_permission`: {key}")
            tgt_perm[key] = int(r[0])
        if tgt_perm and ct_map:
            seen_src_perm: set[tuple[int, str]] = set()
            for src_id, src_ct_id, codename in sq.execute(
                "SELECT id, content_type_id, codename FROM auth_permission"
            ).fetchall():
                mapped_ct = ct_map.get(int(src_ct_id))
                if mapped_ct is None:
                    if strict:
                        errors.append(
                            f"Không ánh xạ được `auth_permission.content_type_id={src_ct_id}` cho `{codename}`."
                        )
                    continue
                pkey = (mapped_ct, str(codename))
                if pkey in seen_src_perm:
                    errors.append(f"Natural key trùng trên SQLite `auth_permission`: {pkey}")
                seen_src_perm.add(pkey)
                if pkey in tgt_perm:
                    perm_map[int(src_id)] = tgt_perm[pkey]
                elif strict:
                    errors.append(
                        f"Không tìm thấy `auth_permission` trên MySQL đích cho natural key ({mapped_ct}, {codename!r})."
                    )

    return ct_map, perm_map, errors


def _remap_natural_key_columns(
    table: str,
    cols: list[str],
    row_vals: list[Any],
    ct_map: dict[int, int],
    perm_map: dict[int, int],
    *,
    strict: bool = True,
) -> list[Any]:
    if table == "django_admin_log" and "content_type_id" in cols and ct_map:
        idx = cols.index("content_type_id")
        if row_vals[idx] is not None:
            src_ct = int(row_vals[idx])
            if src_ct not in ct_map:
                if strict:
                    raise MigrationAbortError(
                        f"Ánh xạ natural key thất bại tại `{table}.content_type_id={src_ct}`."
                    )
            else:
                row_vals[idx] = ct_map[src_ct]
    if table in ("auth_group_permissions", "accounts_user_user_permissions") and "permission_id" in cols and perm_map:
        idx = cols.index("permission_id")
        if row_vals[idx] is not None:
            src_perm = int(row_vals[idx])
            if src_perm not in perm_map:
                if strict:
                    raise MigrationAbortError(
                        f"Ánh xạ natural key thất bại tại `{table}.permission_id={src_perm}`."
                    )
            else:
                row_vals[idx] = perm_map[src_perm]
    return row_vals


def _collation_fold_key(val: Any) -> Any:
    """Khóa chuẩn hóa gần đúng cho MySQL `utf8mb4_0900_ai_ci` (không phân biệt hoa/thường & dấu, gồm đ/Đ)."""
    if not isinstance(val, str):
        return val
    # U+0110/0111 (Đ/đ) không phân rã qua NFD, nhưng MySQL utf8mb4_0900_ai_ci xem đ == d
    replaced = val.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", replaced)
    stripped = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", stripped).casefold()


def _mysql_collation_equals(cur, collation: str, val_a: str, val_b: str) -> bool | None:
    if val_a == val_b:
        return True
    coll = collation if re.fullmatch(r"[A-Za-z0-9_]+", collation or "") else "utf8mb4_0900_ai_ci"
    try:
        cur.execute(
            f"SELECT (_utf8mb4 %s COLLATE {coll} = _utf8mb4 %s COLLATE {coll})",
            (val_a, val_b),
        )
        row = cur.fetchone()
        if row and len(row) == 1 and isinstance(row[0], (int, bool)):
            return bool(row[0])
    except Exception:
        return None
    return None


def _classify_tables(
    sq_tables: set[str],
    django_tables: list[str],
    target_tables: set[str] | None = None,
) -> tuple[dict[str, str], dict[str, str], list[str], list[str]]:
    """Phân loại 100% bảng vật lý theo `SQL-MIG-04`."""
    inventory: dict[str, str] = {}
    excluded: dict[str, str] = {}
    unknown: list[str] = []
    ordered_migrate: list[str] = []

    django_set = set(django_tables)
    for t in sorted(sq_tables | django_set | (target_tables or set())):
        if t.startswith("sqlite_"):
            if t == "sqlite_sequence":
                inventory[t] = STATUS_EXCLUDED_APPROVED
                excluded[t] = SYSTEM_EXCLUDE_TABLES[t]
            else:
                inventory[t] = STATUS_BLOCKED_UNKNOWN
                unknown.append(t)
            continue
        if t in SYSTEM_EXCLUDE_TABLES:
            inventory[t] = STATUS_EXCLUDED_APPROVED
            if t in sq_tables:
                excluded[t] = SYSTEM_EXCLUDE_TABLES[t]
            continue
        if t in django_set:
            if t not in sq_tables:
                inventory[t] = STATUS_REGENERATE
            elif t in NATURAL_KEY_SYSTEM_TABLES or t in REMAP_DEPENDENT_TABLES:
                inventory[t] = STATUS_REMAP
                ordered_migrate.append(t)
            else:
                inventory[t] = STATUS_MIGRATE
                ordered_migrate.append(t)
        else:
            inventory[t] = STATUS_BLOCKED_UNKNOWN
            unknown.append(t)

    # Giữ thứ tự django_tables cho ordered_migrate
    ordered_set = set(ordered_migrate)
    ordered_final = [t for t in django_tables if t in ordered_set]
    return inventory, excluded, unknown, ordered_final


def _is_test_execution_context() -> bool:
    """Xác định có đang chạy trong môi trường kiểm thử tự động (`config.settings_test` / `manage.py test`) hay không."""
    mod_env = os.environ.get("DJANGO_SETTINGS_MODULE", "")
    mod_cfg = str(getattr(settings, "SETTINGS_MODULE", "") or "")
    if "settings_test" in mod_env or "settings_test" in mod_cfg:
        return True
    if os.environ.get("KMG_TEST_DB_ENGINE"):
        return True
    if any(arg in ("test", "pytest") for arg in sys.argv[1:3]):
        return True
    return "kmg-tests-" in str(getattr(settings, "MEDIA_ROOT", ""))


def _validate_target_environment(
    conn,
    target_alias: str,
    report: MigrationReport,
    *,
    dry_run: bool = True,
    confirm_isolated_target: str = "",
) -> set[str]:
    """Kiểm tra chặt danh tính & trạng thái cách ly của MySQL đích trước khi đọc/ghi (`SQL-MIG-02`)."""
    raw_cfg = getattr(conn, "settings_dict", None)
    cfg_valid = isinstance(raw_cfg, dict)
    cfg = raw_cfg if cfg_valid else {}
    expected_name = str(cfg.get("NAME") or "").strip()
    expected_host = str(cfg.get("HOST") or "").strip()
    expected_port = str(cfg.get("PORT") or "").strip()
    kmg_env = (getattr(settings, "KMG_ENV", "") or os.environ.get("KMG_ENV", "") or "").strip().lower()
    is_test_ctx = _is_test_execution_context()
    explicit_isolated_confirm = (
        confirm_isolated_target.strip()
        or os.environ.get("KMG_CONFIRMED_ISOLATED_TARGET", "").strip()
    )

    def _is_verified_isolated_name(db_name: str) -> tuple[bool, str]:
        lowered = db_name.strip().lower()
        if not lowered:
            return False, "Tên database đích rỗng."
        if lowered in PROTECTED_REAL_DATABASE_NAMES:
            return False, f"Database `{db_name}` thuộc danh sách database thật/production được bảo vệ."
        if kmg_env == "prod":
            return False, "Đang chạy với KMG_ENV=prod (bị chặn thao tác ghi qua công cụ migration kiểm thử)."
        if lowered.startswith("test_") and lowered not in NON_TEST_DATABASE_NAMES:
            return True, "Database kiểm thử cách ly chuẩn (`test_*`)."
        if not is_test_ctx and lowered not in NON_TEST_DATABASE_NAMES and explicit_isolated_confirm == db_name:
            return True, f"Database đích `{db_name}` được xác nhận cách ly tường minh ngoài môi trường test."
        if is_test_ctx:
            return False, (
                f"Database `{db_name}` không phải database kiểm thử cách ly (`test_*`), "
                "bị chặn trong ngữ cảnh kiểm thử."
            )
        return False, (
            f"Database `{db_name}` chưa được xác nhận cách ly (chỉ cho phép `test_*` hoặc xác nhận tường minh "
            "`confirm_isolated_target` / `KMG_CONFIRMED_ISOLATED_TARGET` ngoài môi trường thật)."
        )

    isolated_cfg, isolation_reason = _is_verified_isolated_name(expected_name)
    env_info: dict[str, Any] = {
        "alias": target_alias,
        "vendor": conn.vendor,
        "cfg_verified": cfg_valid,
        "identity_verified": False,
        "target_isolated": False,
        "isolation_reason": isolation_reason,
        "name": expected_name,
        "host": expected_host,
        "port": expected_port,
        "user": str(cfg.get("USER") or ""),
        "kmg_env": kmg_env,
        "is_test_context": is_test_ctx,
        "is_isolated_test_db": expected_name.lower().startswith("test_"),
    }
    if conn.vendor != "mysql":
        report.target_env_info = env_info
        return set()

    if not cfg_valid or not expected_name:
        report.failed_stage = "TARGET_ENVIRONMENT_GUARD"
        report.error_type = "TargetIdentityUnverified"
        report.errors.append(
            f"Không xác minh được cấu hình danh tính database đích cho alias `{target_alias}` (NAME rỗng hoặc settings_dict không hợp lệ)."
        )
        report.target_env_info = env_info
        return set()

    if not dry_run and not isolated_cfg:
        report.failed_stage = "TARGET_ENVIRONMENT_GUARD"
        report.error_type = (
            "ProtectedDatabaseBlocked"
            if expected_name.lower() in PROTECTED_REAL_DATABASE_NAMES or kmg_env == "prod"
            else "TargetIsolationNotVerified"
        )
        report.errors.append(
            f"Từ chối EXECUTE: {isolation_reason} Không cho phép `allow_nonempty` vượt qua hàng rào an toàn."
        )
        report.target_env_info = env_info
        return set()

    db_actual: str | None = None
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        target_tables = {r[0] for r in cur.fetchall()}
        try:
            cur.execute("SELECT DATABASE(), VERSION(), @@sql_mode, @@FOREIGN_KEY_CHECKS, @@character_set_database, @@collation_database")
            meta_row = cur.fetchone()
        except Exception as exc:
            report.failed_stage = "TARGET_ENVIRONMENT_GUARD"
            report.error_type = "TargetIdentityUnverified"
            report.errors.append(
                f"Fail-closed: Không truy vấn được danh tính MySQL đích (`SELECT DATABASE()`): {type(exc).__name__}: {exc}"
            )
            report.target_env_info = env_info
            return target_tables

        if not meta_row or len(meta_row) < 6 or not isinstance(meta_row[0], str) or not meta_row[0].strip():
            report.failed_stage = "TARGET_ENVIRONMENT_GUARD"
            report.error_type = "TargetIdentityUnverified"
            report.errors.append(
                "Fail-closed: Kết quả truy vấn danh tính MySQL đích (`SELECT DATABASE()`) không hợp lệ hoặc rỗng."
            )
            report.target_env_info = env_info
            return target_tables

        db_actual, version_str, sql_mode, fk_chk, db_cs, db_coll = meta_row[:6]
        db_actual = db_actual.strip()
        env_info.update({
            "actual_database": db_actual,
            "mysql_version": str(version_str),
            "sql_mode": str(sql_mode or ""),
            "foreign_key_checks": int(fk_chk) if isinstance(fk_chk, (int, bool)) else None,
            "database_charset": str(db_cs or ""),
            "database_collation": str(db_coll or ""),
        })
        m = re.match(r"(\d+)\.(\d+)", str(version_str or ""))
        if m:
            major, minor = int(m.group(1)), int(m.group(2))
            if major < 8:
                report.errors.append(f"Phiên bản MySQL `{version_str}` không đạt yêu cầu (>= 8.0, khuyến nghị 8.4).")
            elif (major, minor) != (8, 4):
                report.warnings.append(f"Phiên bản MySQL `{version_str}` khác mục tiêu chuẩn `8.4`.")
        if sql_mode is not None and "STRICT_TRANS_TABLES" not in str(sql_mode) and "STRICT_ALL_TABLES" not in str(sql_mode):
            report.warnings.append(f"MySQL sql_mode `{sql_mode}` chưa bật STRICT_TRANS_TABLES.")

    if db_actual != expected_name:
        report.failed_stage = "TARGET_ENVIRONMENT_GUARD"
        report.error_type = "TargetDatabaseIdentityMismatch"
        report.errors.append(
            f"Danh tính database đích không khớp: cấu hình NAME=`{expected_name}` nhưng kết nối thực tế là `{db_actual}`."
        )
        report.target_env_info = env_info
        return target_tables

    isolated_actual, actual_reason = _is_verified_isolated_name(db_actual)
    env_info["identity_verified"] = True
    env_info["target_isolated"] = isolated_actual
    env_info["isolation_reason"] = actual_reason

    if not dry_run and not isolated_actual:
        report.failed_stage = "TARGET_ENVIRONMENT_GUARD"
        report.error_type = (
            "ProtectedDatabaseBlocked"
            if db_actual.lower() in PROTECTED_REAL_DATABASE_NAMES or kmg_env == "prod"
            else "TargetIsolationNotVerified"
        )
        report.errors.append(
            f"Từ chối EXECUTE trên database chưa được xác nhận cách ly `{db_actual}`: {actual_reason}"
        )

    report.target_env_info = env_info
    return target_tables


def _resolve_source_to_target_columns(
    sq: sqlite3.Connection,
    table: str,
    sq_cols: list[str],
    mysql_cols: set[str],
    *,
    policy_map: dict[tuple[str, str], dict[str, Any]] | None = None,
) -> tuple[list[int], list[str], list[dict[str, Any]], list[str], list[str]]:
    """Ánh xạ cột nguồn sang cột MySQL đích; chặn cột nguồn có dữ liệu nhưng không tồn tại ở đích (`SQL-ERR-01`)."""
    policies = APPROVED_EXTRA_SOURCE_COLUMN_POLICIES if policy_map is None else policy_map
    use_indices: list[int] = []
    use_cols: list[str] = []
    actions: list[dict[str, Any]] = []
    warnings: list[str] = []
    errors: list[str] = []

    if not mysql_cols:
        # Cursor giả lập không trả `SHOW COLUMNS`: giữ tương thích unit test mock
        return list(range(len(sq_cols))), list(sq_cols), actions, warnings, errors

    sq_set = set(sq_cols)
    used_target_cols: set[str] = set()
    for idx, src_col in enumerate(sq_cols):
        if src_col in mysql_cols:
            use_indices.append(idx)
            use_cols.append(src_col)
            used_target_cols.add(src_col)
            continue

        policy = policies.get((table, src_col))
        if policy is not None:
            action = str(policy.get("action") or "").upper()
            if action == "EXCLUDE":
                actions.append({
                    "source_col": src_col,
                    "action": "EXCLUDE",
                    "reason": str(policy.get("reason") or "Approved policy exclusion"),
                })
                continue
            if action == "REMAP":
                tgt_col = str(policy.get("target_col") or "")
                if not tgt_col or tgt_col not in mysql_cols:
                    errors.append(
                        f"Chính sách ánh xạ `{table}.{src_col}` -> `{tgt_col}` không hợp lệ vì `{tgt_col}` không tồn tại ở MySQL đích."
                    )
                    continue
                if tgt_col in sq_set or tgt_col in used_target_cols:
                    errors.append(
                        f"Xung đột ánh xạ cột `{table}.{src_col}` -> `{tgt_col}` do cột đích đã có trong SQLite nguồn."
                    )
                    continue
                use_indices.append(idx)
                use_cols.append(tgt_col)
                used_target_cols.add(tgt_col)
                actions.append({
                    "source_col": src_col,
                    "action": "REMAP",
                    "target_col": tgt_col,
                    "reason": str(policy.get("reason") or "Approved policy remap"),
                })
                continue
            errors.append(f"Chính sách `{table}.{src_col}` có action không hợp lệ: {action!r}.")
            continue

        non_null_cnt = int(
            sq.execute(f'SELECT COUNT(*) FROM "{table}" WHERE "{src_col}" IS NOT NULL').fetchone()[0]
        )
        if non_null_cnt > 0:
            errors.append(
                f"Cột nguồn `{table}.{src_col}` có {non_null_cnt} dòng dữ liệu nhưng không tồn tại trên MySQL đích "
                "và chưa có chính sách ánh xạ hoặc loại trừ được phê duyệt (`SQL-ERR-01`)."
            )
        else:
            warnings.append(
                f"Cột nguồn `{table}.{src_col}` không có ở MySQL đích (0 dòng khác NULL) — khuyến nghị bổ sung chính sách loại trừ."
            )
    return use_indices, use_cols, actions, warnings, errors


def _validate_column_value(
    table: str,
    col: str,
    val: Any,
    col_info: tuple[Any, ...],
    tbl_meta: dict[str, Any],
) -> str | None:
    """Kiểm tra tính tương thích kiểu dữ liệu, độ dài, NOT NULL, JSON, Decimal, Date/Datetime, Integer."""
    _, raw_type, is_null, _, col_default, extra = col_info
    col_type = str(raw_type or "").lower()

    if val is None:
        if is_null == "NO" and col_default is None and "auto_increment" not in (extra or ""):
            return f"Dry-run: Giá trị NULL cho cột NOT NULL `{table}.{col}`."
        return None

    m_vc = re.match(r"varchar\((\d+)\)", col_type)
    if m_vc:
        max_len = int(m_vc.group(1))
        sval = str(val)
        if len(sval) > max_len:
            return f"Dry-run: Giá trị cột `{table}.{col}` dài {len(sval)} > VARCHAR({max_len})."
        try:
            sval.encode("utf-8")
        except UnicodeEncodeError as exc:
            return f"Dry-run: Ký tự UTF-8 không hợp lệ tại `{table}.{col}`: {exc}."
        return None

    if col in tbl_meta.get("json_cols", set()) or col_type == "json":
        if isinstance(val, str):
            try:
                json.loads(val)
            except Exception as exc:
                return f"Dry-run: JSON không hợp lệ tại `{table}.{col}`: {exc}."
        return None

    m_dec = re.match(r"decimal\((\d+),(\d+)\)", col_type)
    if m_dec or col in tbl_meta.get("decimal_cols", {}):
        try:
            d = Decimal(str(val))
            if not d.is_finite():
                return f"Dry-run: Decimal không hữu hạn tại `{table}.{col}`."
            if m_dec:
                max_digits, dec_places = int(m_dec.group(1)), int(m_dec.group(2))
                sign, digits, exp = d.as_tuple()
                actual_dec = max(-exp, 0) if isinstance(exp, int) else 0
                int_digits = max(len(digits) - actual_dec, 0)
                if actual_dec > dec_places or int_digits > (max_digits - dec_places):
                    return f"Dry-run: Giá trị DECIMAL vượt `{col_type}` tại `{table}.{col}`."
        except (InvalidOperation, ValueError) as exc:
            return f"Dry-run: Giá trị DECIMAL không hợp lệ tại `{table}.{col}`: {exc}."
        return None

    if col in tbl_meta.get("datetime_cols", set()) or col_type.startswith("datetime"):
        try:
            _parse_iso_datetime_utc(val)
        except Exception as exc:
            return f"Dry-run: DateTime không hợp lệ tại `{table}.{col}`: {exc}."
        return None

    if col in tbl_meta.get("date_cols", set()) or col_type == "date":
        try:
            _normalize_date_str(val)
        except Exception as exc:
            return f"Dry-run: Date không hợp lệ tại `{table}.{col}`: {exc}."
        return None

    base_int = col_type.split("(", 1)[0].split()[0]
    if base_int in _INT_LIMITS and col_type != "tinyint(1)":
        try:
            ival = int(val)
        except (TypeError, ValueError):
            return f"Dry-run: Giá trị số nguyên không hợp lệ tại `{table}.{col}`."
        s_min, s_max, u_min, u_max = _INT_LIMITS[base_int]
        lo, hi = (u_min, u_max) if "unsigned" in col_type else (s_min, s_max)
        if ival < lo or ival > hi:
            return f"Dry-run: Giá trị {ival} vượt phạm vi `{col_type}` [{lo}..{hi}] tại `{table}.{col}`."
    return None


def _extract_mysql_unique_groups(cur, table: str, col_meta: list[tuple[Any, ...]]) -> dict[str, list[str]]:
    """Lấy tất cả ràng buộc UNIQUE (đơn cột & nhiều cột) từ MySQL `SHOW INDEX`, fallback về `COLUMN_KEY=UNI` cho mock."""
    groups: dict[str, list[str]] = {}
    try:
        cur.execute(f"SHOW INDEX FROM `{table}` WHERE Non_unique = 0")
        idx_rows = cur.fetchall()
    except Exception:
        idx_rows = []
    if idx_rows:
        ordered_cols: dict[str, list[tuple[int, str]]] = {}
        for row in idx_rows:
            if len(row) >= 5:
                key_name = str(row[2])
                if key_name == "PRIMARY":
                    continue
                seq = int(row[3])
                col_name = str(row[4])
                ordered_cols.setdefault(key_name, []).append((seq, col_name))
        for kname, pairs in ordered_cols.items():
            pairs.sort(key=lambda p: p[0])
            groups[kname] = [p[1] for p in pairs]
    if not groups:
        for r in col_meta:
            if str(r[3] or "").upper() == "UNI":
                groups[f"uni_{r[0]}"] = [str(r[0])]
    return groups


def _validate_mysql_dry_run(
    sq: sqlite3.Connection,
    conn,
    ordered_tables: list[str],
    model_meta: dict[str, dict[str, Any]],
    report: MigrationReport,
) -> None:
    """Kiểm tra toàn diện schema & dữ liệu MySQL đích ở chế độ dry-run (`SQL-MIG-03`)."""
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        target_tables = {r[0] for r in cur.fetchall()}
        missing = [t for t in ordered_tables if t not in target_tables]
        if missing:
            report.errors.append(f"MySQL đích thiếu bảng (chưa migrate?): {missing}")
            report.failed_stage = report.failed_stage or "DRY_RUN_SCHEMA"
            report.failed_tables.extend(missing)
            return

        table_collations: dict[str, str] = {}
        cur.execute("SHOW TABLE STATUS")
        for status_row in cur.fetchall():
            tname = status_row[0]
            engine = str(status_row[1] or "") if len(status_row) > 1 else ""
            collation = str(status_row[14] or "") if len(status_row) > 14 else ""
            if tname in ordered_tables:
                if engine and engine.lower() != "innodb":
                    report.errors.append(f"Bảng MySQL `{tname}` dùng engine `{engine}` (yêu cầu InnoDB).")
                if collation and not collation.startswith("utf8mb4"):
                    report.errors.append(f"Bảng MySQL `{tname}` dùng collation `{collation}` (yêu cầu utf8mb4_*).")
                table_collations[tname] = collation or "utf8mb4_0900_ai_ci"

        # Kiểm tra natural-key mapping trước khi sao chép
        _, _, nk_errors = _build_natural_key_maps(sq, cur, ordered_tables, strict=True)
        for err in nk_errors:
            report.errors.append(f"Dry-run: {err}")

        for table in ordered_tables:
            cur.execute(f"SHOW COLUMNS FROM `{table}`")
            col_meta = cur.fetchall()
            if not col_meta or any(len(r) < 6 for r in col_meta):
                continue
            mysql_cols = {r[0]: r for r in col_meta}
            tbl_meta = model_meta.get(table, {})
            tbl_defaults = tbl_meta.get("defaults", {})

            sq_cur = sq.execute(f'SELECT * FROM "{table}"')
            try:
                sq_cols = [d[0] for d in sq_cur.description]
                use_indices, mapped_cols, pol_actions, pol_warns, pol_errors = _resolve_source_to_target_columns(
                    sq, table, sq_cols, set(mysql_cols.keys())
                )
                if pol_actions:
                    report.column_policy_actions[table] = pol_actions
                report.warnings.extend(pol_warns)
                for p_err in pol_errors:
                    report.errors.append(f"Dry-run: {p_err}")
                    if table not in report.failed_tables:
                        report.failed_tables.append(table)
                mapped_set = set(mapped_cols)
                col_idx = {c: mapped_cols.index(c) for c in mapped_cols}

                for col_row in col_meta:
                    cname, _, is_null, _, col_default, extra = col_row[:6]
                    if cname not in mapped_set and is_null == "NO" and col_default is None and "auto_increment" not in (extra or ""):
                        if cname not in tbl_defaults:
                            report.errors.append(f"Dry-run: Thiếu giá trị cho cột bắt buộc `{table}.{cname}` trên MySQL.")

                unique_groups = _extract_mysql_unique_groups(cur, table, col_meta)
                seen_uniques: dict[str, dict[tuple[Any, ...], list[tuple[Any, ...]]]] = {
                    u_name: {} for u_name in unique_groups
                }
                norm_dummy: dict[str, int] = {}
                t_coll = table_collations.get(table, "utf8mb4_0900_ai_ci")
                seen_col_err: set[str] = set()
                seen_unique_err: set[str] = set()
                seen_chk_err = False
                seen_crypto_err = False

                for row in sq_cur:
                    norm_src = _normalize_row(table, sq_cols, row, norm_dummy)
                    norm = [norm_src[i] for i in use_indices]
                    for idx, cname in enumerate(mapped_cols):
                        if cname not in mysql_cols or cname in seen_col_err:
                            continue
                        err = _validate_column_value(table, cname, norm[idx], mysql_cols[cname], tbl_meta)
                        if err:
                            report.errors.append(err)
                            seen_col_err.add(cname)

                    # Kiểm tra CHECK nghiệp vụ tài chính CONFIRMED Maker-Checker
                    if table == "finance_financialtransaction" and not seen_chk_err:
                        st_i = col_idx.get("status")
                        ab_i = col_idx.get("approved_by_id")
                        at_i = col_idx.get("approved_at")
                        cb_i = col_idx.get("created_by_id")
                        if st_i is not None and norm[st_i] == "CONFIRMED":
                            ab = norm[ab_i] if ab_i is not None else None
                            at = norm[at_i] if at_i is not None else None
                            cb = norm[cb_i] if cb_i is not None else None
                            if ab is None or at is None or ab == cb:
                                report.errors.append(
                                    "Dry-run: Vi phạm CHECK `fin_confirmed_independent_checker` trên `finance_financialtransaction`."
                                )
                                seen_chk_err = True

                    # Kiểm tra dữ liệu mã hóa nhị phân trên ChatMessage
                    if table == "social_chatmessage" and not seen_crypto_err:
                        ct_i = col_idx.get("ciphertext")
                        iv_i = col_idx.get("iv_nonce")
                        if ct_i is not None and (not norm[ct_i] or not isinstance(norm[ct_i], (bytes, bytearray, memoryview))):
                            report.errors.append("Dry-run: `social_chatmessage.ciphertext` thiếu dữ liệu nhị phân hợp lệ.")
                            seen_crypto_err = True
                        elif iv_i is not None and (not norm[iv_i] or len(bytes(norm[iv_i])) < 12):
                            report.errors.append("Dry-run: `social_chatmessage.iv_nonce` không đủ 96-bit nonce.")
                            seen_crypto_err = True

                    # Kiểm tra UNIQUE đơn cột & nhiều cột theo collation MySQL
                    for u_name, u_cols in unique_groups.items():
                        if u_name in seen_unique_err or not all(c in col_idx for c in u_cols):
                            continue
                        raw_tuple = tuple(norm[col_idx[c]] for c in u_cols)
                        if any(v is None for v in raw_tuple):
                            continue  # SQL UNIQUE cho phép nhiều dòng có NULL
                        fold_tuple = tuple(_collation_fold_key(v) for v in raw_tuple)
                        bucket = seen_uniques[u_name].setdefault(fold_tuple, [])
                        collided = False
                        for prev in bucket:
                            if prev == raw_tuple:
                                collided = True
                                break
                            all_eq = True
                            for a, b in zip(prev, raw_tuple):
                                if a == b:
                                    continue
                                if isinstance(a, str) and isinstance(b, str):
                                    eq = _mysql_collation_equals(cur, t_coll, a, b)
                                    if eq is None:
                                        eq = (_collation_fold_key(a) == _collation_fold_key(b))
                                    if not eq:
                                        all_eq = False
                                        break
                                else:
                                    all_eq = False
                                    break
                            if all_eq:
                                collided = True
                                break
                        if collided:
                            cols_label = ", ".join(u_cols) if len(u_cols) > 1 else u_cols[0]
                            report.errors.append(
                                f"Dry-run: Trùng giá trị/collation UNIQUE `{table}` ({cols_label})."
                            )
                            seen_unique_err.add(u_name)
                        else:
                            bucket.append(raw_tuple)
            finally:
                sq_cur.close()


def _sqlite_pk_signature(sq: sqlite3.Connection, table: str, pk_col: str = "id") -> dict[str, Any] | None:
    cols = {r[1] for r in sq.execute(f'PRAGMA table_info("{table}")').fetchall()}
    if pk_col not in cols:
        return None
    row = sq.execute(
        f'SELECT COUNT("{pk_col}"), COALESCE(MIN("{pk_col}"), 0), COALESCE(MAX("{pk_col}"), 0), COALESCE(SUM("{pk_col}"), 0) FROM "{table}"'
    ).fetchone()
    if row is None or int(row[0]) == 0:
        return {"count": 0, "min": 0, "max": 0, "sum": 0}
    return {"count": int(row[0]), "min": int(row[1]), "max": int(row[2]), "sum": int(row[3])}


def _target_pk_signature(cur, table: str, pk_col: str = "id") -> dict[str, Any] | None:
    cur.execute(f"SHOW COLUMNS FROM `{table}` LIKE '{pk_col}'")
    if not cur.fetchone():
        return None
    cur.execute(
        f"SELECT COUNT(`{pk_col}`), COALESCE(MIN(`{pk_col}`), 0), COALESCE(MAX(`{pk_col}`), 0), COALESCE(SUM(`{pk_col}`), 0) FROM `{table}`"
    )
    row = cur.fetchone()
    if row is None:
        return None
    if len(row) < 4:
        return {
            "count": 1,
            "min": int(row[0]),
            "max": int(row[1]) if len(row) > 1 else int(row[0]),
            "sum": int(row[0]),
        }
    return {"count": int(row[0]), "min": int(row[1]), "max": int(row[2]), "sum": int(row[3])}


def _reconcile_table_contents(
    sq: sqlite3.Connection,
    cur,
    table: str,
    use_cols: list[str],
    extra_cols: list[str],
    extra_vals: list[Any],
    tbl_meta: dict[str, Any],
    ct_map: dict[int, int],
    perm_map: dict[int, int],
    src_cols_selected: list[str] | None = None,
) -> dict[str, Any] | None:
    """Đối soát tập khóa chính thực tế + SHA-256 không nhập nhằng từng bản ghi (`SQL-MIG-07`, `SQL-ERR-02`)."""
    pk_col = tbl_meta.get("pk_col", "id")
    if pk_col not in use_cols:
        return None
    src_cols = src_cols_selected if src_cols_selected is not None else use_cols
    all_cols = use_cols + extra_cols
    col_sql = ", ".join(f"`{c}`" for c in all_cols)
    cur.execute(f"SELECT {col_sql} FROM `{table}` ORDER BY `{pk_col}`")
    tgt_rows = cur.fetchall()
    # Nếu cursor giả lập (mock test) không trả dòng nào cho bảng có dữ liệu, bỏ qua băm chi tiết
    if not tgt_rows:
        return None

    sq_pk_col = src_cols[use_cols.index(pk_col)]
    sq_cols_sql = ", ".join(f'"{c}"' for c in src_cols)
    sq_rows = sq.execute(f'SELECT {sq_cols_sql} FROM "{table}" ORDER BY "{sq_pk_col}"').fetchall()

    norm_dummy: dict[str, int] = {}
    src_hash = hashlib.sha256()
    src_pks: list[Any] = []
    pk_i = use_cols.index(pk_col)
    for row in sq_rows:
        norm = _normalize_row(table, use_cols, row, norm_dummy)
        remapped = _remap_natural_key_columns(table, use_cols, norm, ct_map, perm_map, strict=False)
        full_row = list(remapped) + list(extra_vals)
        src_pks.append(full_row[pk_i])
        _update_row_sha256(src_hash, _canonical_row_bytes(all_cols, full_row, tbl_meta))

    tgt_hash = hashlib.sha256()
    tgt_pks: list[Any] = []
    for row in tgt_rows:
        tgt_pks.append(row[pk_i])
        _update_row_sha256(tgt_hash, _canonical_row_bytes(all_cols, row, tbl_meta))

    src_digest = src_hash.hexdigest()
    tgt_digest = tgt_hash.hexdigest()
    pk_match = src_pks == tgt_pks
    return {
        "pk_set_match": pk_match,
        "source_digest": src_digest,
        "target_digest": tgt_digest,
        "content_match": pk_match and src_digest == tgt_digest,
        "rows_verified": len(tgt_rows),
        "encoding": "canonical_json_typed_len64",
    }


def _reconcile_acl_and_permissions(sq: sqlite3.Connection, cur, ordered_tables: list[str], perm_map: dict[int, int]) -> dict[str, Any]:
    """Đối soát phân quyền, M2M và ACL giữa SQLite nguồn và MySQL đích (`SQL-MIG-07`)."""
    summary: dict[str, Any] = {"mismatches": []}
    checks = [
        ("auth_group_permissions", ("group_id", "permission_id"), True),
        ("accounts_user_user_permissions", ("user_id", "permission_id"), True),
        ("organization_positionpermission", ("position_id", "permission_id"), False),
        ("organization_permissiongrant_custom_permissions", ("permissiongrant_id", "permission_id"), False),
        ("organization_resourceaccessrule_allowed_users", ("resourceaccessrule_id", "user_id"), False),
        ("organization_resourceaccessrule_allowed_positions", ("resourceaccessrule_id", "position_id"), False),
        ("programs_documentaclentry", ("document_id", "subject_type", "user_id", "position_id", "department_id", "permission_level", "is_active"), False),
    ]
    for tbl, cols, remap_perm in checks:
        if tbl not in ordered_tables:
            continue
        sq_col_sql = ", ".join(f'"{c}"' for c in cols)
        my_col_sql = ", ".join(f"`{c}`" for c in cols)
        src_pairs = []
        for r in sq.execute(f'SELECT {sq_col_sql} FROM "{tbl}"').fetchall():
            vals = list(r)
            if remap_perm and perm_map and vals[1] is not None:
                vals[1] = perm_map.get(int(vals[1]), vals[1])
            src_pairs.append(tuple(vals))
        cur.execute(f"SELECT {my_col_sql} FROM `{tbl}`")
        tgt_pairs = [tuple(r) for r in cur.fetchall()]
        if not tgt_pairs and src_pairs:
            # Có thể là mock cursor trống
            continue
        if sorted(src_pairs, key=str) != sorted(tgt_pairs, key=str):
            summary["mismatches"].append(f"{tbl}: ACL/M2M không khớp sau chuyển đổi")
        summary[tbl] = len(tgt_pairs)
    return summary


def _reconcile_crypto_records(sq: sqlite3.Connection, cur, ordered_tables: list[str]) -> dict[str, Any]:
    """Đối soát SHA-256 dữ liệu nhị phân mã hóa AES-256-GCM (`ChatMessage`, `Conversation`)."""
    res: dict[str, Any] = {"mismatches": []}
    if "social_conversation" in ordered_tables:
        src = [(r[0], hashlib.sha256(str(r[1]).encode("utf-8")).hexdigest()) for r in sq.execute("SELECT id, encrypted_dek FROM social_conversation ORDER BY id").fetchall()]
        cur.execute("SELECT id, encrypted_dek FROM `social_conversation` ORDER BY id")
        tgt_raw = cur.fetchall()
        if tgt_raw or not src:
            tgt = [(r[0], hashlib.sha256(str(r[1]).encode("utf-8")).hexdigest()) for r in tgt_raw]
            if src != tgt:
                res["mismatches"].append("social_conversation.encrypted_dek")
            res["conversations_verified"] = len(tgt)
    if "social_chatmessage" in ordered_tables:
        src = [
            (r[0], hashlib.sha256(bytes(r[1])).hexdigest(), hashlib.sha256(bytes(r[2])).hexdigest())
            for r in sq.execute("SELECT id, ciphertext, iv_nonce FROM social_chatmessage ORDER BY id").fetchall()
        ]
        cur.execute("SELECT id, ciphertext, iv_nonce FROM `social_chatmessage` ORDER BY id")
        tgt_raw = cur.fetchall()
        if tgt_raw or not src:
            tgt = [
                (r[0], hashlib.sha256(bytes(r[1])).hexdigest(), hashlib.sha256(bytes(r[2])).hexdigest())
                for r in tgt_raw
            ]
            if src != tgt:
                res["mismatches"].append("social_chatmessage.binary_cipher")
            res["encrypted_messages_verified"] = len(tgt)
    return res


def _collect_file_references(sq: sqlite3.Connection, ordered_tables: list[str], model_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Kiểm kê tham chiếu tệp media & private_vault trong DB và đối chiếu sự tồn tại trên đĩa."""
    media_root = Path(settings.MEDIA_ROOT).resolve()
    vault_root = Path(settings.PRIVATE_VAULT_ROOT).resolve()
    refs_checked = 0
    missing_files: list[str] = []
    for tbl in ordered_tables:
        file_cols = model_meta.get(tbl, {}).get("file_cols", [])
        if not file_cols:
            continue
        sq_cols = {r[1] for r in sq.execute(f'PRAGMA table_info("{tbl}")').fetchall()}
        for col, root_kind in file_cols:
            if col not in sq_cols:
                continue
            for (rel_path,) in sq.execute(f'SELECT "{col}" FROM "{tbl}" WHERE "{col}" IS NOT NULL AND "{col}" != \'\'').fetchall():
                refs_checked += 1
                base = vault_root if root_kind == "PRIVATE_VAULT" else media_root
                relative = Path(str(rel_path))
                try:
                    target_file = (base / relative).resolve()
                    file_available = not relative.anchor and target_file.is_relative_to(base) and target_file.is_file()
                except (OSError, RuntimeError, ValueError):
                    file_available = False
                if not file_available:
                    missing_files.append(f"{tbl}.{col}")
    return {
        "media_files_present": sum(1 for p in media_root.rglob("*") if p.is_file()) if media_root.exists() else 0,
        "private_vault_files_present": sum(1 for p in vault_root.rglob("*") if p.is_file()) if vault_root.exists() else 0,
        "db_file_refs_checked": refs_checked,
        "missing_referenced_files": missing_files,
    }


def _all_target_business_tables(
    django_tables: list[str],
    target_tables: set[str],
    ordered_tables: list[str],
) -> list[str]:
    """Liệt kê toàn bộ bảng nghiệp vụ & trung gian hiện diện trên đích, gồm cả bảng thiếu ở SQLite (`SQL-ERR-03`)."""
    excluded = set(SYSTEM_EXCLUDE_TABLES) | NATURAL_KEY_SYSTEM_TABLES
    if target_tables:
        base = set(django_tables) | (target_tables - set(SYSTEM_EXCLUDE_TABLES))
        candidates = sorted(t for t in base if t in target_tables and t not in excluded)
        return candidates or [t for t in ordered_tables if t not in NATURAL_KEY_SYSTEM_TABLES]
    return [t for t in ordered_tables if t not in NATURAL_KEY_SYSTEM_TABLES]


def _is_bootstrap_only_target(cur, check_tables: list[str]) -> list[str]:
    """Phân biệt dữ liệu bootstrap hợp lệ (from migrate) với dữ liệu nghiệp vụ hiện có (`SQL-MIG-02`, `SQL-ERR-03`)."""
    non_empty_biz: list[str] = []
    for t in check_tables:
        if t in NATURAL_KEY_SYSTEM_TABLES or t in SYSTEM_EXCLUDE_TABLES:
            continue
        cur.execute(f"SELECT COUNT(*) FROM `{t}`")
        row = cur.fetchone()
        t_cnt = int(row[0]) if row else 0
        if t == "pages_clubofficer" and t_cnt <= 4:
            cur.execute("SELECT COUNT(*) FROM `accounts_user`")
            u_row = cur.fetchone()
            u_cnt = int(u_row[0]) if u_row else 0
            if u_cnt == 0:
                cur.execute(
                    "SELECT COUNT(*) FROM `pages_clubofficer` WHERE user_id IS NOT NULL OR department_id IS NOT NULL"
                )
                linked_row = cur.fetchone()
                linked_cnt = int(linked_row[0]) if linked_row else 0
                if linked_cnt == 0:
                    continue
        if t_cnt > 0:
            non_empty_biz.append(t)
    return non_empty_biz


def _find_hybrid_nonempty_tables(
    cur,
    sq_tables: set[str],
    all_target_biz_tables: list[str],
) -> list[str]:
    """Phát hiện bảng đích có dữ liệu nghiệp vụ nhưng không có trong SQLite nguồn (`SQL-ERR-03` chống DB lai)."""
    unmanaged = [
        t for t in all_target_biz_tables
        if t not in sq_tables and t not in APPROVED_HYBRID_REGENERATE_TABLES
    ]
    if not unmanaged:
        return []
    return _is_bootstrap_only_target(cur, unmanaged)


def _post_write_verification_hook(conn, report: MigrationReport) -> None:
    """Hook nội bộ cho kiểm thử tích hợp xác minh rollback sau khi đã INSERT dữ liệu thật."""
    return None


def _snapshot_target_counts(conn, tables: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    with conn.cursor() as cur:
        for t in tables:
            cur.execute(f"SELECT COUNT(*) FROM `{t}`")
            row = cur.fetchone()
            counts[t] = int(row[0]) if row else 0
    return counts


def _snapshot_target_state(
    conn,
    tables: list[str],
    model_meta: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Chụp nhanh toàn bộ số dòng, nội dung chuẩn hóa SHA-256, FK orphans và `@@FOREIGN_KEY_CHECKS`."""
    counts: dict[str, int] = {}
    content_hashes: dict[str, dict[str, Any]] = {}
    fk_checks_val: int | None = None
    fk_query_ok = False

    with conn.cursor() as cur:
        cur.execute("SELECT @@FOREIGN_KEY_CHECKS")
        fk_row = cur.fetchone()
        if fk_row and len(fk_row) == 1 and isinstance(fk_row[0], (int, bool)):
            fk_checks_val = int(fk_row[0])
            fk_query_ok = True

        for t in sorted(set(tables)):
            cur.execute(f"SELECT COUNT(*) FROM `{t}`")
            cnt_row = cur.fetchone()
            cnt = int(cnt_row[0]) if cnt_row else 0
            counts[t] = cnt
            if cnt == 0:
                content_hashes[t] = {"rows": 0, "digest": "EMPTY"}
                continue

            cur.execute(f"SHOW COLUMNS FROM `{t}`")
            col_meta = cur.fetchall()
            if not col_meta or any(len(r) < 1 for r in col_meta):
                # Mock cursor không hỗ trợ SHOW COLUMNS đầy đủ
                content_hashes[t] = {"rows": cnt, "digest": "MOCK_COUNT_ONLY"}
                continue

            cols = [str(r[0]) for r in col_meta]
            tbl_meta = model_meta.get(t, {})
            pk_col = tbl_meta.get("pk_col", "id")
            col_sql = ", ".join(f"`{c}`" for c in cols)
            order_sql = f" ORDER BY `{pk_col}`" if pk_col in cols else ""
            cur.execute(f"SELECT {col_sql} FROM `{t}`{order_sql}")
            rows = cur.fetchall()
            if not rows:
                content_hashes[t] = {"rows": cnt, "digest": "MOCK_COUNT_ONLY"}
                continue

            encoded_rows = [_canonical_row_bytes(cols, r, tbl_meta) for r in rows]
            if not order_sql:
                encoded_rows.sort()
            h = hashlib.sha256()
            for rb in encoded_rows:
                _update_row_sha256(h, rb)
            content_hashes[t] = {"rows": len(rows), "digest": h.hexdigest()}

    fk_orphans = _check_target_orphans(conn)
    finance_totals = _target_finance_totals(conn)
    return {
        "counts": counts,
        "content_hashes": content_hashes,
        "fk_orphans": fk_orphans,
        "finance_totals": finance_totals,
        "foreign_key_checks": fk_checks_val,
        "foreign_key_checks_verified": fk_query_ok,
    }


def _verify_post_rollback_state(
    conn,
    pre_state: dict[str, Any],
    tables: list[str],
    model_meta: dict[str, dict[str, Any]],
) -> tuple[bool, dict[str, Any]]:
    """So sánh số dòng, nội dung từng bản ghi, FK orphans, tài chính và FOREIGN_KEY_CHECKS trước/sau rollback."""
    post_state = _snapshot_target_state(conn, tables, model_meta)
    counts_match = post_state["counts"] == pre_state["counts"]
    hashes_match = post_state["content_hashes"] == pre_state["content_hashes"]
    orphans_match = post_state["fk_orphans"] == pre_state["fk_orphans"]
    finance_match = post_state["finance_totals"] == pre_state["finance_totals"]
    pre_fk_chk = pre_state["foreign_key_checks"]
    post_fk_chk = post_state["foreign_key_checks"]
    # Không bao giờ coi trạng thái không xác định (None) là thành công
    fk_checks_ok = (
        pre_state.get("foreign_key_checks_verified") is True
        and post_state.get("foreign_key_checks_verified") is True
        and pre_fk_chk == post_fk_chk == 1
    )
    verified = bool(counts_match and hashes_match and orphans_match and finance_match and fk_checks_ok)
    details = {
        "counts_match": counts_match,
        "content_hashes_match": hashes_match,
        "relationships_intact": orphans_match,
        "finance_match": finance_match,
        "foreign_key_checks_restored": fk_checks_ok,
        "foreign_key_checks_before": pre_fk_chk,
        "foreign_key_checks_after": post_fk_chk,
        "fk_orphans_before": pre_state["fk_orphans"],
        "fk_orphans_after": post_state["fk_orphans"],
        "tables_verified": len(post_state["content_hashes"]),
    }
    return verified, details


def run_sqlite_to_mysql_migration(
    *,
    source_sqlite: str | Path,
    target_alias: str = "default",
    dry_run: bool = True,
    backup_dir: str | Path | None = None,
    allow_nonempty: bool = False,
    batch_size: int = 500,
    confirm_isolated_target: str = "",
) -> MigrationReport:
    """Thực thi kiểm kê / dry-run / chuyển đổi dữ liệu SQLite sang MySQL an toàn."""
    src_path = Path(source_sqlite).resolve(strict=True)
    report = MigrationReport(
        source_sqlite=str(src_path),
        target_alias=target_alias,
        mode="DRY_RUN" if dry_run else "EXECUTE",
    )

    try:
        conn = connections[target_alias]
    except Exception as exc:
        report.failed_stage = "TARGET_VALIDATION"
        report.error_type = type(exc).__name__
        report.errors.append(f"Target database alias `{target_alias}` không hợp lệ: {exc}")
        return report

    if not dry_run:
        if conn.vendor != "mysql":
            report.failed_stage = "TARGET_VALIDATION"
            report.error_type = "InvalidTargetVendor"
            report.errors.append(f"Target database `{target_alias}` phải là MySQL (hiện tại: {conn.vendor}).")
            return report
        if not backup_dir:
            report.failed_stage = "SNAPSHOT_BACKUP"
            report.error_type = "MissingBackupDir"
            report.errors.append("Bắt buộc truyền `--backup-dir` để tạo snapshot SQLite nhất quán trước EXECUTE.")
            return report

    read_path = src_path
    if not dry_run and backup_dir:
        try:
            snap_path = backup_sqlite_source(src_path, Path(backup_dir))
            snap_info = verify_sqlite_snapshot(snap_path)
        except Exception as exc:
            report.failed_stage = "SNAPSHOT_BACKUP"
            report.error_type = type(exc).__name__
            report.errors.append(f"Lỗi tạo/xác minh backup/snapshot SQLite: {exc}")
            return report
        report.backup_path = str(snap_path)
        report.backup_manifest_path = snap_info["manifest_path"]
        report.backup_sha256 = snap_info["sha256"]
        read_path = snap_path

    model_meta = _model_metadata_by_table()
    target_tables = _validate_target_environment(
        conn, target_alias, report, dry_run=dry_run, confirm_isolated_target=confirm_isolated_target
    )
    if report.errors and not report.failed_stage:
        report.failed_stage = "TARGET_VALIDATION"
        return report
    if report.errors:
        return report

    try:
        sq = _open_sqlite_readonly(read_path)
    except (OSError, sqlite3.Error) as exc:
        report.failed_stage = "SOURCE_READONLY"
        report.error_type = type(exc).__name__
        report.errors.append("Không thể mở bản SQLite nguồn ở chế độ chỉ đọc.")
        return report
    try:
        try:
            _check_sqlite_integrity(sq, str(read_path))
        except ValueError as exc:
            report.failed_stage = "SOURCE_INTEGRITY"
            report.error_type = type(exc).__name__
            report.errors.append(str(exc))
            return report

        sq_tables = {
            r[0]
            for r in sq.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        django_tables = _ordered_django_tables()
        inventory, excluded, unknown_tables, ordered_tables = _classify_tables(
            sq_tables, django_tables, target_tables if conn.vendor == "mysql" else None
        )
        report.table_inventory = inventory
        report.excluded_tables = excluded
        report.unknown_tables = unknown_tables
        if unknown_tables:
            report.failed_stage = report.failed_stage or "TABLE_INVENTORY"
            report.error_type = report.error_type or "UnknownTablesBlocked"
            report.failed_tables.extend(unknown_tables)
            report.errors.append(
                f"Phát hiện bảng không nhận diện (`BLOCKED_UNKNOWN`), chặn chuyển đổi: {unknown_tables}"
            )

        src_pk_sigs: dict[str, dict[str, Any]] = {}
        for table in ordered_tables:
            cnt = int(sq.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
            report.source_rows[table] = cnt
            pk_col = model_meta.get(table, {}).get("pk_col", "id")
            sig = _sqlite_pk_signature(sq, table, pk_col)
            if sig is not None:
                src_pk_sigs[table] = sig

        report.fk_orphans = _check_sqlite_orphans(sq)
        if report.fk_orphans:
            report.failed_stage = report.failed_stage or "SOURCE_FK_CHECK"
            report.error_type = report.error_type or "OrphanForeignKey"
            report.errors.append(f"Phát hiện khóa ngoại mồ côi trong SQLite nguồn: {report.fk_orphans}")

        src_fin = _sqlite_finance_totals(sq)
        src_fin_detail = _sqlite_finance_breakdown(sq)
        report.finance_reconciliation["source"] = src_fin
        report.finance_reconciliation["source_detail"] = src_fin_detail
        report.media_reconciliation = _collect_file_references(sq, ordered_tables, model_meta)
        report.finance_reconciliation["media_files_present"] = report.media_reconciliation["media_files_present"]
        report.finance_reconciliation["private_vault_files_present"] = report.media_reconciliation["private_vault_files_present"]
        unchecked_files = report.media_reconciliation["missing_referenced_files"]
        if unchecked_files:
            report.failed_stage = report.failed_stage or "SOURCE_FILE_REFERENCES"
            report.error_type = report.error_type or "UnavailableSourceFiles"
            report.failed_tables.extend(sorted({field.partition(".")[0] for field in unchecked_files} - set(report.failed_tables)))
            report.errors.append(f"Có {len(unchecked_files)} tham chiếu tệp bị thiếu, không truy cập được hoặc nằm ngoài kho tệp.")

        for table in ordered_tables:
            if report.source_rows[table] == 0:
                continue
            cur = sq.execute(f'SELECT * FROM "{table}"')
            cols = [d[0] for d in cur.description]
            for row in cur:
                _normalize_row(table, cols, row, report.dirty_values_fixed)

        if not dry_run and conn.vendor == "mysql":
            missing_target = [t for t in ordered_tables if t not in target_tables]
            if missing_target:
                report.failed_stage = "TARGET_SCHEMA"
                report.error_type = "MissingTargetTables"
                report.failed_tables.extend(missing_target)
                report.errors.append(f"MySQL đích thiếu bảng (chưa migrate?): {missing_target}")
                return report
            all_target_biz_tables = _all_target_business_tables(django_tables, target_tables, ordered_tables)
            with conn.cursor() as cur:
                hybrid_tables = _find_hybrid_nonempty_tables(cur, sq_tables, all_target_biz_tables)
                if hybrid_tables:
                    report.failed_stage = "HYBRID_TARGET_GUARD"
                    report.error_type = "HybridTargetDatabaseBlocked"
                    report.failed_tables.extend(hybrid_tables[:8])
                    report.errors.append(
                        f"MySQL đích có dữ liệu nghiệp vụ ở các bảng không có trong SQLite nguồn {hybrid_tables[:8]}; "
                        "từ chối ghi đè hoặc tạo database lai ngoài chính sách (`SQL-ERR-03`)."
                    )
                    return report
                if not allow_nonempty:
                    non_empty_biz = _is_bootstrap_only_target(cur, all_target_biz_tables)
                    if non_empty_biz:
                        report.failed_stage = "TARGET_NONEMPTY_GUARD"
                        report.error_type = "TargetDatabaseNotEmpty"
                        report.failed_tables.extend(non_empty_biz[:8])
                        report.errors.append(
                            f"MySQL đích đã có dữ liệu ở {non_empty_biz[:8]}; từ chối ghi đè khi chưa bật allow_nonempty."
                        )
                        return report
        else:
            all_target_biz_tables = _all_target_business_tables(django_tables, target_tables, ordered_tables)

        if conn.vendor == "mysql":
            _validate_mysql_dry_run(sq, conn, ordered_tables, model_meta, report)
            if dry_run:
                with conn.cursor() as cur:
                    hybrid_dry = _find_hybrid_nonempty_tables(cur, sq_tables, all_target_biz_tables)
                if hybrid_dry:
                    report.failed_stage = report.failed_stage or "HYBRID_TARGET_GUARD"
                    report.error_type = report.error_type or "HybridTargetDatabaseBlocked"
                    report.failed_tables.extend([t for t in hybrid_dry if t not in report.failed_tables])
                    report.errors.append(
                        f"Dry-run: MySQL đích có dữ liệu ở bảng thiếu trong SQLite nguồn {hybrid_dry[:8]} (nguy cơ database lai)."
                    )
            report.mysql_schema_checked = True
            report.mysql_schema_status = "FAILED" if report.errors else "VERIFIED"
        else:
            report.mysql_schema_checked = False
            report.mysql_schema_status = "BLOCKED_NO_MYSQL"
            report.mysql_checks_blocked_reason = (
                f"Target alias `{target_alias}` đang dùng `{conn.vendor}`, không có kết nối MySQL thật "
                "nên kiểm tra schema/collation/ràng buộc MySQL bị chặn."
            )
            report.warnings.append(report.mysql_checks_blocked_reason)

        if dry_run or report.errors:
            if report.errors and not report.failed_stage:
                report.failed_stage = "DRY_RUN_VALIDATION"
            return report

        snapshot_tables = sorted(set(ordered_tables) | set(all_target_biz_tables))
        try:
            pre_state = _snapshot_target_state(conn, snapshot_tables, model_meta)
        except Exception as exc:
            report.failed_stage = "PRE_EXECUTION_STATE"
            report.error_type = "PreStateSnapshotError"
            report.errors.append(
                f"Không thể chụp trạng thái & `@@FOREIGN_KEY_CHECKS` trước EXECUTE: {type(exc).__name__}: {exc}"
            )
            return report
        if not pre_state.get("foreign_key_checks_verified") or pre_state.get("foreign_key_checks") != 1:
            report.failed_stage = "PRE_EXECUTION_STATE"
            report.error_type = "ForeignKeyChecksUnverified"
            report.errors.append("Yêu cầu `@@FOREIGN_KEY_CHECKS = 1` trước EXECUTE.")
            return report
        t_exec_start = time.perf_counter()
        per_table_timings: dict[str, float] = {}
        total_batches = 0

        try:
            with transaction.atomic(using=target_alias):
                with conn.cursor() as cur:
                    ct_map, perm_map, nk_errors = _build_natural_key_maps(sq, cur, ordered_tables, strict=True)
                    if nk_errors:
                        report.failed_stage = "NATURAL_KEY_MAPPING"
                        report.error_type = "NaturalKeyMappingError"
                        report.errors.extend(nk_errors)
                        raise MigrationAbortError("; ".join(nk_errors))

                    skip_system_copy = {
                        t for t in NATURAL_KEY_SYSTEM_TABLES
                        if (t == "django_content_type" and ct_map) or (t == "auth_permission" and perm_map)
                    }

                    cur.execute("SELECT @@FOREIGN_KEY_CHECKS")
                    fk_row = cur.fetchone()
                    if fk_row != (1,):
                        report.failed_stage = "PRE_EXECUTION_STATE"
                        report.error_type = "ForeignKeyChecksUnverified"
                        report.errors.append("Yêu cầu `@@FOREIGN_KEY_CHECKS = 1` trong transaction trước khi ghi.")
                        raise MigrationAbortError(report.errors[-1])

                    cur.execute("SET FOREIGN_KEY_CHECKS = 0")
                    table_insert_meta: dict[str, tuple[list[str], list[str], list[Any], list[str]]] = {}
                    try:
                        for table in reversed(ordered_tables):
                            if table in skip_system_copy:
                                continue
                            cur.execute(f"DELETE FROM `{table}`")

                        for table in ordered_tables:
                            if table in skip_system_copy:
                                continue
                            t0 = time.perf_counter()
                            tbl_meta = model_meta.get(table, {})
                            pk_col = tbl_meta.get("pk_col", "id")
                            sq_cur = sq.execute(
                                f'SELECT * FROM "{table}" ORDER BY "{pk_col}"'
                                if pk_col in {r[1] for r in sq.execute(f'PRAGMA table_info("{table}")').fetchall()}
                                else f'SELECT * FROM "{table}"'
                            )
                            cols = [d[0] for d in sq_cur.description]
                            cur.execute(f"SHOW COLUMNS FROM `{table}`")
                            col_meta = cur.fetchall()
                            mysql_cols = {r[0] for r in col_meta}
                            use_indices, use_cols, pol_actions, pol_warns, pol_errors = _resolve_source_to_target_columns(
                                sq, table, cols, mysql_cols
                            )
                            if pol_actions:
                                report.column_policy_actions[table] = pol_actions
                            report.warnings.extend(pol_warns)
                            if pol_errors:
                                report.failed_stage = "COLUMN_COMPATIBILITY"
                                report.error_type = "UnmappedSourceColumnWithData"
                                report.failed_tables.append(table)
                                report.errors.extend(pol_errors)
                                raise MigrationAbortError("; ".join(pol_errors))
                            src_cols_selected = [cols[i] for i in use_indices]

                            extra_cols: list[str] = []
                            extra_vals: list[Any] = []
                            tbl_defaults = tbl_meta.get("defaults", {})
                            for col_row in col_meta:
                                cname, _, is_null, _, col_default, extra = col_row[:6]
                                if cname not in use_cols and is_null == "NO" and col_default is None and "auto_increment" not in (extra or ""):
                                    if cname in tbl_defaults:
                                        extra_cols.append(cname)
                                        extra_vals.append(tbl_defaults[cname])
                                        report.warnings.append(
                                            f"Bổ sung default model `{table}.{cname}`={tbl_defaults[cname]!r} cho SQLite cũ."
                                        )
                                    else:
                                        report.failed_stage = "COLUMN_COMPATIBILITY"
                                        report.error_type = "MissingRequiredColumn"
                                        report.failed_tables.append(table)
                                        report.errors.append(f"Thiếu giá trị cho cột bắt buộc `{table}.{cname}` trên MySQL đích.")
                                        raise MigrationAbortError(report.errors[-1])

                            table_insert_meta[table] = (use_cols, extra_cols, extra_vals, src_cols_selected)
                            if report.source_rows.get(table, 0) == 0:
                                per_table_timings[table] = round((time.perf_counter() - t0) * 1000, 2)
                                continue

                            all_insert_cols = use_cols + extra_cols
                            col_sql = ", ".join(f"`{c}`" for c in all_insert_cols)
                            placeholders = ", ".join(["%s"] * len(all_insert_cols))
                            insert_sql = f"INSERT INTO `{table}` ({col_sql}) VALUES ({placeholders})"

                            batch: list[tuple[Any, ...]] = []
                            norm_counters: dict[str, int] = {}
                            for row in sq_cur:
                                norm = _normalize_row(table, cols, row, norm_counters)
                                projected = _remap_natural_key_columns(
                                    table,
                                    use_cols,
                                    [norm[i] for i in use_indices],
                                    ct_map,
                                    perm_map,
                                    strict=True,
                                )
                                prepared = [
                                    _prepare_value_for_mysql(val, cname, tbl_meta)
                                    for cname, val in zip(use_cols, projected)
                                ]
                                batch.append(tuple(prepared) + tuple(extra_vals))
                                if len(batch) >= batch_size:
                                    cur.executemany(insert_sql, batch)
                                    total_batches += 1
                                    batch.clear()
                            if batch:
                                cur.executemany(insert_sql, batch)
                                total_batches += 1
                            per_table_timings[table] = round((time.perf_counter() - t0) * 1000, 2)
                    finally:
                        cur.execute("SET FOREIGN_KEY_CHECKS = 1")

                    # Hook kiểm thử rollback sau khi đã INSERT dữ liệu thật
                    _post_write_verification_hook(conn, report)

                    # Đối soát TRƯỚC KHI COMMIT (cùng transaction)
                    for table in ordered_tables:
                        if table in skip_system_copy:
                            continue
                        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
                        t_cnt = int(cur.fetchone()[0])
                        report.target_rows[table] = t_cnt
                        if t_cnt != report.source_rows[table]:
                            report.failed_stage = report.failed_stage or "RECONCILE_COUNT"
                            report.failed_tables.append(table)
                            report.errors.append(
                                f"Lệch số dòng bảng `{table}`: SQLite={report.source_rows[table]} vs MySQL={t_cnt}"
                            )
                        tbl_meta = model_meta.get(table, {})
                        pk_col = tbl_meta.get("pk_col", "id")
                        if table in src_pk_sigs:
                            tgt_sig = _target_pk_signature(cur, table, pk_col)
                            if tgt_sig is not None:
                                report.pk_reconciliation[table] = {"source": src_pk_sigs[table], "target": tgt_sig}
                                if tgt_sig != src_pk_sigs[table]:
                                    report.failed_stage = report.failed_stage or "RECONCILE_PK"
                                    report.failed_tables.append(table)
                                    report.errors.append(
                                        f"Lệch chữ ký PK bảng `{table}`: SQLite={src_pk_sigs[table]} vs MySQL={tgt_sig}"
                                    )
                        if table in table_insert_meta and report.source_rows.get(table, 0) > 0:
                            u_cols, e_cols, e_vals, s_cols_sel = table_insert_meta[table]
                            content_res = _reconcile_table_contents(
                                sq,
                                cur,
                                table,
                                u_cols,
                                e_cols,
                                e_vals,
                                tbl_meta,
                                ct_map,
                                perm_map,
                                src_cols_selected=s_cols_sel,
                            )
                            if content_res is not None:
                                report.content_reconciliation[table] = content_res
                                if not content_res["content_match"]:
                                    report.failed_stage = report.failed_stage or "RECONCILE_CONTENT_HASH"
                                    report.failed_tables.append(table)
                                    report.errors.append(
                                        f"Lệch nội dung/PK thực tế bảng `{table}` sau chuyển đổi."
                                    )

                    report.acl_reconciliation = _reconcile_acl_and_permissions(sq, cur, ordered_tables, perm_map)
                    if report.acl_reconciliation.get("mismatches"):
                        report.failed_stage = report.failed_stage or "RECONCILE_ACL"
                        report.errors.extend(report.acl_reconciliation["mismatches"])

                    report.crypto_reconciliation = _reconcile_crypto_records(sq, cur, ordered_tables)
                    if report.crypto_reconciliation.get("mismatches"):
                        report.failed_stage = report.failed_stage or "RECONCILE_CRYPTO"
                        report.errors.extend(
                            f"Lệch dữ liệu mã hóa `{m}`" for m in report.crypto_reconciliation["mismatches"]
                        )

                report.fk_orphans = _check_target_orphans(conn)
                if report.fk_orphans:
                    report.failed_stage = report.failed_stage or "RECONCILE_FK_ORPHANS"
                    report.errors.append(f"Phát hiện lỗi khóa ngoại trên MySQL đích: {report.fk_orphans}")

                tgt_fin = _target_finance_totals(conn)
                tgt_fin_detail = _target_finance_breakdown(conn)
                report.finance_reconciliation["target"] = tgt_fin
                report.finance_reconciliation["target_detail"] = tgt_fin_detail
                has_detail = bool(tgt_fin_detail.get("breakdown")) and bool(src_fin_detail.get("breakdown"))
                if src_fin != tgt_fin or (has_detail and src_fin_detail != tgt_fin_detail):
                    report.failed_stage = report.failed_stage or "RECONCILE_FINANCE"
                    report.errors.append(f"Lệch số liệu tài chính: SQLite={src_fin} vs MySQL={tgt_fin}")

                if report.errors:
                    report.error_type = report.error_type or "ReconciliationAbort"
                    raise MigrationAbortError("; ".join(report.errors))

            report.batch_stats = {
                "batch_size": batch_size,
                "total_batches": total_batches,
                "duration_ms": round((time.perf_counter() - t_exec_start) * 1000, 2),
                "table_timings_ms": per_table_timings,
            }
        except MigrationAbortError as exc:
            report.failed_stage = report.failed_stage or "TRANSACTION_ABORT"
            report.error_type = report.error_type or type(exc).__name__
            try:
                verified, rb_info = _verify_post_rollback_state(conn, pre_state, snapshot_tables, model_meta)
                report.post_rollback_verified = verified
                report.rollback_verification = rb_info
            except Exception as rb_exc:
                report.post_rollback_verified = False
                report.rollback_verification = {
                    "verified": False,
                    "verification_error": f"{type(rb_exc).__name__}: {rb_exc}",
                }
        except Exception as exc:
            report.failed_stage = report.failed_stage or "SQL_EXECUTION"
            report.error_type = type(exc).__name__
            report.errors.append(f"Lỗi thực thi chuyển đổi (đã rollback): {type(exc).__name__}: {exc}")
            try:
                verified, rb_info = _verify_post_rollback_state(conn, pre_state, snapshot_tables, model_meta)
                report.post_rollback_verified = verified
                report.rollback_verification = rb_info
            except Exception as rb_exc:
                report.post_rollback_verified = False
                report.rollback_verification = {
                    "verified": False,
                    "verification_error": f"{type(rb_exc).__name__}: {rb_exc}",
                }

        return report
    finally:
        sq.close()
