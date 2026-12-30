"""Nạp danh sách thành viên CLB vào hồ sơ chạy riêng trên máy.

Tệp nguồn là CSV có cột "Họ và tên" và "Ban". Lệnh chỉ đọc hai cột đó: số tiền, trạng thái nộp và miễn quỹ
trong bảng tính không được đưa vào, mọi người bắt đầu ở trạng thái chưa nộp.
"""
import csv
import secrets
from collections import Counter
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import AccountStatus, AuditLog, Role, User
from events.templatetags.ui import vnd
from finance import dues
from finance.models import FundDue, FundPeriod
from finance.services import bootstrap_finance_categories
from organization.departments import vn_slug
from organization.models import (
    ClubMembership, Department, DepartmentMembership, LifecycleEventType,
)
from organization.services import (
    GovernanceError, _generate_next_member_code, bootstrap_organization_catalog, record_lifecycle_event,
)
from organization.sync import mirror_department, mirror_membership

NAME, UNITS = "Họ và tên", ("Ban", "Ban / Bộ phận")
EXECUTIVE = "ban-chu-nhiem"
NO_UNIT = {"", "vo-gia-cu", "chua-co-ban"}


def _clean(text) -> str:
    return " ".join((text or "").split())


def read_roster(path: Path) -> list[tuple[str, str]]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            columns = {_clean(name).casefold(): name for name in reader.fieldnames or []}
            name = columns.get(NAME.casefold())
            unit = next((columns[key.casefold()] for key in UNITS if key.casefold() in columns), None)
            if not name or not unit:
                raise CommandError(f'Tệp cần cột "{NAME}" và cột "Ban".')
            return [(_clean(row[name]), _clean(row[unit])) for row in reader if _clean(row[name])]
    except (OSError, UnicodeError, csv.Error) as exc:
        raise CommandError(f"Không đọc được tệp danh sách: {type(exc).__name__}.") from exc


class Command(BaseCommand):
    help = "Nạp họ tên và Ban của thành viên vào hồ sơ CLB trên máy, không nạp số tiền đã đóng."

    def add_arguments(self, parser):
        parser.add_argument("--file", required=True)
        parser.add_argument("--accounts-file", required=True, help="Nơi ghi tài khoản quản trị, nằm ngoài mã nguồn.")
        parser.add_argument("--period", default="Năm học 2026-2027")
        parser.add_argument("--amount", type=int, default=50_000)
        parser.add_argument("--starts-on", type=date.fromisoformat, default=None)

    def handle(self, *args, **options):
        """Kiểm tra môi trường và đường dẫn tệp trước, sau đó mới nạp danh sách trong một giao dịch."""
        if not getattr(settings, "CLUB_ROSTER_ALLOWED", False):
            raise CommandError("Lệnh này chỉ chạy trong hồ sơ CLB riêng trên máy.")
        root = Path(settings.BASE_DIR).resolve()
        source, accounts = Path(options["file"]).resolve(), Path(options["accounts_file"]).resolve()
        if root in source.parents or root in accounts.parents:
            raise CommandError("Danh sách và tệp tài khoản phải nằm ngoài thư mục mã nguồn để không lọt vào Git.")
        rows = read_roster(source)
        try:
            with transaction.atomic():
                created, period = self.load(rows, accounts, options)
        except GovernanceError as exc:
            raise CommandError(str(exc)) from exc
        board = dues.board(period)
        self.stdout.write(f"Danh sách có {len(rows)} người, thêm mới {created}. Kỳ quỹ {period.name}: "
                          f"{board.members} người, mức {vnd(period.standard_amount)}đ, đã thu {vnd(board.collected)}đ.")
        for unit, count in Counter(row.due.unit for row in board.rows).items():
            self.stdout.write(f"  {unit}: {count}")

    def load(self, rows, accounts, options):
        """Nạp từng thành viên theo Ban, rồi mở kỳ thu quỹ với mức nộp chuẩn; không ghi khoản nộp nào."""
        bootstrap_organization_catalog()
        bootstrap_finance_categories()
        units = {vn_slug(d.name): d for d in Department.objects.filter(is_active=True)}
        for number, (_, unit) in enumerate(rows, 2):
            if vn_slug(unit) not in {*units, *NO_UNIT, EXECUTIVE}:
                raise CommandError(f'Dòng {number}: không có Ban nào tên "{unit}".')
        admin = self.admin(accounts)
        # Hai người có thể trùng họ tên, nên so số lượng thay vì bỏ qua tên đã có.
        existing = Counter(ClubMembership.objects.values_list("user__full_name", flat=True))
        created, executives = 0, []
        for full_name, unit in rows:
            if existing[full_name]:
                existing[full_name] -= 1
                continue
            user = self.member(admin, full_name, units.get(vn_slug(unit)))
            created += 1
            if vn_slug(unit) == EXECUTIVE:
                executives.append(user)
        period = FundPeriod.objects.filter(name__iexact=options["period"]).first()
        if period:
            dues.sync_members(admin, period)
        else:
            period = dues.open_period(admin, name=options["period"], standard_amount=options["amount"], starts_on=options["starts_on"])
        # Danh sách không ghi ai là Chủ nhiệm, ai là Phó, nên chỉ xếp nhóm trong kỳ quỹ và không cấp quyền cho ai.
        FundDue.objects.filter(period=period, member__in=executives).update(is_executive=True)
        # Trang giới thiệu, tuyển thành viên và công việc còn đọc bảng Ban cũ. Chép cả người nạp từ những lần trước.
        for department in units.values():
            mirror_department(department)
        for row in DepartmentMembership.objects.select_related("user", "department"):
            mirror_membership(row.user, row.department)
        AuditLog.write(admin, "Nạp danh sách thành viên", period.name, f"{len(rows)} dòng, thêm {created} người")
        return created, period

    @staticmethod
    def admin(accounts: Path) -> User:
        admin = User.objects.filter(is_superuser=True).order_by("pk").first()
        if admin is None:
            password = secrets.token_urlsafe(15)
            admin = User.objects.create_superuser(
                "quantri", password=password, full_name="Quản trị hệ thống", account_status=AccountStatus.ACTIVE)
            accounts.write_text(f"Hồ sơ CLB trên máy này\nTài khoản: quantri\nMật khẩu: {password}\n", encoding="utf-8")
        return admin

    @staticmethod
    def member(admin: User, full_name: str, department: Department | None) -> User:
        """Tạo một thành viên từ danh sách, chưa có mật khẩu và ghi chú rõ các thông tin còn thiếu."""
        base = vn_slug(full_name).replace("-", ".") or "thanh.vien"
        username, number = base, 2
        while User.objects.filter(username=username).exists():
            username, number = f"{base}.{number}", number + 1
        user = User(username=username, full_name=full_name, role=Role.MEMBER, account_status=AccountStatus.UNVERIFIED)
        user.set_unusable_password()
        user.save()
        ClubMembership.objects.create(user=user, member_code=_generate_next_member_code(), primary_department=department)
        if department:
            DepartmentMembership.objects.create(user=user, department=department)
        record_lifecycle_event(
            user=user, event_type=LifecycleEventType.APPROVED_CLUB, department=department, title="Nhập từ danh sách CLB",
            note="Danh sách không có ngày gia nhập, email và MSSV; cần bổ sung sau.", actor=admin, metadata={})
        return user
