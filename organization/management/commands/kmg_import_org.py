"""Kiểm tra và nhập dữ liệu tổ chức KMG từ CSV/XLSX vào đích cách ly."""
import getpass
import json
import sys
from contextlib import ExitStack
from pathlib import Path

from django.contrib.auth import authenticate
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from organization.importers import ImportReport, RowError, SUPPORTED_KINDS, _target_identity, run_org_import


class Command(BaseCommand):
    help = "Dry-run nhập dữ liệu tổ chức. Thực thi cần --execute và token từ báo cáo đã duyệt."

    def add_arguments(self, parser):
        parser.add_argument("--kind", required=True, choices=SUPPORTED_KINDS)
        parser.add_argument("--file", required=True)
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--execute", action="store_true")
        mode.add_argument("--dry-run", action="store_true")
        parser.add_argument("--approval", default="", help="Token từ dry-run được người vận hành phê duyệt")
        parser.add_argument("--update-existing", action="store_true")
        parser.add_argument("--approve-by", default="", help="Tài khoản xác thực trực tiếp cho lô bổ nhiệm")
        parser.add_argument("--report-json", default="")

    def handle(self, *args, **options):
        with ExitStack() as stack:
            destination = options["report_json"]
            output = None
            if destination:
                path = Path(destination)
                if path.resolve() == Path(options["file"]).resolve():
                    raise CommandError("REPORT_PATH_CONFLICT")
                try:
                    output = stack.enter_context(path.open("x", encoding="utf-8"))
                except OSError:
                    raise CommandError("REPORT_WRITE_FAILED") from None
            kind = options["kind"]
            actor = None
            auth_error = "APPROVER_REQUIRED"
            if kind == "appointments" and options["approve_by"] and sys.stdin.isatty():
                try:
                    _target_identity()
                    password = getpass.getpass("Mật khẩu tài khoản phê duyệt: ")
                    if password:
                        actor = authenticate(username=options["approve_by"], password=password)
                except RowError as exc:
                    auth_error = exc.code
                except DatabaseError:
                    auth_error = "TARGET_IDENTITY_UNVERIFIED"
                except (EOFError, OSError):
                    pass
            if kind == "appointments" and actor is None:
                report = ImportReport(kind, not options["execute"])
                report.add_error(0, auth_error)
            else:
                report = run_org_import(
                    kind=kind, file_path=options["file"], dry_run=not options["execute"],
                    update_existing=options["update_existing"], approval_token=options["approval"],
                    approve_by_username=options["approve_by"], actor=actor,
                )
            payload = json.dumps(report.as_dict(), ensure_ascii=False, indent=2)
            if output:
                output.write(payload)
            else:
                self.stdout.write(payload)
            if not report.ok:
                raise CommandError("IMPORT_VALIDATION_FAILED")
