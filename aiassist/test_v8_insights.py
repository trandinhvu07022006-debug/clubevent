"""Nội dung và quyền xem của các câu trả lời lấy từ dữ liệu (V8)."""
from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.utils import timezone

from accounts.models import Role, User
from events.models import Event, EventStatus, EventVisibility, TicketType
from operations.models import ClubTask, ClubTaskAssignee, TaskWorkflowStatus
from organization.models import (Appointment, ClubMembership, ClubMembershipStatus, Department,
                                 DepartmentMembership, Position, PositionCode, ScopeType)
from organizing.models import Task
from programs.models import PracticeParticipant, PracticeSession
from registrations.models import Ticket, TicketStatus

from . import insights
from .chatbot import answer
from .music_tutor import answer_music_or_companion
from .test_v8_questions import load_questions, persona_for
from .understanding import parse_period, understand


class PeriodTests(TestCase):
    TODAY = date(2027, 3, 10)  # thứ Tư

    def test_vietnamese_periods(self):
        cases = {
            "hôm nay": ("10/03", "11/03"), "ngày mai em làm gì": ("11/03", "12/03"), "hôm qua": ("09/03", "10/03"),
            "tuần này": ("08/03", "15/03"), "tuần sau": ("15/03", "22/03"), "tuần trước": ("01/03", "08/03"),
            "cuối tuần này": ("13/03", "15/03"), "tháng trước": ("01/02", "01/03"), "tháng sau": ("01/04", "01/05"),
            "thứ sáu": ("12/03", "13/03"), "thứ 2": ("15/03", "16/03"), "ngày 20/3": ("20/03", "21/03"),
            "học kỳ này": ("01/02", "01/08"),
        }
        for question, (start, end) in cases.items():
            with self.subTest(question=question):
                period = parse_period(question, today=self.TODAY)
                self.assertEqual((f"{timezone.localtime(period.start):%d/%m}", f"{timezone.localtime(period.end):%d/%m}"),
                                 (start, end))

    def test_tonight_and_next_days(self):
        tonight = parse_period("tối nay có tập không", today=self.TODAY)
        self.assertEqual(timezone.localtime(tonight.start).hour, 18)
        ahead = parse_period("ba ngày tới có việc gì")
        self.assertEqual(ahead.end - ahead.start, timedelta(days=3))

    def test_words_that_only_look_like_a_period(self):
        for question in ("Em tập mãi không tiến bộ", "Hợp âm Am bấm thế nào", "Ngày 45/13 có gì"):
            self.assertIsNone(parse_period(question, today=self.TODAY), question)


class InsightDataTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tech = Department.objects.update_or_create(code="TECHNICAL", defaults={
            "name": "Ban Kỹ thuật", "slug": "ky-thuat", "is_demo": False, "is_active": True})[0]
        cls.music = Department.objects.update_or_create(code="SPECIALTY", defaults={
            "name": "Ban Chuyên môn", "slug": "chuyen-mon", "is_demo": False, "is_active": True})[0]
        cls.member = cls.person("mem", cls.tech)
        cls.other = cls.person("oth", cls.music)
        cls.head = cls.person("head", cls.tech, PositionCode.DEPT_HEAD, ScopeType.DEPARTMENT)
        cls.chair = cls.person("chair", None, PositionCode.CHAIRMAN, ScopeType.CLUB)
        cls.guest = User.objects.create_user("gst", password="x", role=Role.GUEST)
        now = timezone.now()
        cls.today_end = timezone.localtime().replace(hour=23, minute=59, second=30, microsecond=0)
        cls.task("Kiểm tra loa", cls.member, cls.today_end)
        cls.task("Sửa dây micro", cls.member, now - timedelta(days=2))
        cls.task("Vẽ sơ đồ sân khấu", cls.member, now + timedelta(days=20))
        cls.task("Soạn giáo án", cls.other, now - timedelta(days=1), cls.music)
        cls.event = Event.objects.create(
            name="KMG Acoustic Night", location="Hội trường A", starts_at=now + timedelta(days=30),
            register_deadline=now + timedelta(days=29), status=EventStatus.OPEN, visibility=EventVisibility.PUBLIC,
            budget=1_000_000)
        cls.vip = TicketType.objects.create(event=cls.event, name="VIP", price=100_000, quota=10, sold=3)
        for status in (TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN, TicketStatus.PENDING):
            Ticket.objects.create(event=cls.event, ticket_type=cls.vip, user=cls.guest, status=status, price=100_000)
        Task.objects.create(title="Thuê bạt che", event=cls.event, assignee=cls.member, deadline=cls.today_end)

    @classmethod
    def person(cls, name, department, position=None, scope=None):
        user = User.objects.create_user(name, password="x", role=Role.MEMBER, full_name=f"Người {name}")
        ClubMembership.objects.create(user=user, member_code=f"T-{name}", status=ClubMembershipStatus.ACTIVE)
        if department:
            DepartmentMembership.objects.create(user=user, department=department)
        if position:
            post, _ = Position.objects.get_or_create(code=position, defaults={"name": position.label, "scope_type": scope})
            Appointment.objects.create(user=user, position=post, scope_type=scope,
                                       department=department if scope == ScopeType.DEPARTMENT else None)
        return user

    @classmethod
    def task(cls, title, user, deadline, department=None):
        item = ClubTask.objects.create(title=title, department=department or cls.tech, deadline=deadline,
                                       workflow_status=TaskWorkflowStatus.IN_PROGRESS, created_by=user)
        ClubTaskAssignee.objects.create(task=item, user=user, is_active=True)
        return item

    def ask(self, question, user):
        return answer(question, user=user, allow_ai=False)

    def test_today_covers_both_task_sources_and_mentions_late_work(self):
        text = self.ask("Hôm nay tôi có việc gì?", self.member)["text"]
        self.assertIn("Kiểm tra loa", text)
        self.assertIn("Thuê bạt che", text)
        self.assertIn("1 việc đã quá hạn", text)
        self.assertNotIn("Vẽ sơ đồ", text)

    def test_overdue_only(self):
        text = self.ask("Tôi có việc nào quá hạn không?", self.member)["text"]
        self.assertIn("Sửa dây micro", text)
        self.assertNotIn("Kiểm tra loa", text)

    def test_department_overdue_is_scoped_to_the_named_department(self):
        text = self.ask("Ban Kỹ thuật có bao nhiêu việc quá hạn?", self.head)["text"]
        self.assertIn("quá hạn 1", text)
        self.assertIn("Sửa dây micro", text)
        self.assertNotIn("Ban Chuyên môn", text)
        self.assertNotIn("Soạn giáo án", text)

    def test_member_sees_other_department_totals_but_not_titles(self):
        text = self.ask("Ban Kỹ thuật có bao nhiêu việc quá hạn?", self.other)["text"]
        self.assertIn("quá hạn 1", text)
        self.assertNotIn("Sửa dây micro", text)

    def test_workload_counts_people_in_scope(self):
        text = self.ask("Ai trong ban đang nhiều việc nhất?", self.head)["text"]
        self.assertIn("Người mem: 3 việc", text)
        self.assertNotIn("Người oth", text)

    def test_practice_this_week(self):
        start = timezone.localtime().replace(hour=23, minute=0)
        session = PracticeSession.objects.create(title="Tập guitar", department=self.tech, starts_at=start,
                                                 ends_at=start + timedelta(hours=1), created_by=self.head, location="P201")
        PracticeParticipant.objects.create(session=session, user=self.member)
        text = self.ask("Tuần này mình tập guitar lúc nào?", self.member)["text"]
        self.assertIn("Tập guitar", text)
        self.assertIn("P201", text)
        self.assertNotIn("Tập guitar", self.ask("Tháng sau có lịch tập không?", self.member)["text"])

    def test_event_numbers_for_the_people_in_charge(self):
        self.assertIn("đã bán 3/10 vé", self.ask("Sự kiện sắp tới bán được bao nhiêu vé rồi?", self.chair)["text"])
        self.assertIn("1/2 khách", self.ask("Có bao nhiêu người đã check-in?", self.chair)["text"])
        text = self.ask("Sự kiện sắp tới đã vượt ngân sách chưa?", self.chair)["text"]
        self.assertIn("Thu 200.000đ", text)
        self.assertIn("còn 1.000.000đ", text)

    def test_payment_claim_reads_ticket_status(self):
        result = self.ask("Mình đã chuyển khoản rồi mà chưa có vé.", self.guest)
        self.assertEqual(result["intent"], "my_tickets")
        self.assertIn("vé chờ thanh toán", result["text"])

    def test_department_change_explains_the_request(self):
        result = self.ask("Tôi muốn đổi ban.", self.member)
        self.assertEqual((result["intent"], result["topic"]), ("guide", "transfer"))

    def test_free_and_period_filters_on_events(self):
        self.assertIn("miễn phí", self.ask("Có sự kiện nào miễn phí không?", None)["text"])
        self.assertNotIn("KMG Acoustic Night", self.ask("Có sự kiện nào miễn phí không?", None)["text"])
        self.assertNotIn("KMG Acoustic Night", self.ask("Cuối tuần này có đêm nhạc nào không?", None)["text"])
        self.assertIn("100.000đ", self.ask("Vé KMG Acoustic Night giá bao nhiêu?", None)["text"])

    def test_management_topics_refuse_people_without_the_duty(self):
        """Mọi câu hỏi điều hành trong bộ câu hỏi, hỏi bằng ba tài khoản không có nhiệm vụ."""
        open_to_members = {"skills", "proposals", "tasks"}
        checked = 0
        for _, labels, question in load_questions():
            intent, _, topic = labels[0].partition(":")
            if persona_for(labels[0]) not in {"board", "admin"}:
                continue
            for user in (self.guest, None, self.member):
                if user is self.member and topic in open_to_members:
                    continue
                result = self.ask(question, user)
                if result["intent"] != intent:
                    continue
                checked += 1
                with self.subTest(question=question, user=user and user.username):
                    self.assertRegex(result["text"], r"không có quyền|cần đăng nhập")
        self.assertGreater(checked, 250)

    def test_locked_account_gets_nothing(self):
        self.head.is_locked = True
        self.head.save()
        for question in ("Hôm nay tôi có việc gì?", "Ban Kỹ thuật có bao nhiêu việc quá hạn?", "Tôi đang có những quyền gì?"):
            self.assertIn("bị khóa", self.ask(question, self.head)["text"])

    def test_handlers_never_write(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as queries:
            for (intent, topic), handler in insights.HANDLERS.items():
                self.assertTrue(handler(self.chair, understand("hôm nay"))["text"], (intent, topic))
        writes = [q["sql"] for q in queries if q["sql"].lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
        self.assertEqual(writes, [])

    def test_ai_is_asked_when_the_rule_answer_is_only_partial(self):
        reply = {"intent": "ai", "source": "ai", "text": "Gửi xe ở cổng sau.", "links": []}
        with patch("aiassist.chatbot._answer_with_ai", return_value=reply) as mocked:
            self.assertEqual(answer("Gửi xe ở đâu và có show nào không?", user=None)["source"], "ai")
            answer("Hôm nay tôi có việc gì?", user=self.member)
        self.assertEqual(mocked.call_count, 1)

    def test_anonymous_user_object(self):
        self.assertIn("đăng nhập", self.ask("Hôm nay tôi có việc gì?", AnonymousUser())["text"])


class ChordAnswerTests(TestCase):
    def test_chord_notes_and_open_shape(self):
        result = answer_music_or_companion("Em muốn tập hợp âm Am.")
        self.assertIn("A C E", result["text"])
        self.assertIn("ngăn 1", result["text"])
        self.assertTrue(result["links"])
        self.assertIn("A C E G", answer_music_or_companion("Hợp âm Am7 gồm những nốt nào?")["text"])

    def test_two_chords_and_no_false_chord(self):
        self.assertIn("• G", answer_music_or_companion("tap hop am c g")["text"])
        self.assertNotIn("gồm các nốt", answer_music_or_companion("Vì sao mình bấm hợp âm guitar bị rè")["text"])
