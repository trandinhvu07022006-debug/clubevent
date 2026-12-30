"""Kỳ quỹ thành viên V8: mức phải nộp, miễn quỹ, nộp nhiều lần, chốt kỳ, quyền xem và SQL đối chiếu."""
import datetime
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.models import AccountStatus, AuditLog, Role
from finance import dues
from finance.models import FundCategory, FundDue, FundPeriod, MemberContribution, TransactionStatus
from finance.services import create_adjustment_transaction, create_financial_transaction, review_financial_transaction
from organization.models import (
    Appointment, ClubMembership, ClubMembershipStatus, Department, DepartmentMembership, DeptMembershipStatus,
    GrantBundleCode, PermissionGrant, Position, PositionCode, ScopeType,
)
from organization.services import GovernanceError, bootstrap_organization_catalog

User = get_user_model()
QUERIES = dict(re.findall(
    r"-- name: (\w+)\n(.*?;)\n", Path(settings.BASE_DIR, "docs/sql/BANG_THEO_DOI_QUY.sql").read_text(encoding="utf-8"), re.S))


class DuesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        bootstrap_organization_catalog()
        cls.departments = list(Department.objects.order_by("display_order")[:2])
        cls.chair = cls.person("chair", "Chủ nhiệm A")
        cls.appoint(cls.chair, PositionCode.CHAIRMAN)
        cls.treasurer = cls.person("treasurer", "Thủ quỹ B", cls.departments[0])
        post = cls.appoint(cls.treasurer, PositionCode.VICE_CHAIRMAN)
        PermissionGrant.objects.create(
            grantee=cls.treasurer, bound_appointment=post, scope_type=ScopeType.CLUB,
            bundle_code=GrantBundleCode.PORTFOLIO_FINANCE_DOC, granted_by=cls.chair, reason="Giữ quỹ")
        cls.advisor = cls.person("advisor", "Cố vấn C")
        cls.appoint(cls.advisor, PositionCode.ADVISOR)
        cls.lan = cls.person("lan", "Đỗ Thị Lan", cls.departments[0])
        cls.minh = cls.person("minh", "Trần Minh", cls.departments[1])
        cls.free = cls.person("free", "Lê Tự Do")
        cls.left = cls.person("left", "Người đã rời", status=ClubMembershipStatus.LEFT)
        cls.period = dues.open_period(
            cls.treasurer, name="Năm học 2026-2027", standard_amount="50000", starts_on=datetime.date(2026, 9, 1),
            due_on=datetime.date(2027, 5, 31))

    @staticmethod
    def person(username, name, department=None, status=ClubMembershipStatus.ACTIVE):
        user = User.objects.create_user(
            username, password="x", full_name=name, role=Role.MEMBER, account_status=AccountStatus.ACTIVE)
        ClubMembership.objects.create(user=user, member_code=f"M-{username}", status=status)
        if department:
            DepartmentMembership.objects.create(user=user, department=department, status=DeptMembershipStatus.ACTIVE)
        return user

    @staticmethod
    def appoint(user, code):
        return Appointment.objects.create(user=user, position=Position.objects.get(code=code), scope_type=ScopeType.CLUB)

    def due(self, member):
        return FundDue.objects.select_related("period", "member", "department").get(period=self.period, member=member)

    def row(self, member):
        return next(row for row in dues.board(self.period).rows if row.due.member_id == member.pk)

    def pay(self, member, amount, *, approve=True):
        entry = dues.record_payment(self.treasurer, member=member, period=self.period, amount=amount, title="Quỹ năm học",
                                    paid_on=datetime.date(2026, 10, 2))
        if approve:
            entry.ledger_transaction = review_financial_transaction(self.chair, entry.ledger_transaction, approve=True)
        return entry

    def adjust(self, entry_tx, direction, amount):
        change = create_adjustment_transaction(self.treasurer, entry_tx, direction=direction, amount=amount, reason="Thử nghiệm")
        return review_financial_transaction(self.chair, change, approve=True)

    # --- Mở kỳ và danh sách
    def test_opening_a_period_charges_every_active_member_but_not_the_advisor(self):
        board = dues.board(self.period)
        self.assertEqual({row.due.member for row in board.rows}, {self.chair, self.treasurer, self.lan, self.minh, self.free})
        self.assertEqual({row.due.amount for row in board.rows}, {50_000})
        self.assertEqual(self.row(self.chair).due.unit, "Ban Chủ nhiệm")
        self.assertEqual(self.row(self.lan).due.unit, self.departments[0].name)
        self.assertEqual(self.row(self.free).due.unit, "Chưa có Ban")
        self.assertEqual((board.required, board.collected, board.percent), (250_000, 0, 0))

    def test_period_names_and_amounts_are_checked(self):
        for wrong in ({"name": "năm học  2026-2027"}, {"name": ""}, {"standard_amount": 0}, {"standard_amount": "abc"},
                      {"starts_on": datetime.date(2027, 1, 2), "due_on": datetime.date(2027, 1, 1)}):
            with self.subTest(wrong), self.assertRaises(GovernanceError):
                dues.open_period(self.treasurer, **{"name": "Kỳ khác", "standard_amount": 50_000, **wrong})
        self.assertEqual(FundPeriod.objects.count(), 1)

    def test_sync_adds_newcomers_and_follows_department_changes_without_removing_anyone(self):
        newcomer = self.person("new", "Người mới", self.departments[1])
        DepartmentMembership.objects.filter(user=self.lan).update(department=self.departments[1])
        DepartmentMembership.objects.filter(user=self.minh).update(status=DeptMembershipStatus.LEFT)
        ClubMembership.objects.filter(user=self.free).update(status=ClubMembershipStatus.LEFT)
        self.assertEqual(dues.missing_members(self.period), 1)
        self.assertEqual(dues.sync_members(self.treasurer, self.period), (1, 1))
        self.assertEqual(self.due(newcomer).amount, 50_000)
        self.assertEqual(self.due(self.lan).department, self.departments[1])
        self.assertEqual(self.due(self.minh).department, self.departments[1])
        self.assertTrue(FundDue.objects.filter(member=self.free).exists())
        self.assertEqual(dues.sync_members(self.treasurer, self.period), (0, 0))

    # --- Nộp tiền
    def test_money_counts_only_after_another_person_approves(self):
        entry = self.pay(self.lan, 50_000, approve=False)
        self.assertEqual((self.row(self.lan).paid, self.row(self.lan).pending, self.row(self.lan).state), (0, 50_000, dues.UNPAID))
        with self.assertRaises(PermissionDenied):
            review_financial_transaction(self.treasurer, entry.ledger_transaction, approve=True)
        review_financial_transaction(self.chair, entry.ledger_transaction, approve=True)
        row = self.row(self.lan)
        self.assertEqual((row.paid, row.pending, row.state, row.percent), (50_000, 0, dues.PAID, 100))
        self.assertEqual(row.last_paid_on, datetime.date(2026, 10, 2))
        # Gắn Ban vào phiếu sẽ cho cán bộ Ban đó xem được tiền nộp của từng người.
        self.assertIsNone(entry.ledger_transaction.department)

    def test_partial_and_surplus_payments(self):
        self.pay(self.lan, 20_000)
        self.assertEqual((self.row(self.lan).state, self.row(self.lan).remaining), (dues.PARTIAL, 30_000))
        self.pay(self.lan, 30_000)
        self.assertEqual(self.row(self.lan).state, dues.PAID)
        self.pay(self.minh, 100_000)
        row, board = self.row(self.minh), dues.board(self.period)
        self.assertEqual((row.state, row.surplus, row.percent), (dues.PAID, 50_000, 200))
        # Tiền nộp dư của một người không che khoản thiếu của người khác.
        self.assertEqual((board.collected, board.remaining, board.surplus, board.percent), (150_000, 150_000, 50_000, 40))

    def test_rejected_and_refunded_payments_do_not_count(self):
        entry = self.pay(self.lan, 50_000, approve=False)
        review_financial_transaction(self.chair, entry.ledger_transaction, approve=False, rejection_reason="Nhầm người")
        self.assertEqual((self.row(self.lan).paid, self.row(self.lan).pending), (0, 0))
        entry = self.pay(self.minh, 50_000)
        refund = self.adjust(entry.ledger_transaction, "DEBIT", 20_000)
        self.assertEqual((self.row(self.minh).paid, self.row(self.minh).state), (30_000, dues.PARTIAL))
        # Bút toán điều chỉnh cũng có thể sai và được bù lại.
        self.adjust(refund, "CREDIT", 5_000)
        self.assertEqual(self.row(self.minh).paid, 35_000)

    def test_contribution_named_after_a_period_joins_it_and_other_names_stay_outside(self):
        inside = dues.record_contribution(self.treasurer, member=self.lan, period_label=" năm học 2026-2027 ", title="Quỹ", amount=50_000)
        outside = dues.record_contribution(self.treasurer, member=self.lan, period_label="Áo đồng phục", title="Áo", amount=120_000)
        self.assertEqual((inside.period, inside.period_label), (self.period, "Năm học 2026-2027"))
        self.assertIsNone(outside.period)
        self.assertEqual(self.row(self.lan).pending, 50_000)

    # --- Miễn quỹ, đổi mức
    def test_exemption_needs_a_reason_and_another_person(self):
        with self.assertRaises(GovernanceError):
            dues.set_exemption(self.chair, self.due(self.lan), True, "  ")
        with self.assertRaises(PermissionDenied):
            dues.set_exemption(self.chair, self.due(self.chair), True, "Tự miễn")
        with self.assertRaises(PermissionDenied):
            dues.set_exemption(self.minh, self.due(self.lan), True, "Không có quyền")
        dues.set_exemption(self.chair, self.due(self.lan), True, "Thu vào quý sau")
        row = self.row(self.lan)
        self.assertEqual((row.state, row.required, row.remaining, row.percent), (dues.EXEMPT, 0, 0, None))
        self.assertEqual(dues.board(self.period).required, 200_000)
        self.assertTrue(AuditLog.objects.filter(action="Miễn quỹ thành viên", note__contains="Thu vào quý sau").exists())
        with self.assertRaises(GovernanceError):
            self.pay(self.lan, 50_000)
        dues.set_exemption(self.chair, self.due(self.lan), False)
        self.assertEqual(self.row(self.lan).state, dues.UNPAID)

    def test_a_member_who_paid_cannot_be_exempted_until_refunded(self):
        waiting = self.pay(self.lan, 50_000, approve=False)
        with self.assertRaises(GovernanceError):
            dues.set_exemption(self.chair, self.due(self.lan), True, "Miễn")
        paid = review_financial_transaction(self.chair, waiting.ledger_transaction, approve=True)
        with self.assertRaises(GovernanceError):
            dues.set_exemption(self.chair, self.due(self.lan), True, "Miễn")
        self.adjust(paid, "DEBIT", 50_000)
        dues.set_exemption(self.chair, self.due(self.lan), True, "Đã hoàn tiền")
        self.assertEqual(self.row(self.lan).state, dues.EXEMPT)

    def test_individual_amount_needs_a_reason(self):
        with self.assertRaises(GovernanceError):
            dues.set_amount(self.chair, self.due(self.lan), 25_000, "")
        dues.set_amount(self.chair, self.due(self.lan), 25_000, "Vào giữa kỳ")
        self.pay(self.lan, 25_000)
        self.assertEqual(self.row(self.lan).state, dues.PAID)
        self.assertEqual(self.due(self.lan).note, "Vào giữa kỳ")

    def test_database_refuses_the_mistakes_a_spreadsheet_allows(self):
        due = self.due(self.lan)
        for change in ({"is_exempt": True}, {"exempt_reason": "Có lý do nhưng không miễn"}, {"amount": 0},
                       {"is_exempt": True, "exempt_reason": "Tự miễn", "exempted_by": self.lan}):
            with self.subTest(change), self.assertRaises(IntegrityError), transaction.atomic():
                FundDue.objects.filter(pk=due.pk).update(**change)
        with self.assertRaises(IntegrityError), transaction.atomic():
            FundDue.objects.create(period=self.period, member=self.lan, amount=50_000)

    # --- Chốt kỳ
    def test_closing_waits_for_pending_receipts_and_then_freezes_the_period(self):
        entry = self.pay(self.lan, 50_000, approve=False)
        with self.assertRaises(GovernanceError):
            dues.set_open(self.treasurer, self.period, False)
        review_financial_transaction(self.chair, entry.ledger_transaction, approve=True)
        dues.set_open(self.treasurer, self.period, False)
        for attempt in (lambda: self.pay(self.minh, 50_000), lambda: dues.sync_members(self.treasurer, self.period),
                        lambda: dues.set_exemption(self.chair, self.due(self.minh), True, "Muộn"),
                        lambda: dues.set_amount(self.chair, self.due(self.minh), 1, "Muộn")):
            with self.assertRaises(GovernanceError):
                attempt()
        dues.set_open(self.treasurer, self.period, True)
        self.pay(self.minh, 50_000)

    # --- Trang web
    def test_pages_show_the_board_and_accept_the_forms(self):
        self.client.force_login(self.treasurer)
        board = reverse("finance:period", args=[self.period.pk])
        page = self.client.get(board)
        self.assertContains(page, "Đỗ Thị Lan")
        self.assertContains(page, "250.000đ phải thu")
        found = self.client.get(board, {"q": "do thi", "trang-thai": "UNPAID", "ban": self.departments[0].name})
        self.assertEqual([row.due.member for row in found.context["rows"]], [self.lan])
        self.assertEqual(found.context["board"].members, 5)

        mine = reverse("finance:due", args=[self.due(self.lan).pk])
        page = self.client.post(mine, {"action": "pay", "amount": "50000", "paid_on": "2026-10-02"}, follow=True)
        self.assertContains(page, "Số tiền được tính sau khi người khác duyệt")
        self.assertEqual(MemberContribution.objects.get(member=self.lan).ledger_transaction.status, TransactionStatus.PENDING_APPROVAL)
        self.assertContains(self.client.post(mine, {"action": "pay", "amount": "10", "paid_on": "2026-02-31"}, follow=True), "Ngày không hợp lệ")

        page = self.client.post(reverse("finance:periods"), {"name": "Học kỳ II", "standard_amount": "30000"}, follow=True)
        self.assertContains(page, "Đã mở kỳ quỹ Học kỳ II cho 5 thành viên")
        self.assertContains(self.client.get(reverse("finance:hub")), "Kỳ quỹ thành viên")

        self.client.force_login(self.chair)
        self.client.post(reverse("finance:due", args=[self.due(self.free).pk]), {"action": "exempt", "reason": "Thu vào quý sau"})
        self.assertContains(self.client.get(board), "Thu vào quý sau")

    def test_members_see_only_their_own_due(self):
        self.pay(self.lan, 20_000)
        self.client.force_login(self.lan)
        self.assertContains(self.client.get(reverse("finance:hub")), "20.000đ trên 50.000đ")
        mine = reverse("finance:due", args=[self.due(self.lan).pk])
        page = self.client.get(mine)
        self.assertContains(page, "Nộp một phần")
        self.assertNotContains(page, "Ghi nhận tiền nộp")
        for address in (reverse("finance:due", args=[self.due(self.minh).pk]), reverse("finance:periods"),
                        reverse("finance:period", args=[self.period.pk]), reverse("finance:period_csv", args=[self.period.pk])):
            self.assertEqual(self.client.get(address).status_code, 403, address)
        self.assertEqual(self.client.post(mine, {"action": "exempt", "reason": "Tự miễn"}).status_code, 403)
        self.assertEqual(self.client.post(mine, {"action": "pay", "amount": "1"}).status_code, 403)

    def test_advisor_reads_but_cannot_change(self):
        self.client.force_login(self.advisor)
        page = self.client.get(reverse("finance:period", args=[self.period.pk]))
        self.assertContains(page, "Trần Minh")
        self.assertNotContains(page, 'name="action"')
        for data in ({"action": "sync"}, {"action": "close"}):
            self.assertEqual(self.client.post(reverse("finance:period", args=[self.period.pk]), data).status_code, 403)

    def test_board_uses_a_fixed_number_of_queries(self):
        self.pay(self.lan, 50_000)
        with self.assertNumQueries(3):
            [(row.due.member.public_name, row.due.unit) for row in dues.board(self.period).rows]

    # --- CSV và SQL
    def test_csv_keeps_the_columns_the_club_already_uses(self):
        User.objects.filter(pk=self.minh.pk).update(full_name="=HYPERLINK(1)")
        self.pay(self.lan, 20_000)
        text = dues.export_board_csv(self.treasurer, self.period)
        self.assertIn("STT,Họ và tên,Ban / Bộ phận,Mức quỹ quy định,Số tiền đã nộp,Còn thiếu", text)
        self.assertRegex(text, r"\d,Đỗ Thị Lan,.*,50000,20000,30000,40,Nộp một phần,02/10/2026")
        self.assertIn("'=HYPERLINK", text)

    def test_sql_file_gives_the_same_answer_as_the_website(self):
        self.adjust(self.pay(self.lan, 50_000).ledger_transaction, "DEBIT", 20_000)
        self.pay(self.minh, 100_000)
        self.pay(self.chair, 50_000, approve=False)
        dues.set_exemption(self.chair, self.due(self.free), True, "Thu vào quý sau")
        category = FundCategory.objects.get(code="CHI-LIEN-HOAN")
        review_financial_transaction(self.chair, create_financial_transaction(
            self.treasurer, tx_type="EXPENSE", category=category, title="Nước uống", amount=35_000, handled_by=self.lan), approve=True)

        def run(name):
            # SQLite không có kiểu SIGNED; số nguyên của nó vốn đã có dấu.
            query = QUERIES[name] if connection.vendor == "mysql" else QUERIES[name].replace("AS SIGNED", "AS INTEGER")
            with connection.cursor() as cursor:
                cursor.execute(query)
                return cursor.fetchall()

        def as_date(value):
            return datetime.date.fromisoformat(value) if isinstance(value, str) else value

        self.assertEqual(
            [(name, unit, amount, int(paid), int(missing), state, as_date(day), note)
             for name, unit, amount, paid, missing, state, day, note in run("theo_doi_thu_quy")],
            [(row.due.member.full_name, row.due.unit, row.due.amount, row.paid, row.remaining, row.state_label,
              row.last_paid_on, row.due.exempt_reason or row.due.note) for row in dues.board(self.period).rows])
        self.assertEqual([int(value) for value in run("tong_hop_thu_chi")[0]], [150_000, 55_000, 150_000, 1])
        ledger = run("so_thu_chi")
        self.assertEqual(len(ledger), 4)
        self.assertIn(("Chi", "Ăn uống & liên hoan", "Nước uống", 35_000, "Đỗ Thị Lan"), [row[1:6] for row in ledger])
        self.assertEqual([(row[0], row[2], int(row[3])) for row in run("thu_chi_theo_hang_muc")],
                         [("THU-QUY", 2, 150_000), ("CHI-LIEN-HOAN", 1, 35_000)])
