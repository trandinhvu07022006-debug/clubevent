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
from core.showcase import data
from core.showcase.clock import at
from events.models import Event, EventStatus
from finance.models import FinancialTransaction
from operations.approvals import queues
from operations.models import ClubEventProfile, ClubTask
from organization.models import (
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DepartmentTransferRequest,
)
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
