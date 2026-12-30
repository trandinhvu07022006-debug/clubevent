"""V8 - Hai nguồn công việc và ba nguồn tiền được gộp, không bỏ sót và không đếm hai lần."""
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from events.models import Event, EventDuty, EventStaff, EventStatus, TicketType
from events.services import budget_summary
from feedback.services import event_statistics
from finance.models import FinancialTransaction, FundCategory
from finance.services import bootstrap_finance_categories
from operations.models import ClubEventProfile, ClubTask, ClubTaskAssignee, TaskWorkflowStatus
from operations.worklist import department_counts, event_progress, my_work, work_counts
from organization.models import Position, PositionCode
from organization.services import appoint_officer, approve_club_member, bootstrap_organization_catalog
from organizing.models import Department as LegacyDepartment
from organizing.models import Expense, Task, TaskStatus
from organizing.services import departments_with_stats, event_report_stats
from registrations.models import RefundReason, RefundRequest, RefundStatus, Ticket, TicketStatus


class UnifiedBase(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.dept = bootstrap_organization_catalog()["departments"]["TECHNICAL"]
        self.lead = User.objects.create_user("lead", password="x", role=Role.LEAD)
        self.admin = User.objects.create_user("root", password="x", role=Role.ADMIN)
        self.event = Event.objects.create(
            name="KMG Acoustic", location="A", capacity=50, status=EventStatus.OPEN,
            starts_at=self.now + timedelta(days=5), register_deadline=self.now + timedelta(days=4))

    def club(self, title, status=TaskWorkflowStatus.ASSIGNED, days=1, event=None, user=None, **kw):
        task = ClubTask.objects.create(
            title=title, department=self.dept, event=event, workflow_status=status,
            deadline=self.now + timedelta(days=days), created_by=self.admin, **kw)
        ClubTaskAssignee.objects.create(task=task, user=user or self.lead)
        return task

    def legacy(self, title, status=TaskStatus.TODO, days=1, event=None):
        return Task.objects.create(title=title, status=status, event=event, assignee=self.lead,
                                   deadline=self.now + timedelta(days=days))


class WorklistTests(UnifiedBase):
    def test_both_sources_appear_once_and_drafts_stay_hidden(self):
        moved = self.legacy("Đã chuyển")
        self.club("Bản mới", category_tag=f"legacy_task:{moved.pk}")
        self.legacy("Bảng sự kiện", days=-1)
        self.club("Nháp", TaskWorkflowStatus.DRAFT)
        self.club("Huỷ", TaskWorkflowStatus.CANCELLED)
        items = my_work(self.lead)
        self.assertEqual({i.title for i in items}, {"Bản mới", "Bảng sự kiện"})
        self.assertEqual((work_counts(items)["open"], work_counts(items)["overdue"]), (2, 1))

    def test_time_window(self):
        self.club("Mai", days=1)
        self.legacy("Tuần sau", days=8)
        items = my_work(self.lead, start=self.now, end=self.now + timedelta(days=3))
        self.assertEqual([i.title for i in items], ["Mai"])

    def test_event_progress_feeds_every_screen(self):
        self.legacy("Xong", TaskStatus.DONE, event=self.event)
        self.club("Ban xong", TaskWorkflowStatus.APPROVED, event=self.event)
        self.club("Ban đang làm", TaskWorkflowStatus.IN_PROGRESS, event=self.event)
        self.legacy("Chưa xong", days=-1, event=self.event)
        row = event_progress([self.event.pk])[self.event.pk]
        self.assertEqual((row["total"], row["done"], row["overdue"], row["percent"]), (4, 2, 1, 50))
        self.assertEqual(self.event.task_progress, 50)
        self.assertEqual(event_statistics(self.event)["task_total"], 4)
        self.assertEqual(event_report_stats(self.event)["done_tasks"], 2)
        cache.clear()
        self.client.force_login(self.lead)
        board = self.client.get(reverse("organizing:board", args=[self.event.pk]))
        self.assertEqual(board.context["total_count"], 4)
        self.assertContains(board, "Ban đang làm")
        page = self.client.get(reverse("organizing:my_tasks"))
        self.assertContains(page, "Ban đang làm")
        self.assertEqual(page.context["counts"]["all"], 2)
        archive = self.client.get(reverse("organizing:my_tasks") + "?view=archive")
        self.assertEqual({i.title for i in archive.context["items"]}, {"Xong", "Ban xong"})
        self.assertEqual(page.context["my_tasks_count"], 2)

    def test_progress_query_count_does_not_grow_with_events(self):
        ids = [self.event.pk] + [Event.objects.create(
            name=f"E{i}", location="A", capacity=5, starts_at=self.event.starts_at,
            register_deadline=self.event.register_deadline).pk for i in range(5)]
        with self.assertNumQueries(3):
            event_progress(ids)


class EventMoneyTests(UnifiedBase):
    def setUp(self):
        super().setUp()
        bootstrap_finance_categories()
        self.profile = ClubEventProfile.objects.create(event=self.event, lead_department=self.dept)
        self.tier = TicketType.objects.create(event=self.event, name="V", price=100, quota=50)

    def ticket(self, status):
        return Ticket.objects.create(event=self.event, ticket_type=self.tier, user=self.lead,
                                     price=100, status=status)

    def tx(self, code, kind, amount, category, **kw):
        return FinancialTransaction.objects.create(
            tx_code=code, tx_type=kind, status="CONFIRMED", amount=amount, title=code,
            category=FundCategory.objects.get(code=category), club_event=self.profile,
            created_by=self.lead, approved_by=self.admin, approved_at=self.now, **kw)

    def test_every_source_counts_once(self):
        self.ticket(TicketStatus.CONFIRMED)
        self.ticket(TicketStatus.CHECKED_IN)
        self.ticket(TicketStatus.PENDING)
        self.ticket(TicketStatus.CANCELLED)  # chưa từng thu tiền
        for status in (RefundStatus.REQUESTED, RefundStatus.DONE, RefundStatus.REJECTED):
            RefundRequest.objects.create(ticket=self.ticket(TicketStatus.CANCELLED), event=self.event,
                                         user=self.lead, amount=100, status=status,
                                         reason=RefundReason.BUYER_CANCEL)
        expense = Expense.objects.create(event=self.event, title="Loa", amount=70, created_by=self.lead)
        self.tx("T1", "INCOME", 500, "THU-TAI-TRO")
        self.tx("T2", "INCOME", 200, "THU-VE-CLB")  # tiền vé nộp quỹ, đã tính ở vé
        self.tx("T3", "EXPENSE", 70, "CHI-SU-KIEN", legacy_expense=expense,
                transaction_date=expense.spent_on)
        self.tx("T4", "EXPENSE", 30, "CHI-SU-KIEN")
        FinancialTransaction.objects.create(
            tx_code="T5", tx_type="EXPENSE", amount=999, title="chưa duyệt", club_event=self.profile,
            category=FundCategory.objects.get(code="CHI-SU-KIEN"), created_by=self.lead)
        money = budget_summary(self.event)
        self.assertEqual((money["ticket_income"], money["other_income"]), (300, 500))
        self.assertEqual((money["spent"], money["balance"]), (100, 700))
        self.assertEqual((money["pending_income"], money["refund_pending"]), (100, 100))


class WorkTabTests(TestCase):
    """Sáu tab Công việc đọc đúng nguồn, đúng người."""

    def setUp(self):
        cache.clear()
        catalog = bootstrap_organization_catalog()
        self.dept, other = catalog["departments"]["SPECIALTY"], catalog["departments"]["MEDIA_EVENT"]
        make = User.objects.create_user
        self.admin = make("tab_admin", password="x", role=Role.ADMIN)
        self.chair, self.head, self.member, self.other = (make(f"tab_{n}", password="x") for n in "abcd")
        appoint_officer(self.admin, self.chair, catalog["positions"][PositionCode.CHAIRMAN])
        self.chair = User.objects.get(pk=self.chair.pk)
        appoint_officer(self.chair, self.head, catalog["positions"][PositionCode.DEPT_HEAD], department=self.dept)
        self.head = User.objects.get(pk=self.head.pk)
        approve_club_member(self.chair, self.member, departments=[self.dept])
        approve_club_member(self.chair, self.other, departments=[other])
        self.task = self.club_task("Phối bài mở màn", self.member)

    def club_task(self, title, user, **kw):
        task = ClubTask.objects.create(title=title, department=self.dept, created_by=self.head,
                                       deadline=timezone.now() + timedelta(days=2), **{"workflow_status": "ASSIGNED", **kw})
        ClubTaskAssignee.objects.create(task=task, user=user)
        return task

    def tab(self, user, view="", **params):
        self.client.force_login(user)
        response = self.client.get(reverse("organizing:my_tasks"), {"view": view, **params})
        return response.context["view"], [i.title for i in response.context["items"]], response

    def test_each_tab_lists_its_own_work(self):
        self.assertEqual(self.tab(self.member)[:2], ("mine", ["Phối bài mở màn"]))
        self.assertEqual(self.tab(self.head, "assigned")[:2], ("assigned", ["Phối bài mở màn"]))
        self.assertEqual(self.tab(self.head, "review")[1], [])
        ClubTask.objects.filter(pk=self.task.pk).update(workflow_status="SUBMITTED")
        self.assertEqual(self.tab(self.head, "review")[1], ["Phối bài mở màn"])
        self.assertEqual(self.tab(self.member, "review")[1], ["Phối bài mở màn"])
        self.assertEqual(self.tab(self.other, "review")[1], [])
        self.assertContains(self.tab(self.member)[2], "Chờ nghiệm thu</span>")
        ClubTask.objects.filter(pk=self.task.pk).update(workflow_status="APPROVED")
        self.assertEqual(self.tab(self.member)[1], [])
        self.assertEqual(self.tab(self.member, "archive")[1], ["Phối bài mở màn"])
        self.assertEqual(self.tab(self.head, "archive")[1], ["Phối bài mở màn"])

    def test_event_tab_belongs_to_event_managers(self):
        event = Event.objects.create(name="Đêm nhạc", starts_at=timezone.now() + timedelta(days=5), location="A",
                                     register_deadline=timezone.now() + timedelta(days=4), created_by=self.chair)
        Task.objects.create(title="Thuê loa", event=event)
        self.club_task("Tập tiết mục", self.member, event=event)
        self.assertEqual(self.tab(self.member, "events")[0], "mine")
        EventStaff.objects.create(event=event, user=self.other, duty=EventDuty.MANAGER)
        view, titles, _ = self.tab(self.other, "events")
        self.assertEqual((view, sorted(titles)), ("events", ["Thuê loa", "Tập tiết mục"]))

    def test_tabs_offered_match_what_opens(self):
        for user in (self.member, self.head, self.chair, self.admin, self.other):
            for tab in self.tab(user)[2].context["tabs"]:
                response = self.client.get(tab["url"])
                self.assertEqual(response.status_code, 200, (user.username, tab["key"]))
                self.assertEqual([t["key"] for t in response.context["tabs"] if t["active"]], [tab["key"]])


class DepartmentWorkTests(UnifiedBase):
    """Tiến độ Ban gồm cả hai nguồn; thành viên thường tự nhận được việc giao chung cho Ban."""

    def setUp(self):
        super().setUp()
        cache.clear()
        self.member = User.objects.create_user("thanhvien", password="x", role=Role.GUEST)
        approve_club_member(self.admin, self.member, [self.dept])
        self.team = LegacyDepartment.objects.get(canonical=self.dept)

    def test_progress_counts_both_sources(self):
        self.club("Xong", TaskWorkflowStatus.APPROVED)
        self.club("Trễ", days=-1)
        Task.objects.create(title="Chờ nhận", department=self.team, deadline=self.now + timedelta(days=1))
        self.assertEqual(department_counts([self.team]), {self.team.pk: (3, 1, 1, 1)})
        row = next(d for d in departments_with_stats() if d.pk == self.team.pk)
        self.assertEqual(row.progress, 33)

    def test_member_claims_open_department_work(self):
        task = Task.objects.create(title="Trực phòng tập", department=self.team, deadline=self.now + timedelta(days=1))
        self.client.force_login(self.member)
        self.assertContains(self.client.get(reverse("organizing:my_tasks")), "Trực phòng tập")
        self.client.post(reverse("organizing:claim", args=[task.pk]))
        task.refresh_from_db()
        self.assertEqual(task.assignee, self.member)
        self.client.post(reverse("organizing:set_status", args=[task.pk]), {"status": "DOING"})
        task.refresh_from_db()
        self.assertEqual(task.status, "DOING")

    def test_guest_and_other_departments_cannot_claim(self):
        task = Task.objects.create(title="Trực phòng tập", department=self.team, deadline=self.now + timedelta(days=1))
        other = User.objects.create_user("ngoai", password="x", role=Role.GUEST)
        approve_club_member(self.admin, other, [
            bootstrap_organization_catalog()["departments"]["MEDIA_EVENT"]])
        for user in (other, User.objects.create_user("khach", password="x", role=Role.GUEST)):
            self.assertFalse(task.can_be_claimed_by(user), user.username)

    def test_department_page_hides_titles_of_others_work(self):
        self.club("Việc nội bộ của Kỹ thuật")
        self.client.force_login(self.member)
        page = self.client.get(self.team.get_absolute_url())
        self.assertNotContains(page, "Việc nội bộ của Kỹ thuật")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.team.get_absolute_url()), "Việc nội bộ của Kỹ thuật")

    def test_member_does_not_see_how_colleagues_were_rated(self):
        self.client.force_login(self.member)
        self.assertNotContains(self.client.get(reverse("evaluations:analytics")), "Phân bổ nhận định")
        self.assertEqual(self.client.get(reverse("evaluations:analytics"), {"ai": 1}).status_code, 200)
        head = User.objects.create_user("tb", password="x", role=Role.GUEST)
        approve_club_member(self.admin, head, [self.dept])
        appoint_officer(self.admin, head, Position.objects.get(code=PositionCode.DEPT_HEAD), department=self.dept)
        self.client.force_login(User.objects.get(pk=head.pk))
        page = self.client.get(reverse("evaluations:analytics"))
        self.assertContains(page, "Phân bổ nhận định")
        self.assertNotContains(page, "NEEDS_SUPPORT")
        self.assertEqual(page.context["selected_dept"], self.dept)      # mở đúng Ban của mình trước
