"""Regression tests for SQL-TASK-02. All source rows are synthetic."""
from contextlib import contextmanager
import csv
from io import StringIO
import json
from pathlib import Path
import re
import tempfile
from unittest.mock import patch
import zipfile

from django.apps import apps
from django.core.management import call_command, CommandError
from django.db import connection, IntegrityError
from django.test import TestCase, override_settings

from accounts.models import AccountStatus, User
from organization.importers import HEADERS, _target_identity, RowError, run_org_import
from organization.models import (
    Appointment, ClubMembership, Department, DepartmentMembership, MemberLifecycleEvent, UserSkill,
)
from organization.services import bootstrap_organization_catalog, record_lifecycle_event


class OperationalDataReadinessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        bootstrap_organization_catalog()

    @contextmanager
    def source(self, headers, rows):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.csv"
            self.write_source(path, headers, rows)
            yield path

    @staticmethod
    def write_source(path, headers, rows):
        with path.open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(headers)
            writer.writerows(rows)

    def approve(self, path, kind="members", **options):
        preview = run_org_import(kind=kind, file_path=path, **options)
        self.assertTrue(preview.ok, preview.errors)
        self.assertTrue(preview.approval_token)
        return preview.approval_token

    def test_dry_run_reads_only_and_preserves_text_identifiers(self):
        headers = ["username", "full_name", "mssv", "phone", "member_code", "joined_at"]
        with self.source(headers, [["syn_case", "Người mẫu 🎸", "000123", "0900000001", "00007", "2026-02-03"]]) as path:
            statements = []

            def observe(execute, sql, params, many, context):
                statements.append(sql.strip().upper())
                return execute(sql, params, many, context)

            original = path.read_bytes()
            with connection.execute_wrapper(observe):
                preview = run_org_import(kind="members", file_path=path)
            self.assertTrue(preview.ok, preview.errors)
            self.assertEqual(preview.planned["created"], 1)
            self.assertEqual(preview.created, 0)
            self.assertEqual(list(path.parent.iterdir()), [path])
            self.assertEqual(path.read_bytes(), original)
            self.assertFalse(any(sql.startswith(("INSERT", "UPDATE", "DELETE", "REPLACE", "ALTER", "CREATE"))
                                 for sql in statements))
            self.assertFalse(User.objects.filter(username="syn_case").exists())
            result = run_org_import(kind="members", file_path=path, dry_run=False, approval_token=preview.approval_token)
            self.assertTrue(result.ok, result.errors)
            self.assertEqual((result.created, result.reconciled), (1, 1))
            obj = User.objects.get(username="syn_case")
            self.assertEqual((obj.mssv, obj.phone, obj.club_membership.member_code), ("000123", "0900000001", "00007"))
            self.assertEqual(obj.full_name, "Người mẫu 🎸")
            self.assertEqual(obj.account_status, AccountStatus.UNVERIFIED)
            self.assertFalse(obj.has_usable_password())
            updated_token = self.approve(path)
            again = run_org_import(kind="members", file_path=path, dry_run=False, approval_token=updated_token)
            self.assertEqual((again.created, again.skipped), (0, 1))
            self.assertEqual(MemberLifecycleEvent.objects.filter(user=obj).count(), 1)

    def test_source_and_target_drift_require_new_approval(self):
        headers = ["username", "full_name", "joined_at"]
        rows = [["syn_drift", "Người mẫu", "2026-01-01"]]
        with self.source(headers, rows) as path:
            missing = run_org_import(kind="members", file_path=path, dry_run=False)
            self.assertEqual(missing.errors[0]["code"], "APPROVAL_REQUIRED")
            token = self.approve(path)
            invalid = run_org_import(kind="members", file_path=path, dry_run=False, approval_token="invalid")
            self.assertEqual(invalid.errors[0]["code"], "INVALID_APPROVAL")
            self.write_source(path, headers, [["syn_drift", "Nội dung mới", "2026-01-01"]])
            self.assertEqual(run_org_import(kind="members", file_path=path, dry_run=False,
                                            approval_token=token).errors[0]["code"], "STALE_APPROVAL")
            self.write_source(path, headers, rows)
            Department.objects.create(code="SYN_DRIFT", name="Ban mẫu", slug="syn-drift")
            self.assertEqual(run_org_import(kind="members", file_path=path, dry_run=False,
                                            approval_token=token).errors[0]["code"], "STALE_APPROVAL")
            self.assertFalse(User.objects.filter(username="syn_drift").exists())

    def test_database_failure_after_write_rolls_back_entire_batch_and_redacts(self):
        rows = [["syn_first", "Mẫu 1", "2026-01-01"], ["syn_second", "Mẫu 2", "2026-01-01"]]
        with self.source(["username", "full_name", "joined_at"], rows) as path:
            approval = self.approve(path)
            def fail_second(**kwargs):
                if kwargs["user"].username == "syn_second":
                    self.assertTrue(User.objects.filter(username="syn_first").exists())
                    self.assertTrue(ClubMembership.objects.filter(user__username="syn_second").exists())
                    raise IntegrityError("sensitive synthetic canary: 0900000001")
                return record_lifecycle_event(**kwargs)
            with patch("organization.importers.record_lifecycle_event", side_effect=fail_second):
                report = run_org_import(kind="members", file_path=path, dry_run=False, approval_token=approval)
            self.assertEqual(report.rolled_back, 1)
            self.assertEqual(report.attempted, 2)
            self.assertEqual(report.created, 0)
            self.assertEqual(report.errors, [{"row": 3, "field": "", "code": "IMPORT_REJECTED"}])
            self.assertNotIn("0900000001", json.dumps(report.as_dict()))
            self.assertFalse(User.objects.filter(username__in=["syn_first", "syn_second"]).exists())
            self.assertFalse(ClubMembership.objects.filter(user__username__in=["syn_first", "syn_second"]).exists())

    def test_cli_redacts_bad_values_and_exits_nonzero(self):
        headers = ["username", "full_name", "email", "joined_at"]
        with self.source(headers, [["syn_test", "Mẫu", "synthetic-secret", "2026-01-01"]]) as path:
            target = StringIO()
            with self.assertRaisesRegex(CommandError, "IMPORT_VALIDATION_FAILED"):
                call_command("kmg_import_org", kind="members", file=str(path), stdout=target)
            payload = json.loads(target.getvalue())
            self.assertEqual(payload["errors"], [{"row": 2, "field": "email", "code": "INVALID_FORMAT"}])
            self.assertNotIn("synthetic-secret", target.getvalue())
            with self.assertRaisesRegex(CommandError, "REPORT_PATH_CONFLICT"):
                call_command("kmg_import_org", kind="members", file=str(path), report_json=str(path), stdout=target)
            report = path.parent / "report.json"
            with self.assertRaisesRegex(CommandError, "IMPORT_VALIDATION_FAILED"):
                call_command("kmg_import_org", kind="members", file=str(path), report_json=str(report))
            self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["rejected"], 1)
            with self.assertRaisesRegex(CommandError, "REPORT_WRITE_FAILED"):
                call_command("kmg_import_org", kind="members", file=str(path), report_json=str(report))
            with self.assertRaisesRegex(CommandError, "IMPORT_VALIDATION_FAILED"):
                call_command("kmg_import_org", kind="appointments", file=str(path), stdout=StringIO())

    def test_headers_formats_duplicates_and_missing_values_fail_closed(self):
        for headers, rows, code in [
            (["username", "username"], [["syn_a", "syn_b"]], "DUPLICATE_OR_EMPTY_HEADER"),
            (["username", "new_column"], [["syn_a", "1"]], "UNKNOWN_HEADER"),
            (["username"], [["syn_a", "unexpected"]], "EXTRA_CELL"),
            (["username"], [["=formula"]], "FORMULA_UNSUPPORTED"),
            (["username", "full_name", "joined_at"], [["syn_a", "Mẫu", "2026-02-30"]], "INVALID_ISO_DATE"),
            (["username", "full_name", "joined_at"], [["syn_a", "Mẫu", ""]], "REQUIRED"),
            (["username", "full_name", "joined_at"], [["syn_a", "Mẫu", "2026-01-01"]] * 2, "DUPLICATE"),
            (["username", "full_name", "role"], [["syn_a", "Mẫu", "ADMIN"]], "INVALID_ENUM"),
            (["username", "full_name", "role"], [["syn_a", "Mẫu", "SUPERUSER"]], "INVALID_ENUM"),
        ]:
            with self.subTest(code=code), self.source(headers, rows) as path:
                result = run_org_import(kind="members", file_path=path)
                self.assertEqual(result.errors[0]["code"], code)
                self.assertFalse(result.approval_token)
                self.assertFalse(User.objects.filter(username="syn_a").exists())

    def test_excel_formula_and_numeric_identifier_are_rejected(self):
        template = Path("docs/database/data_readiness/templates/members.xlsx")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "bad.xlsx"
            base = (
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>mssv</t></is></c></row>'
                '<row r="2"><c r="A2">{}</c></row></sheetData></worksheet>'
            )
            for cell, code in [("<f>1+1</f><v>2</v>", "FORMULA_UNSUPPORTED"), ("<v>123</v>", "TEXT_CELL_REQUIRED")]:
                with self.subTest(code=code), zipfile.ZipFile(target, "w") as workbook:
                    workbook.writestr("xl/worksheets/sheet1.xml", base.format(cell))
                self.assertEqual(run_org_import(kind="members", file_path=target).errors[0]["code"], code)
            Department.objects.create(code="SYN_TEMPLATE", name="Ban mẫu", slug="syn-template")
            preview = run_org_import(kind="members", file_path=template)
            self.assertTrue(preview.ok, preview.errors)

    def test_ambiguous_user_and_protected_existing_profile(self):
        user = User.objects.create_user(username="syn_one", email="syn_two@example.invalid", full_name="Mẫu")
        User.objects.create_user(username="syn_two@example.invalid")
        with self.source(["username_or_email", "event_type", "title", "occurred_at"],
                         [[user.email, "JOINED_DEPT", "Mẫu", "2026-01-01"]]) as path:
            result = run_org_import(kind="history", file_path=path)
            self.assertEqual(result.errors[0]["code"], "AMBIGUOUS_KEY")
        dept = Department.objects.first()
        with self.source(["username", "full_name", "department_code"], [[user.username, "Mẫu khác", dept.code]]) as path:
            for update in (False, True):
                token = self.approve(path, update_existing=update)
                applied = run_org_import(kind="members", file_path=path, dry_run=False, approval_token=token, update_existing=update)
                self.assertEqual(applied.updated, int(update))
                self.assertFalse(DepartmentMembership.objects.filter(user=user).exists())
        self.assertFalse(Appointment.objects.filter(user=user).exists())

    def test_target_guard_uses_isolated_settings_and_database_identity(self):
        self.assertEqual(len(_target_identity()), 64)
        with override_settings(KMG_ENV="prod"), self.assertRaisesRegex(RowError, "TARGET_NOT_ISOLATED"):
            _target_identity()
        with patch.dict(connection.settings_dict, {"NAME": "clubevent"}):
            with patch.object(connection, "cursor") as cursor:
                with self.assertRaisesRegex(RowError, "TARGET_NOT_ISOLATED"):
                    _target_identity()
                cursor.assert_not_called()
        if connection.vendor == "mysql":
            def replace_name(execute, sql, params, many, context):
                if sql.startswith("SELECT DATABASE(),"):
                    return execute("SELECT 'test_not_current', VERSION(), @@server_uuid, @@FOREIGN_KEY_CHECKS", None, many, context)
                return execute(sql, params, many, context)
            with connection.execute_wrapper(replace_name), self.assertRaisesRegex(RowError, "TARGET_IDENTITY_UNVERIFIED"):
                _target_identity()

    def test_full_schema_inventory_matches_isolated_database_and_model_registry(self):
        from django.apps import apps
        data = json.loads(Path("docs/database/data_readiness/data_source_manifest.json").read_text(encoding="utf-8"))
        targets = {table["table"] for table in data["tables"]}
        with connection.cursor() as cursor:
            tables = set(connection.introspection.table_names(cursor))
        self.assertEqual(len(targets), 135)
        self.assertEqual(len(data["tables"]), len(targets))
        self.assertEqual(targets, tables)
        self.assertEqual(targets - {"django_migrations"}, {m._meta.db_table for m in apps.get_models(include_auto_created=True)})
        self.assertEqual(set(data["canonical_models"]), {"organization.Department", "operations.ClubTask", "organization.MembershipApplication"})
        for kind, names in HEADERS.items():
            for suffix in ("csv", "xlsx"):
                from organization.importers import read_tabular_file
                rows = read_tabular_file(Path("docs/database/data_readiness/templates") / f"{kind}.{suffix}")
                self.assertEqual(set(rows[0]), set(names.split()))
                if kind in ("skills", "appointments", "history"):
                    self.assertEqual(rows[0]["username"], "syn_template_member")
                    self.assertEqual(rows[0]["username_or_email"], "syn_template_member@example.invalid")

    def test_mysql_collation_detects_duplicate_username_before_write(self):
        if connection.vendor != "mysql":
            self.skipTest("Requires MySQL 8.4 collation weights")
        with self.source(["username", "full_name", "joined_at"],
                         [["syn_le", "Mẫu A", "2026-01-01"], ["syn_lê", "Mẫu B", "2026-01-01"]]) as path:
            report = run_org_import(kind="members", file_path=path)
            self.assertEqual(report.errors, [{"row": 3, "field": "username", "code": "DUPLICATE"}])
            self.assertFalse(report.approval_token)
            self.assertFalse(User.objects.filter(username__startswith="syn_l").exists())

    def test_published_schema_file_has_every_table_and_column(self):
        text = Path("docs/sql/KMG_V8_SCHEMA.sql").read_text(encoding="utf-8")
        published = {
            name: set(re.findall(r"^  `(\w+)`", body, re.M))
            for name, body in re.findall(r"^CREATE TABLE `(\w+)` \(\n(.*?)^\)", text, re.M | re.S)
        }
        self.assertEqual(len(published), 135)
        for model in apps.get_models(include_auto_created=True):
            columns = {field.column for field in model._meta.local_concrete_fields}
            self.assertEqual(columns, published[model._meta.db_table], model._meta.db_table)

    def test_reads_email_aliases_and_rejects_source_canonical_collision(self):
        headers = ["username", "full_name", "email", "joined_at"]
        with self.source(headers, [["syn_email", "Mẫu A", "s.y.n+test@gmail.com", "2026-01-01"],
                                   ["syn_email2", "Mẫu B", "syn@gmail.com", "2026-01-01"]]) as path:
            report = run_org_import(kind="members", file_path=path)
            self.assertEqual(report.errors, [{"row": 3, "field": "email", "code": "DUPLICATE"}])
            self.assertNotIn("syn@gmail.com", json.dumps(report.as_dict()))

    def test_disallowed_appointment_actor_cannot_authorize_a_valid_row(self):
        from organization.models import ClubMembershipStatus
        actor = User.objects.create_user(username="syn_ordinary")
        member = User.objects.create_user(username="syn_appointee")
        dept = Department.objects.first()
        ClubMembership.objects.create(user=member, member_code="SYN_APP", status=ClubMembershipStatus.ACTIVE)
        DepartmentMembership.objects.create(user=member, department=dept)
        with self.source(["username", "position_code", "department_code", "term_label"],
                         [[member.username, "DEPUTY_HEAD", dept.code, "SYN-TERM"]]) as path:
            report = run_org_import(kind="appointments", file_path=path, actor=actor)
            self.assertEqual(report.errors, [{"row": 2, "field": "position_code", "code": "APPROVER_FORBIDDEN"}])
            self.assertFalse(report.approval_token)
            self.assertFalse(Appointment.objects.filter(user=member).exists())
            actor.is_locked = True
            actor.save(update_fields=["is_locked"])
            denied = run_org_import(kind="appointments", file_path=path, actor=actor)
            self.assertEqual(denied.errors[0]["code"], "APPROVER_REQUIRED")

    def test_bad_xlsx_package_and_multiple_sheets_return_safe_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.xlsx"
            path.write_bytes(b"not a zip file")
            self.assertEqual(run_org_import(kind="members", file_path=path).errors[0]["code"], "INVALID_SOURCE")
            with zipfile.ZipFile(path, "w") as book:
                for index in (1, 2):
                    book.writestr(f"xl/worksheets/sheet{index}.xml", "<worksheet/>")
            self.assertEqual(run_org_import(kind="members", file_path=path).errors[0]["code"], "ONE_WORKSHEET_REQUIRED")

    def assert_paired_user_identifiers(self, kind, model, headers, values, **options):
        target = User.objects.create_user(username="syn_pair", email="syn_pair@example.invalid")
        other = User.objects.create_user(username="syn_other", email="syn_ambiguous@example.invalid")
        User.objects.create_user(username=other.email)
        dept = Department.objects.get(code="SPECIALTY")
        ClubMembership.objects.create(user=target, member_code="SYN_PAIR", status="ACTIVE")
        DepartmentMembership.objects.create(user=target, department=dept)
        columns = headers + ["username_or_email", "username"]
        with self.source(columns, [values + [target.email, target.username]]) as path:
            for identities, field, code in (
                ([target.email, other.username], "username_or_email", "IDENTITY_CONFLICT"),
                ([target.email, "syn_missing"], "username", "NOT_FOUND"),
                ([target.email, target.email], "username", "NOT_FOUND"),
                (["syn_missing@example.invalid", target.username], "username_or_email", "NOT_FOUND"),
                ([other.email, target.username], "username_or_email", "AMBIGUOUS_KEY"),
                (["", ""], "username_or_email", "REQUIRED"),
            ):
                with self.subTest(kind=kind, identities=identities):
                    self.write_source(path, columns, [values + identities])
                    result = run_org_import(kind=kind, file_path=path, **options)
                    self.assertEqual(result.errors, [{"row": 2, "field": field, "code": code}])
                    self.assertFalse(result.approval_token)
                    self.assertEqual(result.planned["created"], 0)
                    self.assertFalse(model.objects.exists())

            self.write_source(path, columns, [
                values + [target.email, target.username],
                values + [target.email, other.username],
            ])
            rejected = run_org_import(kind=kind, file_path=path, **options)
            self.assertEqual(rejected.errors, [{"row": 3, "field": "username_or_email", "code": "IDENTITY_CONFLICT"}])
            self.assertEqual((rejected.planned["created"], rejected.created, rejected.attempted), (1, 0, 0))
            self.assertFalse(rejected.approval_token)
            self.assertFalse(model.objects.exists())

            for identifier_headers, identities in (
                (["username"], [target.username]),
                (["username"], [target.email]),
                (["username_or_email"], [target.email]),
                (["username_or_email", "username"], [target.email, ""]),
                (["username_or_email", "username"], [target.email]),
                (["username_or_email", "username"], ["", target.username]),
                (["username_or_email", "username"], [target.email, target.username]),
            ):
                with self.subTest(kind=kind, identifier_headers=identifier_headers, identities=identities):
                    self.write_source(path, headers + identifier_headers, [values + identities])
                    token = self.approve(path, kind=kind, **options)
                    self.assertFalse(model.objects.exists())
            result = run_org_import(kind=kind, file_path=path, dry_run=False, approval_token=token, **options)
            self.assertTrue(result.ok, result.errors)
            self.assertEqual((result.created, result.reconciled), (1, 1))
            self.assertEqual(model.objects.get().user_id, target.pk)

    def test_skills_requires_matching_paired_user_identifiers(self):
        self.assert_paired_user_identifiers("skills", UserSkill, ["skill_code"], ["GUITAR_ACOUSTIC"])

    def test_appointments_requires_matching_paired_user_identifiers(self):
        actor = User.objects.create_superuser(username="syn_pair_actor")
        self.assert_paired_user_identifiers(
            "appointments", Appointment, ["position_code", "department_code", "term_label"],
            ["DEPUTY_HEAD", "SPECIALTY", "SYN-PAIR"], actor=actor,
        )

    def test_history_requires_matching_paired_user_identifiers(self):
        self.assert_paired_user_identifiers(
            "history", MemberLifecycleEvent, ["event_type", "title", "occurred_at"],
            ["JOINED_DEPT", "Synthetic history", "2026-01-01"],
        )

    def test_persisted_member_and_related_field_mismatches_roll_back_entire_batch(self):
        headers = [
            "username", "full_name", "display_name", "email", "phone", "school", "affiliation", "mssv",
            "department_code", "member_code", "membership_status", "joined_at", "note",
        ]
        rows = [
            ["syn_verify_first", "Synthetic One", "First Display", "syn_one@example.invalid", "0900000002",
             "Synthetic School", "OTHER", "000012", "SPECIALTY", "SYN-ROW-1", "ACTIVE", "2026-01-01", "First note"],
            ["syn_verify_second", "Synthetic Two", "Second Display", "syn_two@example.invalid", "0900000003",
             "Synthetic School", "OTHER", "000013", "SPECIALTY", "SYN-ROW-2", "ACTIVE", "2026-01-02", "Second note"],
        ]
        models = (User, ClubMembership, DepartmentMembership, MemberLifecycleEvent)
        before = {model: model.objects.count() for model in models}
        cases = (
            (User, "full_name", "Changed name"),
            (User, "display_name", "Changed display"),
            (User, "email", "changed@example.invalid"),
            (User, "phone", "+84900000002"),
            (User, "school", "Changed school"),
            (User, "affiliation", "PUBLIC"),
            (ClubMembership, "member_code", "SYN-CHANGED"),
            (DepartmentMembership, "status", "LEFT"),
            (MemberLifecycleEvent, "note", "Changed lifecycle note"),
        )
        with self.source(headers, rows) as path:
            token = self.approve(path)
            for model, field, wrong_value in cases:
                with self.subTest(model=model.__name__, field=field):
                    def corrupt_first_row(**kwargs):
                        event = record_lifecycle_event(**kwargs)
                        if kwargs["user"].username == "syn_verify_second":
                            first = User.objects.get(username="syn_verify_first")
                            self.assertEqual(User.objects.filter(username__startswith="syn_verify_").count(), 2)
                            for related in models[1:]:
                                self.assertEqual(related.objects.filter(user__username__startswith="syn_verify_").count(), 2)
                            target = model.objects.filter(pk=first.pk) if model is User else model.objects.filter(user=first)
                            self.assertEqual(target.update(**{field: wrong_value}), 1)
                            self.assertEqual(target.values_list(field, flat=True).get(), wrong_value)
                        return event

                    with patch("organization.importers.record_lifecycle_event", side_effect=corrupt_first_row):
                        rejected = run_org_import(kind="members", file_path=path, dry_run=False, approval_token=token)
                    self.assertEqual(rejected.errors, [{"row": 2, "field": "", "code": "CONTENT_MISMATCH"}])
                    self.assertEqual((rejected.attempted, rejected.rolled_back, rejected.created, rejected.reconciled),
                                     (2, 2, 0, 0))
                    self.assertEqual({model: model.objects.count() for model in models}, before)

    def test_corruption_of_preserved_profile_field_rolls_back_update_and_creation(self):
        existing = User.objects.create_user(
            username="syn_existing", full_name="Existing", display_name="Existing display", school="Existing school",
        )
        headers = ["username", "full_name", "display_name", "school", "joined_at"]
        rows = [
            [existing.username, "Updated", "Updated display", "", ""],
            ["syn_new", "New member", "", "", "2026-01-01"],
        ]
        with self.source(headers, rows) as path:
            token = self.approve(path, update_existing=True)

            def corrupt_updated_user(**kwargs):
                event = record_lifecycle_event(**kwargs)
                self.assertEqual(User.objects.get(pk=existing.pk).full_name, "Updated")
                User.objects.filter(pk=existing.pk).update(school="Corrupted school")
                return event

            with patch("organization.importers.record_lifecycle_event", side_effect=corrupt_updated_user):
                rejected = run_org_import(
                    kind="members", file_path=path, dry_run=False, approval_token=token, update_existing=True,
                )
            self.assertEqual(rejected.errors, [{"row": 2, "field": "", "code": "CONTENT_MISMATCH"}])
            self.assertEqual((rejected.attempted, rejected.rolled_back, rejected.reconciled), (2, 2, 0))
            existing.refresh_from_db()
            self.assertEqual((existing.full_name, existing.display_name, existing.school),
                             ("Existing", "Existing display", "Existing school"))
            self.assertFalse(User.objects.filter(username="syn_new").exists())
            self.assertFalse(MemberLifecycleEvent.objects.exists())

            result = run_org_import(
                kind="members", file_path=path, dry_run=False, approval_token=token, update_existing=True,
            )
            self.assertTrue(result.ok, result.errors)
            self.assertEqual((result.created, result.updated, result.reconciled), (1, 1, 2))
            existing.refresh_from_db()
            self.assertEqual((existing.full_name, existing.display_name, existing.school),
                             ("Updated", "Updated display", "Existing school"))
            self.assertFalse(MemberLifecycleEvent.objects.filter(user=existing).exists())

    def test_source_path_size_and_governed_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic.csv"
            self.assertEqual(run_org_import(kind="members", file_path=path).errors[0]["code"], "SOURCE_UNAVAILABLE")
            path.write_bytes(b"x" * (5 * 1024 * 1024 + 1))
            self.assertEqual(run_org_import(kind="members", file_path=path).errors[0]["code"], "SOURCE_TOO_LARGE")
        headers = ["department_code", "department_name", "slug", "display_order"]
        with self.source(headers, [["SYN_A", "Mẫu", "bad slug", "1"], ["SYN_B", "Mẫu", "syn-b", "99999"]]) as path:
            result = run_org_import(kind="structure", file_path=path)
            self.assertEqual([item["code"] for item in result.errors], ["INVALID_FORMAT", "INVALID_INTEGER"])
            self.assertEqual(result.rejected, 2)
            self.assertEqual(result.created, 0)

    def test_mysql_rejects_unbound_test_name_and_nontransactional_schema(self):
        if connection.vendor != "mysql":
            self.skipTest("Requires MySQL 8.4 identity and table metadata")
        with patch.dict(connection.settings_dict, {"TEST": {"NAME": "test_wrong_scope"}}):
            with patch.object(connection, "cursor") as cursor:
                with self.assertRaisesRegex(RowError, "TARGET_NOT_ISOLATED"):
                    _target_identity()
                cursor.assert_not_called()
        with self.source(["username", "full_name", "joined_at"], [["syn_engine", "Mẫu", "2026-01-01"]]) as path:
            def inject_engine(execute, sql, params, many, context):
                if "SELECT TABLE_NAME, ENGINE" in sql:
                    return execute("SELECT 'accounts_user', 'MyISAM'", None, many, context)
                return execute(sql, params, many, context)
            with connection.execute_wrapper(inject_engine):
                result = run_org_import(kind="members", file_path=path)
            self.assertEqual(result.errors[0]["code"], "TARGET_SCHEMA_UNVERIFIED")
            self.assertFalse(result.approval_token)
            self.assertFalse(User.objects.filter(username="syn_engine").exists())

    def test_import_refuses_unverified_target_before_entering_transaction(self):
        with self.source(["username", "full_name"], [["synthetic_guard", "Mẫu"]]) as path:
            with patch.dict(connection.settings_dict, {"NAME": "clubevent"}):
                with patch("organization.importers.transaction.atomic") as transaction_open:
                    result = run_org_import(kind="members", file_path=path)
                transaction_open.assert_not_called()
            self.assertEqual(result.errors, [{"row": 0, "field": "", "code": "TARGET_NOT_ISOLATED"}])

    def test_cli_appointment_checks_target_before_authenticating(self):
        module = "organization.management.commands.kmg_import_org"
        with self.source(["username", "position_code"], [["syn_guard", "DEPUTY_HEAD"]]) as path:
            stdout = StringIO()
            with (
                patch.dict(connection.settings_dict, {"NAME": "clubevent"}),
                patch(module + ".sys.stdin.isatty", return_value=True),
                patch(module + ".getpass.getpass") as password_prompt,
                patch(module + ".authenticate") as authenticate,
                self.assertRaisesRegex(CommandError, "IMPORT_VALIDATION_FAILED"),
            ):
                call_command("kmg_import_org", kind="appointments", file=str(path),
                             approve_by="syn_guard", stdout=stdout)
            password_prompt.assert_not_called()
            authenticate.assert_not_called()
            self.assertEqual(json.loads(stdout.getvalue())["errors"][0]["code"], "TARGET_NOT_ISOLATED")
