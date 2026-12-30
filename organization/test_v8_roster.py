"""Nạp danh sách CLB: chỉ lấy họ tên và Ban, không lấy tiền, không cấp quyền, không tạo trùng."""
import io
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from accounts.models import User
from finance import dues
from finance.models import FinancialTransaction, FundPeriod, MemberContribution
from organization.models import Appointment, ClubMembership
from organizing.models import Department as LegacyDepartment

ROWS = """STT,Họ và tên,Ban / Bộ phận,Số tiền đã nộp,Trạng thái,Miễn quỹ
1,Người Mẫu Một,Ban Chủ nhiệm,50000,Đã nộp đủ,FALSE
2,Đỗ Mẫu Hai,Ban Chuyên môn,0,Miễn quỹ,TRUE
3,Người Mẫu Ba,Ban Truyền thông - Sự kiện,100000,Đã nộp đủ,FALSE
4,Người Mẫu Ba,Ban Chuyên môn,0,Chưa nộp,FALSE
5,Người Mẫu Bốn,Vô Gia Cư,0,Chưa nộp,FALSE
,,,,,
"""


@override_settings(CLUB_ROSTER_ALLOWED=True)
class ClubRosterTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source, self.accounts = Path(folder.name, "danh-sach.csv"), Path(folder.name, "tai-khoan.txt")

    def load(self, text=ROWS, **options):
        self.source.write_text(text, encoding="utf-8-sig")
        output = io.StringIO()
        call_command("load_club_roster", file=str(self.source), accounts_file=str(self.accounts), stdout=output, **options)
        return output.getvalue()

    def test_names_and_departments_are_loaded_but_never_the_money(self):
        output = self.load()
        self.assertIn("Danh sách có 5 người, thêm mới 5", output)
        self.assertNotIn("Mẫu", output)
        board = dues.board(FundPeriod.objects.get())
        self.assertEqual((board.members, board.collected, board.counts), (5, 0, {dues.UNPAID: 5}))
        self.assertEqual((MemberContribution.objects.count(), FinancialTransaction.objects.count()), (0, 0))
        self.assertEqual(sorted(row.due.unit for row in board.rows), [
            "Ban Chuyên môn", "Ban Chuyên môn", "Ban Chủ nhiệm", "Ban Truyền thông sự kiện", "Chưa có Ban"])
        self.assertTrue(User.objects.filter(username="do.mau.hai").exists())

    def test_public_pages_see_the_departments_even_after_an_older_load(self):
        for text in (ROWS, ROWS):
            self.load(text)
            self.assertEqual({d.name: d.members.count() for d in LegacyDepartment.objects.all()},
                             {"Ban Chuyên môn": 2, "Ban Truyền thông sự kiện": 1, "Ban Kỹ thuật": 0})
            LegacyDepartment.objects.all().delete()  # hồ sơ nạp trước khi có bước chép này
        self.load()
        self.assertContains(self.client.get("/gioi-thieu/"), "Các Ban của KMG")

    def test_nobody_gets_a_password_or_a_position(self):
        self.load()
        members = User.objects.filter(club_membership__isnull=False)
        self.assertFalse(any(user.has_usable_password() or user.is_staff for user in members))
        self.assertFalse(Appointment.objects.exists())
        password = self.accounts.read_text(encoding="utf-8").split("Mật khẩu: ")[1].strip()
        self.assertTrue(User.objects.get(is_superuser=True).check_password(password))

    def test_loading_again_adds_only_new_people(self):
        self.load()
        self.accounts.unlink()
        self.assertIn("Danh sách có 6 người, thêm mới 1", self.load(ROWS.replace(",,,,,", "6,Người Mẫu Năm,Ban Chuyên môn,,,")))
        self.assertEqual(ClubMembership.objects.count(), 6)
        self.assertEqual(ClubMembership.objects.filter(user__full_name="Người Mẫu Ba").count(), 2)
        self.assertEqual(dues.board(FundPeriod.objects.get()).members, 6)
        self.assertFalse(self.accounts.exists())

    def test_wrong_file_changes_nothing(self):
        for text, message in ((ROWS.replace("Vô Gia Cư", "Ban Hậu cần"), "Dòng 6"), ("Tên,Tiền\nA,1\n", "Họ và tên")):
            with self.subTest(message), self.assertRaisesMessage(CommandError, message):
                self.load(text)
        self.assertFalse(User.objects.exists() or FundPeriod.objects.exists())

    def test_only_the_private_profile_may_load_and_files_stay_out_of_the_repository(self):
        with override_settings(CLUB_ROSTER_ALLOWED=False), self.assertRaisesMessage(CommandError, "hồ sơ CLB riêng"):
            self.load()
        self.accounts = Path(settings.BASE_DIR, "tai-khoan.txt")
        with self.assertRaisesMessage(CommandError, "ngoài thư mục mã nguồn"):
            self.load()
        self.assertFalse(User.objects.exists())
