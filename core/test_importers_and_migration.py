"""Unit tests boosting coverage for `organization.importers` and `deployment.sqlite_to_mysql`."""
from __future__ import annotations

import csv
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch
import zipfile

from django.core.management.base import CommandError
from django.test import TestCase

from accounts.models import Role, User
from deployment.sqlite_to_mysql import (
    MigrationReport,
    _check_sqlite_orphans,
    _check_target_orphans,
    _model_field_defaults_by_table,
    _sqlite_finance_totals,
    _target_finance_totals,
    run_sqlite_to_mysql_migration,
)
from organization.importers import (
    ImportReport,
    _parse_dt,
    _read_xlsx_stdlib,
    read_tabular_file,
    run_org_import,
)
from organization.models import Department, LifecycleEventType, PositionCode, Skill, SkillCategory
from organization.services import bootstrap_organization_catalog


def _write_csv(path: Path, headers: list[str], rows: list[list[str]]) -> Path:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        writer.writerows(rows)
    return path


def _write_minimal_xlsx_with_shared_strings(path: Path) -> Path:
    shared_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="2" uniqueCount="2">'
        "<si><t>department_code</t></si>"
        "<si><t>TEST_XLSX</t></si>"
        "</sst>"
    )
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetData>"
        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>department_name</t></is></c></row>'
        '<row r="2"><c r="A2" t="s"><v>1</v></c><c r="B2" t="inlineStr"><is><t>Ban Test XLSX</t></is></c></row>'
        "</sheetData>"
        "</worksheet>"
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("xl/sharedStrings.xml", shared_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return path


class OrganizationImportersCoverageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        bootstrap_organization_catalog()
        cls.admin = User.objects.create_user(
            username="imp_admin",
            password="Password123!",
            email="imp_admin@example.com",
            role=Role.ADMIN,
            is_superuser=True,
            is_staff=True,
        )
        cls.dept = Department.objects.first()
        cls.skill = Skill.objects.first()

    def execute_import(self, kind, path, **options):
        preview = run_org_import(kind=kind, file_path=path, **options)
        self.assertTrue(preview.ok, preview.errors)
        result = run_org_import(
            kind=kind, file_path=path, dry_run=False, approval_token=preview.approval_token, **options
        )
        self.assertTrue(result.ok, result.errors)
        return result

    def test_tabular_readers_and_report_dict(self):
        rep = ImportReport(kind="members", dry_run=True, total_rows=1, created=1)
        self.assertEqual(rep.as_dict()["error_count"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            with self.assertRaises(CommandError):
                read_tabular_file(tmp_dir / "missing.csv")
            bad_ext = tmp_dir / "bad.txt"
            bad_ext.write_text("hi", encoding="utf-8")
            with self.assertRaises(CommandError):
                read_tabular_file(bad_ext)
            empty_csv = tmp_dir / "empty.csv"
            empty_csv.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(CommandError, "MISSING_HEADER"):
                read_tabular_file(empty_csv)
            xlsx_path = _write_minimal_xlsx_with_shared_strings(tmp_dir / "test.xlsx")
            self.assertEqual(_read_xlsx_stdlib(xlsx_path), [{"department_code": "TEST_XLSX", "department_name": "Ban Test XLSX"}])
            invalid = run_org_import(kind="invalid_kind", file_path=empty_csv)
            self.assertEqual(invalid.errors, [{"row": 0, "field": "", "code": "UNSUPPORTED_KIND"}])
        self.assertIsNotNone(_parse_dt("2026-05-01"))
        self.assertIsNotNone(_parse_dt("2026-05-01T10:30:00"))
        self.assertIsNone(_parse_dt(""))

    def test_import_structure_create_update_skip_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            headers = ["department_code", "department_name", "slug", "short_description",
                       "skill_category_code", "skill_category_name", "skill_code", "skill_name"]
            good = ["NEW_DEPT", "Ban Mới", "ban-moi-imp", "Mô tả", "NEW_CAT", "Nhóm Mới", "NEW_SK", "Kỹ năng Mới"]
            p = _write_csv(Path(tmp) / "structure.csv", headers, [
                ["", "Missing Code", "missing", "", "", "", "", ""],
                ["CONFLICT_DEPT", "Ban Trùng", self.dept.slug, "Dup slug", "", "", "", ""],
                good,
            ])
            r1 = run_org_import(kind="structure", file_path=p)
            self.assertEqual(r1.created, 0)
            self.assertEqual(r1.planned["created"], 1)
            self.assertEqual(len(r1.errors), 2)
            self.assertFalse(Department.objects.filter(code="NEW_DEPT").exists())
            _write_csv(p, headers, [good])
            self.assertEqual(self.execute_import("structure", p).created, 1)
            self.assertTrue(SkillCategory.objects.filter(code="NEW_CAT").exists())
            self.assertTrue(Skill.objects.filter(code="NEW_SK").exists())
            p_upd = _write_csv(Path(tmp) / "structure_upd.csv", headers[:4],
                               [["NEW_DEPT", "Ban Mới Cập Nhật", "ban-moi-imp", "Mô tả mới"]])
            self.assertEqual(self.execute_import("structure", p_upd, update_existing=True).updated, 1)
            self.assertEqual(self.execute_import("structure", p_upd).skipped, 1)

    def test_import_members_validation_update_and_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            headers = ["username", "full_name", "email", "mssv", "phone", "department_code", "role",
                       "affiliation", "membership_status", "joined_at"]
            good = ["u_ok1", "User Ok 1", "ok1@example.com", "AT200101", "0901111222",
                    self.dept.code, "MEMBER", "KMA", "ACTIVE", "2026-01-01"]
            p = _write_csv(Path(tmp) / "members.csv", headers, [
                ["", "No Username"], good,
                ["u_dup_email", "Dup Email", "ok1@example.com"],
                ["u_dup_mssv", "Dup MSSV", "u2@example.com", "AT200101"],
                ["u_bad_dept", "Bad Dept", "u3@example.com", "", "", "NO_DEPT"],
                ["u_bad_phone", "Bad Phone", "u4@example.com", "", "---"],
                ["u_bad_aff", "Bad Aff", "u5@example.com", "", "", "", "", "INVALID"],
                ["u_bad_status", "Bad Status", "u6@example.com", "", "", "", "", "KMA", "INVALID"],
            ])
            r1 = run_org_import(kind="members", file_path=p)
            self.assertEqual(r1.created, 0)
            self.assertEqual(r1.planned["created"], 1)
            self.assertEqual(len(r1.errors), 7)
            self.assertFalse(User.objects.filter(username="u_ok1").exists())
            _write_csv(p, headers, [good])
            self.assertEqual(self.execute_import("members", p).created, 1)
            dept2 = Department.objects.exclude(pk=self.dept.pk).first()
            headers2 = ["username", "full_name", "display_name", "school", "email", "mssv", "phone", "department_code"]
            good_update = ["u_ok1", "User Ok 1 Updated", "Disp 1", "KMA", "", "", "", dept2.code]
            p2 = _write_csv(Path(tmp) / "members2.csv", headers2, [
                ["u_db_email", "DB Email", "", "", "ok1@example.com"],
                ["u_db_mssv", "DB MSSV", "", "", "other@example.com", "AT200101"],
                ["u_db_phone", "DB Phone", "", "", "other2@example.com", "", "0901111222"],
                good_update,
            ])
            r2 = run_org_import(kind="members", file_path=p2, update_existing=True)
            self.assertEqual(r2.updated, 0)
            self.assertEqual(r2.planned["updated"], 1)
            self.assertEqual(len(r2.errors), 3)
            _write_csv(p2, headers2, [good_update])
            self.assertEqual(self.execute_import("members", p2, update_existing=True).updated, 1)
            self.assertEqual(self.execute_import("members", p2).skipped, 1)
            self.assertFalse(User.objects.get(username="u_ok1").department_memberships.filter(department=dept2).exists())

    def test_import_skills_appointments_and_history(self):
        from organization.models import ClubMembership, DepartmentMembership
        member = User.objects.create_user(username="imp_member", email="imp_member@example.com", role=Role.MEMBER)
        ClubMembership.objects.create(user=member, member_code="SYN-IMP")
        DepartmentMembership.objects.create(user=member, department=self.dept)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            headers = ["username_or_email", "skill_code", "proficiency", "verified_by"]
            skill = ["imp_member", self.skill.code, "ADVANCED", ""]
            p_sk = _write_csv(folder / "skills.csv", headers, [
                ["nobody", self.skill.code], ["imp_member@example.com", "NO_SUCH_SKILL"],
                ["imp_member", self.skill.code, "BAD_PROF"], skill,
            ])
            rs1 = run_org_import(kind="skills", file_path=p_sk)
            self.assertEqual(rs1.planned["created"], 1)
            self.assertEqual(rs1.created, 0)
            self.assertEqual(len(rs1.errors), 3)
            _write_csv(p_sk, headers, [skill])
            self.assertEqual(self.execute_import("skills", p_sk).created, 1)
            _write_csv(p_sk, headers, [skill[:2] + ["MASTER", ""]])
            self.assertEqual(self.execute_import("skills", p_sk, update_existing=True).updated, 1)
            self.assertEqual(self.execute_import("skills", p_sk).skipped, 1)

            headers = ["username", "position_code", "department_code", "term_label", "ends_at"]
            appointment = ["imp_member", PositionCode.DEPUTY_HEAD, self.dept.code, "SYN-TERM", ""]
            p_appt = _write_csv(folder / "appts.csv", headers, [
                ["nobody", PositionCode.DEPUTY_HEAD, self.dept.code, "SYN-TERM"],
                ["imp_member", "BAD_POS", self.dept.code, "SYN-TERM"],
                ["imp_member", PositionCode.DEPUTY_HEAD, "BAD_DEPT", "SYN-TERM"],
                appointment,
            ])
            unauthorized = run_org_import(kind="appointments", file_path=p_appt, approve_by_username="imp_member")
            self.assertEqual(unauthorized.errors[0]["code"], "APPROVER_REQUIRED")
            ra = run_org_import(kind="appointments", file_path=p_appt, actor=self.admin)
            self.assertEqual(ra.planned["created"], 1)
            self.assertEqual(ra.created, 0)
            self.assertEqual(len(ra.errors), 3)
            _write_csv(p_appt, headers, [appointment])
            self.assertEqual(self.execute_import("appointments", p_appt, actor=self.admin).created, 1)
            self.assertEqual(self.execute_import("appointments", p_appt, actor=self.admin).skipped, 1)

            headers = ["username", "event_type", "title", "department_code", "note", "occurred_at"]
            history = ["imp_member", LifecycleEventType.JOINED_DEPT, "Mốc nhập lịch sử", self.dept.code, "Ghi chú", "2026-01-01"]
            p_hist = _write_csv(folder / "history.csv", headers, [
                ["nobody", LifecycleEventType.JOINED_DEPT, "Title"],
                ["imp_member", "BAD_EVT", "Title"],
                ["imp_member", LifecycleEventType.JOINED_DEPT, "Title", "BAD_DEPT"],
                history,
            ])
            rh1 = run_org_import(kind="history", file_path=p_hist)
            self.assertEqual(rh1.planned["created"], 1)
            self.assertEqual(rh1.created, 0)
            self.assertEqual(len(rh1.errors), 3)
            _write_csv(p_hist, headers, [history])
            self.assertEqual(self.execute_import("history", p_hist).created, 1)
            self.assertEqual(self.execute_import("history", p_hist).skipped, 1)


class SqliteToMysqlCoverageTests(TestCase):
    def test_helpers_and_orphan_detection(self):
        rep = MigrationReport(source_sqlite="a.sqlite3", target_alias="default", mode="DRY_RUN")
        self.assertTrue(rep.ok)
        self.assertIn("total_source_rows", rep.as_dict())
        defaults = _model_field_defaults_by_table()
        self.assertIn("accounts_user", defaults)

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.sqlite3"
            conn = sqlite3.connect(str(src))
            try:
                self.assertEqual(_sqlite_finance_totals(conn), {})
                conn.execute("CREATE TABLE accounts_user (id INTEGER PRIMARY KEY, username TEXT)")
                conn.execute(
                    "CREATE TABLE organization_clubmembership (id INTEGER PRIMARY KEY, user_id INTEGER, member_code TEXT)"
                )
                conn.execute("INSERT INTO organization_clubmembership (id, user_id, member_code) VALUES (1, 999, 'KMG-1')")
                conn.commit()
                orphans = _check_sqlite_orphans(conn)
                self.assertIn("organization_clubmembership.user_id->accounts_user", orphans)
            finally:
                conn.close()

            dry_rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertFalse(dry_rep.ok)
            self.assertTrue(dry_rep.fk_orphans)

    def test_execute_mode_with_mocked_mysql_connection(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src = tmp_dir / "src.sqlite3"
            bdir = tmp_dir / "backups"
            sq = sqlite3.connect(str(src))
            try:
                sq.execute(
                    "CREATE TABLE finance_fundcategory (id INTEGER PRIMARY KEY, code TEXT, name TEXT, description TEXT, is_active INTEGER)"
                )
                sq.execute(
                    "INSERT INTO finance_fundcategory (id, code, name, description, is_active) VALUES (1, 'C1', 'Quỹ 1', '', 1)"
                )
                sq.execute(
                    "CREATE TABLE finance_financialtransaction (id INTEGER PRIMARY KEY, tx_type TEXT, amount REAL, status TEXT)"
                )
                sq.execute(
                    "INSERT INTO finance_financialtransaction (id, tx_type, amount, status) VALUES (1, 'INCOME', 100000, 'CONFIRMED')"
                )
                sq.commit()
            finally:
                sq.close()

            fake_cursor = MagicMock()
            fake_cursor.__enter__ = MagicMock(return_value=fake_cursor)
            fake_cursor.__exit__ = MagicMock(return_value=False)

            fake_conn = MagicMock()
            fake_conn.vendor = "mysql"
            fake_conn.settings_dict = {
                "NAME": "test_kmg_ci",
                "HOST": "127.0.0.1",
                "PORT": "3306",
                "USER": "kmg",
            }
            fake_conn.cursor.return_value = fake_cursor

            def base_fetchone():
                sql = fake_cursor.execute.call_args[0][0]
                if "SELECT DATABASE()" in sql:
                    return ("test_kmg_ci", "8.4.13", "STRICT_TRANS_TABLES", 1, "utf8mb4", "utf8mb4_0900_ai_ci")
                if "SELECT @@FOREIGN_KEY_CHECKS" in sql:
                    return (1,)
                return (1,)

            fake_cursor.fetchone.side_effect = base_fetchone

            # 0) Execute without backup_dir rejected
            with patch("deployment.sqlite_to_mysql.connections", {"default": fake_conn}):
                rep_no_bkp = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False)
            self.assertFalse(rep_no_bkp.ok)
            self.assertIn("--backup-dir", rep_no_bkp.errors[0])

            # 1) Missing table in target
            fake_cursor.fetchall.return_value = [("finance_fundcategory",)]

            with patch("deployment.sqlite_to_mysql.connections", {"default": fake_conn}):
                rep_missing = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=bdir / "b1")
            self.assertFalse(rep_missing.ok)
            self.assertIn("thiếu bảng", rep_missing.errors[0])

            # 2) Non-empty target rejected when allow_nonempty=False
            fake_cursor.fetchall.return_value = [
                ("finance_fundcategory",),
                ("finance_financialtransaction",),
            ]
            with patch("deployment.sqlite_to_mysql.connections", {"default": fake_conn}):
                rep_nonempty = run_sqlite_to_mysql_migration(
                    source_sqlite=src, dry_run=False, backup_dir=bdir / "b2", allow_nonempty=False
                )
            self.assertFalse(rep_nonempty.ok)
            self.assertIn("đã có dữ liệu", rep_nonempty.errors[0])

            # 3) Intentional reconciliation mismatch inside atomic forces rollback (exit with exc)
            def fetchall_mismatch():
                sql = fake_cursor.execute.call_args[0][0]
                if sql == "SHOW TABLES":
                    return [("finance_fundcategory",), ("finance_financialtransaction",)]
                if "finance_financialtransaction" in sql and "GROUP BY" in sql:
                    return [("INCOME", 999)]  # intentional finance mismatch
                return []

            fake_cursor.fetchall.side_effect = fetchall_mismatch
            atomic_cm = MagicMock()
            with (
                patch("deployment.sqlite_to_mysql.connections", {"default": fake_conn}),
                patch("deployment.sqlite_to_mysql.transaction.atomic", return_value=atomic_cm),
            ):
                rep_abort = run_sqlite_to_mysql_migration(
                    source_sqlite=src, dry_run=False, backup_dir=bdir / "b3", allow_nonempty=True
                )
            self.assertFalse(rep_abort.ok)
            self.assertIsNotNone(atomic_cm.__exit__.call_args[0][0])

            # 4) Full execute happy path with backup & reconciliation
            def fetchall_side_effect():
                sql = fake_cursor.execute.call_args[0][0]
                if sql == "SHOW TABLES":
                    return [("finance_fundcategory",), ("finance_financialtransaction",)]
                if "finance_financialtransaction" in sql and "GROUP BY" in sql:
                    return [("INCOME", 100000)]
                return []

            def fetchone_side_effect():
                sql = fake_cursor.execute.call_args[0][0]
                if "SELECT DATABASE()" in sql:
                    return ("test_kmg_ci", "8.4.13", "STRICT_TRANS_TABLES", 1, "utf8mb4", "utf8mb4_0900_ai_ci")
                if "LEFT JOIN" in sql:
                    return (0,)
                if "MIN(id)" in sql:
                    return (1, 1)
                return (1,)

            fake_cursor.fetchall.side_effect = fetchall_side_effect
            fake_cursor.fetchone.side_effect = fetchone_side_effect

            with (
                patch("deployment.sqlite_to_mysql.connections", {"default": fake_conn}),
                patch("deployment.sqlite_to_mysql.transaction.atomic"),
            ):
                rep_ok = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=bdir,
                    allow_nonempty=True,
                )
            self.assertTrue(rep_ok.ok, rep_ok.errors)
            self.assertTrue(any(bdir.glob("*.sqlite3")))
            self.assertEqual(_target_finance_totals(fake_conn), {"INCOME": 100000})
            self.assertEqual(_check_target_orphans(fake_conn), {})

    def test_mysql_dry_run_schema_collation_varchar_and_unique_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "dry.sqlite3"
            sq = sqlite3.connect(str(src))
            try:
                sq.execute("CREATE TABLE finance_fundcategory (id INTEGER PRIMARY KEY, code TEXT, name TEXT)")
                sq.execute("INSERT INTO finance_fundcategory (id, code, name) VALUES (1, 'TOOLONGCODE', 'A')")
                sq.execute("INSERT INTO finance_fundcategory (id, code, name) VALUES (2, 'TOOLONGCODE', 'B')")
                sq.commit()
            finally:
                sq.close()

            fake_cursor = MagicMock()
            fake_cursor.__enter__ = MagicMock(return_value=fake_cursor)
            fake_cursor.__exit__ = MagicMock(return_value=False)

            def fetchall_side_effect():
                sql = fake_cursor.execute.call_args[0][0]
                if sql == "SHOW TABLES":
                    return [("finance_fundcategory",)]
                if sql == "SHOW TABLE STATUS":
                    return [("finance_fundcategory",) + ("",) * 13 + ("latin1_swedish_ci",)]
                if "SHOW COLUMNS" in sql:
                    return [
                        ("id", "bigint", "NO", "PRI", None, "auto_increment"),
                        ("code", "varchar(5)", "NO", "UNI", None, ""),
                        ("name", "varchar(100)", "NO", "", None, ""),
                        ("extra_req", "varchar(20)", "NO", "", None, ""),
                    ]
                return []

            def dry_fetchone():
                sql = fake_cursor.execute.call_args[0][0]
                if "SELECT DATABASE()" in sql:
                    return ("test_kmg_ci", "8.4.13", "STRICT_TRANS_TABLES", 1, "utf8mb4", "utf8mb4_0900_ai_ci")
                return (1,)

            fake_cursor.fetchall.side_effect = fetchall_side_effect
            fake_cursor.fetchone.side_effect = dry_fetchone
            fake_conn = MagicMock()
            fake_conn.vendor = "mysql"
            fake_conn.settings_dict = {
                "NAME": "test_kmg_ci",
                "HOST": "127.0.0.1",
                "PORT": "3306",
                "USER": "kmg",
            }
            fake_conn.cursor.return_value = fake_cursor

            with patch("deployment.sqlite_to_mysql.connections", {"default": fake_conn}):
                rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)

            self.assertFalse(rep.ok)
            joined = "\n".join(rep.errors)
            self.assertIn("latin1_swedish_ci", joined)
            self.assertIn("VARCHAR(5)", joined)
            self.assertIn("UNIQUE", joined)


class MysqlBackupSecurityTests(TestCase):
    def test_backup_refuses_overwrite_and_restore_checks_keys_and_nonempty_dirs(self):
        from deployment import backup_restore as compose_backups
        from deployment import dr_checks, mysql_backup, volume_archive

        key_env = {key: f"{key}-synthetic-" + "x" * 32 for key in compose_backups.KEYS}
        wrong_env = key_env | {"CHAT_MASTER_KEK": "different-synthetic-key-" + "y" * 32}

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            backup_dir = root / "backup"
            source, target = root / "source", root / "target"
            for base in (source, target):
                (base / "media").mkdir(parents=True)
                (base / "private_vault").mkdir()
            datadir = root / "mysql-data"
            datadir.mkdir()
            (source / "media" / "a.txt").write_text("ok", encoding="utf-8")
            source_uuid = "00000000-0000-4000-a000-000000000000"
            target_uuid = "00000000-0000-4000-a000-000000000001"
            states = {"web": True}
            writers = mysql_backup.WriterMaintenance(
                lambda: states, lambda service: states.update({service: False}),
                lambda service: states.update({service: True}),
            )
            backup_args = {
                "destination": backup_dir, "db_name": "kmg", "db_user": "fixture", "db_password": "",
                "source_server_uuid": source_uuid, "storage_root": source, "media_root": source / "media",
                "vault_root": source / "private_vault", "key_env": key_env, "maintenance": True, "writers": writers,
            }
            restore_args = {
                "source_dir": backup_dir, "target_db": "test_kmg_dr_fixture", "db_user": "fixture", "db_password": "",
                "target_server_uuid": target_uuid, "storage_root": target, "target_media": target / "media",
                "target_vault": target / "private_vault", "state_dir": root / "receipt",
                "key_env": key_env, "isolated_target": True,
            }

            def snapshot(connection, roots, *, timeout):
                return ({
                    "tables": {name: {"rows": 0, "sha256": "a" * 64, "ddl_sha256": "b" * 64}
                               for name in dr_checks.supported_tables()},
                    "foreign_keys": 255, "references": 0,
                    "storage": {kind: volume_archive.storage_inventory(path) for kind, path in roots.items()},
                }, 1024)

            def fake_client(binary, config, options, **streams):
                if binary == "mysqldump":
                    self.assertEqual(states, {"web": False})
                    streams["stdout"].write(b"-- synthetic SQL\n")
                else:
                    self.assertEqual(streams["stdin"].read(), b"-- synthetic SQL\n")

            with (
                patch.object(dr_checks, "connect", return_value=MagicMock()) as connect,
                patch.object(dr_checks, "mysql_identity", side_effect=lambda conn, name, uuid: (
                    {"database": name, "server_uuid": uuid, "version": "8.4.13"}, datadir,
                )),
                patch.object(dr_checks, "fetch", return_value=((1,),)),
                patch.object(dr_checks, "require_empty_database") as empty_db,
                patch.object(dr_checks, "snapshot", side_effect=snapshot),
                patch.object(mysql_backup, "_mysql_command", side_effect=fake_client) as client,
            ):
                mysql_backup.create_mysql_backup(**backup_args)
                self.assertEqual(states, {"web": True})
                with self.assertRaises(FileExistsError):
                    mysql_backup.create_mysql_backup(**backup_args)
                client.assert_called_once()
                connect.reset_mock()
                marker = target / "media" / "existing.txt"
                marker.write_text("busy", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "keys differ"):
                    mysql_backup.restore_mysql_backup(**(restore_args | {"key_env": wrong_env}))
                with self.assertRaisesRegex(ValueError, "empty storage"):
                    mysql_backup.restore_mysql_backup(**restore_args)
                self.assertEqual(marker.read_text(encoding="utf-8"), "busy")
                marker.unlink()
                with self.assertRaisesRegex(ValueError, "configured recovery storage root"):
                    mysql_backup.restore_mysql_backup(**(restore_args | {"target_vault": target / "media" / "nested"}))
                connect.assert_not_called()
                restored = mysql_backup.restore_mysql_backup(**restore_args)
                empty_db.assert_called_once()
                self.assertEqual(client.call_count, 2)
            self.assertEqual(restored["source_db"]["database"], "kmg")
            self.assertEqual((target / "media" / "a.txt").read_text(encoding="utf-8"), "ok")


class SqliteBackupGuardAndNaturalKeyTests(TestCase):
    def test_migration_source_opens_read_only_with_uri_characters(self):
        from deployment.sqlite_to_mysql import _open_sqlite_readonly

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "test #snapshot.sqlite3"
            writer = sqlite3.connect(source)
            try:
                writer.execute("CREATE TABLE source (id INTEGER)")
                writer.commit()
            finally:
                writer.close()
            reader = _open_sqlite_readonly(source)
            try:
                self.assertEqual(reader.execute("SELECT COUNT(*) FROM source").fetchone()[0], 0)
                with self.assertRaises(sqlite3.OperationalError):
                    reader.execute("INSERT INTO source VALUES (1)")
            finally:
                reader.close()

    def test_dry_run_reports_unreadable_source_and_sqlite_fk_violations(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "source.sqlite3"
            conn = sqlite3.connect(src)
            try:
                conn.executescript(
                    "PRAGMA foreign_keys = OFF;"
                    "CREATE TABLE parent (id INTEGER PRIMARY KEY);"
                    "CREATE TABLE child (parent_id INTEGER REFERENCES parent(id));"
                    "INSERT INTO child (parent_id) VALUES (99);"
                )
            finally:
                conn.close()

            with patch(
                "deployment.sqlite_to_mysql._open_sqlite_readonly",
                side_effect=sqlite3.OperationalError("test: source unavailable"),
            ):
                unreadable = run_sqlite_to_mysql_migration(source_sqlite=src)
            self.assertFalse(unreadable.ok)
            self.assertEqual(unreadable.failed_stage, "SOURCE_READONLY")
            self.assertEqual(unreadable.error_type, "OperationalError")
            self.assertEqual(unreadable.target_rows, {})

            invalid = run_sqlite_to_mysql_migration(source_sqlite=src)
            self.assertFalse(invalid.ok)
            self.assertEqual(invalid.failed_stage, "SOURCE_INTEGRITY")
            self.assertIn("foreign_key_check", invalid.errors[0])
            self.assertEqual(invalid.target_rows, {})

    def test_backup_inside_repo_rejected_and_session_excluded(self):
        from deployment.sqlite_to_mysql import (
            REPO_ROOT,
            _remap_natural_key_columns,
            backup_sqlite_source,
        )

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "g.sqlite3"
            sq = sqlite3.connect(str(src))
            try:
                sq.execute("CREATE TABLE django_session (session_key TEXT PRIMARY KEY, session_data TEXT, expire_date TEXT)")
                sq.execute("INSERT INTO django_session VALUES ('k1', 'd1', '2026-12-01')")
                sq.commit()
            finally:
                sq.close()

            with self.assertRaisesRegex(ValueError, "trong repository"):
                backup_sqlite_source(src, REPO_ROOT / "tmp_forbidden_backup")

            rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertIn("django_session", rep.excluded_tables)
            self.assertNotIn("django_session", rep.source_rows)

        remapped = _remap_natural_key_columns(
            "accounts_user_user_permissions",
            ["id", "user_id", "permission_id"],
            [1, 10, 55],
            ct_map={},
            perm_map={55: 99},
        )
        self.assertEqual(remapped, [1, 10, 99])


import unittest
from django.db import connection
from django.test import TransactionTestCase


@unittest.skipUnless(connection.vendor == "mysql", "Requires live MySQL 8.4 (CI test-mysql-redis)")
class RealMySqlMigrationIntegrationTests(TransactionTestCase):
    def test_real_mysql_dry_run_and_execute_rollback_on_mismatch(self):
        from django.utils import timezone
        from finance.models import FundCategory

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src = tmp_dir / "ci_src.sqlite3"
            now_str = timezone.now().strftime("%Y-%m-%d %H:%M:%S.%f")
            sq = sqlite3.connect(str(src))
            try:
                sq.execute(
                    "CREATE TABLE finance_fundcategory ("
                    "id INTEGER PRIMARY KEY, code TEXT, name TEXT, tx_type TEXT, "
                    "description TEXT, is_active INTEGER, display_order INTEGER, created_at TEXT)"
                )
                sq.execute(
                    "INSERT INTO finance_fundcategory "
                    "(id, code, name, tx_type, description, is_active, display_order, created_at) "
                    "VALUES (9901, 'CI_CAT', 'CI Quỹ 🎸', 'INCOME', '', 1, 1, ?)",
                    (now_str,),
                )
                sq.commit()
            finally:
                sq.close()

            dry_rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertTrue(dry_rep.ok, dry_rep.errors)
            self.assertEqual(dry_rep.mysql_schema_status, "VERIFIED")
            self.assertEqual(dry_rep.source_rows.get("finance_fundcategory"), 1)
            self.assertEqual(FundCategory.objects.count(), 0)

            # Kiểm chứng rollback thật SAU KHI đã INSERT vào MySQL
            writes_seen = {}

            def inject_after_insert(conn, report):
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) FROM `finance_fundcategory` WHERE id = 9901")
                    writes_seen["inside_tx_count"] = int(cur.fetchone()[0])
                raise RuntimeError("Simulated failure after INSERT")

            with patch("deployment.sqlite_to_mysql._post_write_verification_hook", side_effect=inject_after_insert):
                exec_err = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=tmp_dir / "bkp",
                    allow_nonempty=False,
                )
            self.assertEqual(writes_seen.get("inside_tx_count"), 1)
            self.assertFalse(exec_err.ok)
            self.assertTrue(exec_err.post_rollback_verified)
            self.assertEqual(FundCategory.objects.count(), 0)

            # Thực thi thành công thật vào MySQL 8.4
            exec_ok = run_sqlite_to_mysql_migration(
                source_sqlite=src,
                dry_run=False,
                backup_dir=tmp_dir / "bkp2",
                allow_nonempty=False,
            )
            self.assertTrue(exec_ok.ok, exec_ok.errors)
            self.assertEqual(FundCategory.objects.filter(pk=9901, name="CI Quỹ 🎸").count(), 1)
