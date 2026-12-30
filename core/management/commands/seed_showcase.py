"""Dựng bộ dữ liệu trình diễn trên cơ sở dữ liệu trống."""
import contextlib
import csv
import io
import re
import secrets
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.db_guard import assert_non_production_seed_allowed
from core.showcase import Cast, Showcase, ShowcaseError, cast as casting

COMMON, ADMIN = "Mật khẩu chung", "Mật khẩu riêng của quantri"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789"


def _secret(length=14) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length)) + "-" + str(secrets.randbelow(90) + 10)


def _saved_secrets(path: Path):
    """Mật khẩu của lần dựng trước, để đặt lại dữ liệu không làm đổi mật khẩu người trình bày đã ghi nhớ."""
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    found = [re.search(rf"^{label}: (\S+)$", text, re.M) for label in (COMMON, ADMIN)]
    return tuple(m[1] for m in found) if all(found) else None


class Command(BaseCommand):
    help = "Dựng CLB giả định quanh KMG ACOUSTIC NIGHT. Chỉ chạy trên cơ sở dữ liệu trống của môi trường trình diễn."

    def add_arguments(self, parser):
        parser.add_argument("--accounts-file", required=True, help="Tệp riêng để ghi tài khoản và mật khẩu; phải nằm ngoài mã nguồn.")
        parser.add_argument("--real-names", action="store_true",
                            help="Không dùng người hư cấu: Ban Quản trị mang tên thật, vai chưa rõ ai giữ mang tên vai.")
        parser.add_argument("--names-file", help="Tệp tên thành viên thật, nằm ngoài mã nguồn. Kèm --roster để lập lần đầu.")
        parser.add_argument("--roster", help='Danh sách CLB có cột "Họ và tên" và "Ban", dùng để lập --names-file khi chưa có.')
        parser.add_argument("--show", help="Giờ diễn, dạng YYYY-MM-DDTHH:MM theo giờ Việt Nam.")

    def handle(self, *args, **options):
        assert_non_production_seed_allowed("seed_showcase")
        from django.conf import settings

        target = Path(options["accounts_file"]).resolve()
        if Path(settings.BASE_DIR).resolve() in target.parents:
            raise CommandError("Tệp tài khoản phải nằm ngoài thư mục mã nguồn để không lọt vào Git.")
        cast = self.cast(options)
        start = None
        if options["show"]:
            try:
                start = timezone.make_aware(datetime.fromisoformat(options["show"]))
            except ValueError as exc:
                raise CommandError("Giờ diễn không đúng dạng YYYY-MM-DDTHH:MM.") from exc
        password, admin_password = _saved_secrets(target) or (_secret(), _secret(18))
        try:
            with transaction.atomic(), contextlib.redirect_stdout(io.StringIO()):
                showcase = Showcase(password=password, admin_password=admin_password, show_start=start, cast=cast)
                summary = showcase.run()
        except ShowcaseError as exc:
            raise CommandError(str(exc)) from exc
        width = max(len(username) for username, _, _ in showcase.accounts)
        lines = ["TÀI KHOẢN TRÌNH DIỄN KMG. Không gửi tệp này ra ngoài, không đưa vào Git.", "",
                 f"{COMMON}: {password}", f"{ADMIN}: {admin_password}", "",
                 *(f"{username.ljust(width)}  {name}  ·  {note}" for username, name, note in showcase.accounts), ""]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n".join(lines), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(
            f"Đã dựng bộ trình diễn: {summary['active_members']} thành viên, {summary['events']} sự kiện, "
            f"{summary['tasks']} công việc. Đêm nhạc bắt đầu {summary['show']}."))
        self.stdout.write(f"Tài khoản đăng nhập nằm trong tệp {target.name} ở thư mục riêng của bản trình diễn.")

    @staticmethod
    def cast(options) -> Cast | None:
        """Bảng phân vai theo tùy chọn. Không có tùy chọn nào thì trả về None: dùng tên hư cấu để kiểm thử."""
        from django.conf import settings

        from organization.departments import vn_slug
        from organization.management.commands.load_club_roster import read_roster

        if not options["names_file"]:
            return Cast() if options["real_names"] else None
        source = Path(options["names_file"]).resolve()
        if Path(settings.BASE_DIR).resolve() in source.parents:
            raise CommandError("Tệp tên phải nằm ngoài thư mục mã nguồn để không lọt vào Git.")
        if not source.exists():
            if not options["roster"]:
                raise CommandError(f"Chưa có tệp tên {source.name} và cũng không có danh sách để lập.")
            casting.write(source, casting.assign(read_roster(Path(options["roster"])), vn_slug))
        try:
            return casting.read(source)
        except (OSError, UnicodeError, ValueError, csv.Error) as exc:
            raise CommandError(f"Không dùng được {source.name}. {exc}") from exc
