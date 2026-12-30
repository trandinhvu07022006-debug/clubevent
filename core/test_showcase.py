"""Bộ dữ liệu trình diễn: đủ tình huống, đúng quy trình, và mọi liên kết trên đó đều mở được."""
import html
import io
import re
import tempfile
from collections import deque
from pathlib import Path

from django.conf import settings
from django.core import mail
from django.core.management import CommandError, call_command
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from accounts.models import User
from core.management.commands.seed_showcase import _saved_secrets
from core.showcase import cast as casting, data
from core.showcase.clock import at
from events.models import Event, EventStatus
from finance.models import FinancialTransaction
from operations.approvals import queues
from operations.models import ClubEventProfile, ClubTask, DisciplineCase
from organization.models import (
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DepartmentTransferRequest,
)
from organization.departments import vn_slug
from pages.services import current_officers
from programs.models import DepartmentProposal
from recruitment.models import Application
from registrations.models import RefundRequest, Ticket, TicketTransfer, WaitlistEntry
from registrations.payments import refund_actions

SKIP = re.compile(r"logout|dang-xuat|/static/|/media/|^/admin|\.ics|export|csv|qr")
# Xem trang chỉ được ghi nhật ký truy cập và tùy chọn thông báo mặc định, không đổi dữ liệu nghiệp vụ.
VIEW_MAY_WRITE = {"django_session", "programs_documentaccesslog", "notifications_notificationpreference"}


class ShowcaseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.accounts = Path(cls.folder.name) / "accounts.txt"
        output = io.StringIO()
        call_command("seed_showcase", accounts_file=str(cls.accounts), stdout=output)
        cls.output = output.getvalue()
        cls.show = Event.objects.get(name=data.SHOW)

    def test_club_has_every_required_role_and_case(self):
        holders = list(Appointment.objects.filter(is_active=True).values_list("position__code", flat=True))
        for code, count in {"CHAIRMAN": 1, "VICE_CHAIRMAN": 2, "ADVISOR": 1, "DEPT_HEAD": 3, "DEPUTY_HEAD": 3}.items():
            self.assertEqual(holders.count(code), count, code)
        self.assertGreaterEqual(holders.count("CORE_MEMBER"), 3)
        self.assertEqual(Department.objects.filter(is_active=True).count(), 3)
        self.assertGreaterEqual(ClubMembership.objects.filter(status=ClubMembershipStatus.ACTIVE).count(), 30)
        self.assertEqual(DepartmentMembership.objects.filter(user__username="daban", status="ACTIVE").count(), 3)
        self.assertEqual(ClubMembership.objects.get(user__username="baoluu").standing, "LEAVE")
        self.assertEqual(ClubMembership.objects.get(user__username="chuyenban").primary_department.code, data.TECHNICAL)
        self.assertEqual(DepartmentTransferRequest.objects.get(member__username="choduyetban").status, "RELEASED")
        ending = Appointment.objects.get(user__username="pb.kythuat")
        self.assertLess(ending.ends_at, timezone.now() + timezone.timedelta(days=14))

    def test_main_show_links_every_part_of_the_workflow(self):
        profile = ClubEventProfile.objects.get(event=self.show)
        self.assertEqual(profile.approval_status, "PUBLISHED")
        self.assertEqual(profile.department_roles.count(), 3)
        self.assertEqual(DepartmentProposal.objects.get(linked_event=profile).status, "APPROVED")
        self.assertTrue(self.show.cover)
        self.assertEqual(set(self.show.staff.values_list("duty", flat=True)), {"MANAGER", "CHECKIN", "PAYMENT"})
        tickets = Ticket.objects.filter(event=self.show)
        self.assertEqual(set(tickets.values_list("status", flat=True)), {"PENDING", "CONFIRMED", "CHECKED_IN", "CANCELLED"})
        self.assertTrue(TicketTransfer.objects.filter(ticket__event=self.show, status="ACCEPTED").exists())
        for ticket in tickets.filter(status="PENDING"):
            # Hạn giữ chỗ không vượt quá giờ diễn, nên dựng dữ liệu trong ngày diễn thì hạn chính là giờ diễn
            self.assertGreaterEqual(ticket.payment_deadline, min(timezone.now() + timezone.timedelta(hours=12), ticket.event.starts_at))
        tasks = ClubTask.objects.filter(event=self.show)
        self.assertTrue(tasks.filter(workflow_status="SUBMITTED").exists())
        self.assertTrue(tasks.filter(deadline__lt=timezone.now()).exclude(workflow_status="APPROVED").exists())
        self.assertTrue(FinancialTransaction.objects.filter(club_event=profile, status="PENDING_APPROVAL").exists())

    def test_other_events_and_applications_cover_the_states(self):
        self.assertLessEqual({"PUBLISHED", "SUBMITTED", "DRAFT"},
                             set(ClubEventProfile.objects.values_list("approval_status", flat=True)))
        self.assertEqual(Event.objects.get(name=data.PAST_SHOW).status, EventStatus.DONE)
        self.assertTrue(Event.objects.filter(status=EventStatus.CANCELLED).exists())
        self.assertEqual(WaitlistEntry.objects.filter(status="WAITING").count(), 3)
        self.assertEqual(set(Application.objects.values_list("status", flat=True)),
                         {"PENDING", "NEED_INFO", "INTERVIEW", "RESERVE", "ACCEPTED", "REJECTED", "WITHDRAWN"})

    def test_refund_and_conduct_screens_have_work_waiting(self):
        done, waiting = RefundRequest.objects.order_by("pk")
        self.assertEqual((done.status, waiting.status), ("DONE", "REQUESTED"))
        self.assertEqual(len({done.checked_by_id, done.approved_by_id, done.executed_by_id}), 3)
        treasurer, chair = (User.objects.get(username=name) for name in ("thuquy", "chunhiem"))
        self.assertIn("check", refund_actions(treasurer, waiting))
        waiting_for_chair = {queue.key for queue in queues(chair) if queue.count}
        self.assertLessEqual({"discipline", "appeals"}, waiting_for_chair)

    def test_ticket_counters_match_the_tickets(self):
        for kind in self.show.ticket_types.all():
            self.assertEqual(kind.sold, kind.tickets.exclude(status="CANCELLED").count(), kind.name)

    def test_new_bookings_use_the_normal_hold_while_seeded_ones_last_longer(self):
        self.assertEqual(self.show.hold_minutes, settings.PAYMENT_HOLD_MINUTES)
        waiting = Ticket.objects.filter(event=self.show, status="PENDING").order_by("hold_until").first()
        self.assertGreater(waiting.hold_until, timezone.now() + timezone.timedelta(hours=12))

    def test_practice_diary_covers_five_days_in_a_row(self):
        from aiassist.models import MusicPracticeLog

        today = timezone.localdate()
        self.assertEqual(set(MusicPracticeLog.objects.values_list("practiced_at", flat=True)),
                         {today - timezone.timedelta(days=n) for n in range(1, 6)})

    def test_password_is_private_and_kept_between_resets(self):
        text = self.accounts.read_text(encoding="utf-8")
        password = re.search(r"^Mật khẩu chung: (\S+)$", text, re.M)[1]
        self.assertNotIn(password, self.output)
        self.assertTrue(self.client.login(username="chunhiem", password=password))
        self.assertFalse(self.client.login(username="quantri", password=password))
        self.assertEqual(mail.outbox, [])
        self.assertFalse(User.objects.exclude(email__endswith="@demo.kmg.invalid").exists())
        self.assertEqual(_saved_secrets(self.accounts)[0], password)

    def test_refuses_used_database_and_unsafe_targets(self):
        outside = str(Path(self.folder.name) / "other.txt")
        with self.assertRaisesMessage(CommandError, "cơ sở dữ liệu trống"):
            call_command("seed_showcase", accounts_file=outside)
        with self.assertRaisesMessage(CommandError, "ngoài thư mục mã nguồn"):
            call_command("seed_showcase", accounts_file=str(Path(settings.BASE_DIR) / "accounts.txt"))
        with override_settings(KMG_ENV="prod"), self.assertRaises(CommandError):
            call_command("seed_showcase", accounts_file=outside)
        self.assertFalse(Path(outside).exists())

    def test_clock_only_changes_time_inside_the_block(self):
        past = timezone.now() - timezone.timedelta(days=30)
        with at(past):
            self.assertAlmostEqual(timezone.now(), past, delta=timezone.timedelta(seconds=1))
            self.assertEqual(timezone.localdate(), timezone.localdate(past))
        self.assertLess(past, timezone.now() - timezone.timedelta(days=29))

    def _open_every_link(self, username, limit=110):
        if username:
            self.client.force_login(User.objects.get(username=username))
        seen, waiting, kinds, broken, writes = {"/": ""}, deque(["/"]), {}, [], set()
        while waiting and limit:
            url, limit = waiting.popleft(), limit - 1
            with CaptureQueriesContext(connection) as queries:
                response = self.client.get(url)
            if response.status_code >= 400:
                broken.append((response.status_code, url, seen[url]))
            for query in queries.captured_queries:
                match = re.match(r'(?:INSERT INTO|UPDATE|DELETE FROM) [`"](\w+)[`"]', query["sql"])
                if match and match[1] not in VIEW_MAY_WRITE:
                    writes.add((match[1], url))
            links = [response["Location"]] if response.status_code in (301, 302) else []
            if not links and not response.streaming and "text/html" in response.get("Content-Type", ""):
                links = re.findall(r'<a\b[^>]*?href="([^"]+)"', response.content.decode())
            for link in links:
                link = html.unescape(link).split("#")[0]
                if not link.startswith("/") or link.startswith("//") or SKIP.search(link) or link in seen:
                    continue
                kind = re.sub(r"\d+", "N", link.split("?")[0])
                kinds[kind] = kinds.get(kind, 0) + 1
                if kinds[kind] <= 3:
                    seen[link] = url
                    waiting.append(link)
        self.assertEqual(broken, [], username)
        self.assertEqual(writes, set(), username)

    def test_every_visible_link_opens_for_visitors(self):
        for username in ("", "khach", "ungvien", "baoluu"):
            self.client.logout()
            with self.subTest(username=username):
                self._open_every_link(username)

    def test_every_visible_link_opens_for_members(self):
        for username in ("thanhvien", "covan", "thuquy"):
            with self.subTest(username=username):
                self._open_every_link(username)

    def test_every_visible_link_opens_for_leaders(self):
        for username in ("chunhiem", "phocn.nhansu", "tb.truyenthong"):
            with self.subTest(username=username):
                self._open_every_link(username)


ROSTER = [("Nhật Hoàng", "Ban Chủ nhiệm"), ("Đình Vũ", "Ban Chủ nhiệm"),
          *((f"Bạn Chuyên {n}", "Ban Chuyên môn") for n in range(1, 15)),
          *((f"Bạn Truyền {n}", "Ban Truyền thông - Sự kiện") for n in range(1, 7)), ("Bạn Chưa Ban", "Vô Gia Cư")]
FICTIONAL = [row[1] for row in (*data.MEMBERS, data.ADVISOR, *data.GUESTS, *data.CANDIDATES)]


class RealNameShowcaseTests(TestCase):
    """Bản trình diễn dùng tên thật: không còn người hư cấu, không gán chức vụ hay lỗi vi phạm cho thành viên thật."""

    @classmethod
    def setUpTestData(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.names, roster = Path(folder.name, "ten.csv"), Path(folder.name, "danh-sach.csv")
        roster.write_text("Họ và tên,Ban\n" + "\n".join(map(",".join, ROSTER)), encoding="utf-8-sig")
        cls.options = {"accounts_file": str(Path(folder.name, "accounts.txt")), "names_file": str(cls.names), "roster": str(roster)}
        call_command("seed_showcase", **cls.options, stdout=io.StringIO())

    def test_every_real_member_is_present_once_and_nobody_is_fictional(self):
        names = list(User.objects.values_list("full_name", flat=True))
        for name, unit in ROSTER:
            if unit != "Ban Chủ nhiệm":
                self.assertEqual(names.count(name), 1, name)
        for name in data.LEADERS.values():
            self.assertEqual(names.count(name), 1, name)
        self.assertEqual(set(names) & set(FICTIONAL), set())
        self.assertFalse(ClubMembership.objects.get(user__full_name="Bạn Chưa Ban").primary_department)

    def test_real_members_keep_their_department_and_get_no_title_or_blame(self):
        real = User.objects.filter(full_name__startswith="Bạn ")
        for user in real.filter(full_name__startswith="Bạn Chuyên"):
            self.assertEqual(user.club_membership.primary_department.code, data.SPECIALTY, user.full_name)
        self.assertFalse(Appointment.objects.filter(user__in=real).exists())
        self.assertFalse(DisciplineCase.objects.filter(target_user__in=real).exists())
        self.assertFalse(ClubMembership.objects.filter(user__in=real).exclude(status="ACTIVE", standing="").exists())

    def test_introduction_shows_only_the_real_board(self):
        self.assertEqual([officer.name for officer in current_officers()], [
            data.LEADERS[name] for name in ("chunhiem", "phocn.sukien", "tb.truyenthong", "tb.chuyenmon")])
        for page in ("/", "/gioi-thieu/", "/danh-cho-ban-to-chuc/"):
            text = self.client.get(page).content.decode()
            for name in (*FICTIONAL, *data.ROLE_NAMES.values(), "Vinh danh"):
                self.assertNotIn(f">{name}<", text, page)
        self.assertContains(self.client.get("/gioi-thieu/"), "Các Ban của KMG")

    def test_texts_name_the_people_who_hold_the_roles(self):
        with self.assertRaisesMessage(CommandError, "cơ sở dữ liệu trống"):
            call_command("seed_showcase", **self.options)
        cast = casting.read(self.names)
        self.assertEqual(cast.name("thanhvien"), User.objects.get(username="thanhvien").full_name)
        self.assertEqual((cast.name("khach"), cast.name("khach02"), cast.name("ungvien")), ("Khách mời 01", "Khách mời 02", "Ứng viên 01"))

    def test_names_file_errors_point_at_the_line(self):
        for rows, message in (([("tv99", "A", "")], "Dòng 2"), ([("tv01", "A", ""), ("tv01", "B", "")], "Dòng 3")):
            casting.write(self.names.with_name("sai.csv"), rows)
            with self.subTest(message), self.assertRaisesMessage(ValueError, message):
                casting.read(self.names.with_name("sai.csv"))
        with self.assertRaisesMessage(CommandError, "ngoài thư mục mã nguồn"):
            call_command("seed_showcase", accounts_file=self.options["accounts_file"], names_file=str(Path(settings.BASE_DIR) / "ten.csv"))

    def test_public_copy_without_a_roster_has_role_names_only(self):
        rows = casting.assign([], vn_slug)
        self.assertEqual({name for _, name, _ in rows}, set(data.LEADERS.values()))
        cast = casting.Cast()
        shown = {cast.name(row[0]) for row in (*data.MEMBERS, data.ADVISOR, *data.GUESTS, *data.CANDIDATES)}
        self.assertEqual(shown & set(FICTIONAL), set())
        self.assertEqual(len(shown), len(FICTIONAL))
