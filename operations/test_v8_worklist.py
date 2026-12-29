"""V8 - Hai nguồn công việc và ba nguồn tiền được gộp, không bỏ sót và không đếm hai lần."""
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from events.models import Event, EventStatus, TicketType
from events.services import budget_summary
from feedback.services import event_statistics
from finance.models import FinancialTransaction, FundCategory
from finance.services import bootstrap_finance_categories
from operations.models import ClubEventProfile, ClubTask, ClubTaskAssignee, TaskWorkflowStatus
from operations.worklist import event_progress, my_work, work_counts
from organization.services import bootstrap_organization_catalog
from organizing.models import Expense, Task, TaskStatus
from organizing.services import event_report_stats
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
        self.assertEqual(page.context["counts"]["all"], 4)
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
