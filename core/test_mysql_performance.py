"""MySQL integration coverage for concurrent operations on isolated synthetic data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier, Event as Signal
from unittest import skipUnless

from django.core.exceptions import PermissionDenied
from django.db import OperationalError, connection, connections, transaction
from django.db.models import F
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import AccountStatus, Role, User
from events.models import Event, EventStatus, TicketType
from finance.models import FinancialTransaction, FundCategory, TransactionStatus, TransactionType
from finance.services import bootstrap_finance_categories, create_financial_transaction, review_financial_transaction
from operations.models import (
    ClubEventApprovalStatus, ClubEventProfile, ClubTaskAssignee, EventAttendance,
    EventAttendanceHistory, RsvpStatus, TaskWorkflowStatus,
)
from operations.services import create_and_assign_task, respond_event_rsvp, update_task_progress
from organization.models import GrantBundleCode, PositionCode
from organization.permissions import PermissionEngine
from organization.services import (
    GovernanceError, appoint_officer, approve_club_member, bootstrap_organization_catalog,
    grant_delegated_permissions, revoke_permission_grant,
)
from registrations.models import Ticket, TicketStatus
from registrations.services import BookingError, _run_atomic_with_retry, book_tickets


@skipUnless(connection.vendor == "mysql", "InnoDB integration test")
class MySQLBusinessConcurrencyTests(TransactionTestCase):
    def setUp(self):
        catalog = bootstrap_organization_catalog()
        self.dept = catalog["departments"]["SPECIALTY"]
        self.positions = catalog["positions"]
        self.admin = self.user("admin", Role.ADMIN)
        self.member = self.user("member")
        self.peer = self.user("peer")
        for actor in (self.member, self.peer):
            approve_club_member(self.admin, actor, [self.dept])

    def user(self, name, role=Role.MEMBER):
        return User.objects.create_user(
            username=f"perf_{name}", email=f"perf_{name}@example.invalid", role=role,
            account_status=AccountStatus.ACTIVE, email_verified_at=timezone.now(),
        )

    def parallel(self, *operations):
        start = Barrier(len(operations), timeout=10)

        def worker(operation):
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET SESSION innodb_lock_wait_timeout = 4")
                    cursor.execute("SELECT CONNECTION_ID()")
                    thread_id = cursor.fetchone()[0]
                start.wait()
                return thread_id, operation()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=len(operations)) as pool:
            futures = [pool.submit(worker, operation) for operation in operations]
            results = [future.result(timeout=20) for future in futures]
        self.assertEqual(len({identifier for identifier, _ in results}), len(operations))
        return [result for _, result in results]

    def event(self):
        return Event.objects.create(
            name="Synthetic concurrency", location="Synthetic venue", capacity=1,
            starts_at=timezone.now() + timedelta(days=3),
            register_deadline=timezone.now() + timedelta(days=2), status=EventStatus.OPEN,
        )

    def test_only_one_of_two_members_can_get_the_final_ticket(self):
        event = self.event()
        ticket_type = TicketType.objects.create(event=event, name="Synthetic ticket", quota=1, price=0)

        def attempt(pk):
            try:
                return len(book_tickets(User.objects.get(pk=pk), ticket_type.pk, 1))
            except BookingError:
                return 0

        self.assertCountEqual(self.parallel(lambda: attempt(self.member.pk), lambda: attempt(self.peer.pk)), [0, 1])
        ticket_type.refresh_from_db()
        self.assertEqual(ticket_type.sold, 1)
        self.assertEqual(Ticket.objects.filter(ticket_type=ticket_type, status=TicketStatus.CONFIRMED).count(), 1)

    def test_finance_creates_unique_transactions_and_confirms_one_time(self):
        bootstrap_finance_categories()
        category = FundCategory.objects.get(code="THU-QUY")
        maker = self.user("maker", Role.ADMIN)
        checker = self.user("checker", Role.ADMIN)

        def make(name):
            return create_financial_transaction(
                User.objects.get(pk=maker.pk), tx_type=TransactionType.INCOME, category=category,
                title=name, amount=1000,
            ).pk

        ids = self.parallel(lambda: make("Synthetic first"), lambda: make("Synthetic second"))
        self.assertEqual(len(set(ids)), 2)
        self.assertEqual(FinancialTransaction.objects.filter(pk__in=ids).values("tx_code").distinct().count(), 2)

        def approve(actor_id):
            try:
                return review_financial_transaction(
                    User.objects.get(pk=actor_id), FinancialTransaction.objects.get(pk=ids[0]), approve=True,
                ).status
            except GovernanceError:
                return "already-reviewed"

        second_checker = self.user("checker_secondary", Role.ADMIN)
        outcomes = self.parallel(lambda: approve(checker.pk), lambda: approve(second_checker.pk))
        self.assertCountEqual(outcomes, [TransactionStatus.CONFIRMED, "already-reviewed"])
        confirmed = FinancialTransaction.objects.get(pk=ids[0])
        self.assertIn(confirmed.approved_by_id, (checker.pk, second_checker.pk))
        self.assertEqual(confirmed.amount, 1000)
        self.assertEqual(FinancialTransaction.objects.get(pk=ids[1]).status, TransactionStatus.PENDING_APPROVAL)
        with self.assertRaises(PermissionDenied):
            review_financial_transaction(maker, FinancialTransaction.objects.get(pk=ids[1]), approve=True)

    def test_authorization_observes_committed_grant_revocation(self):
        appointment = appoint_officer(
            actor=self.admin, target_user=self.member, position=self.positions[PositionCode.DEPUTY_HEAD],
            department=self.dept,
        )
        grant = grant_delegated_permissions(self.admin, appointment, GrantBundleCode.BUNDLE_TASK_OPS, reason="Synthetic")
        observed, revoked = Signal(), Signal()

        def read_scope():
            results = [PermissionEngine.authorize(
                User.objects.get(pk=self.member.pk), "dept.task.assign", department=self.dept,
            )]
            observed.set()
            self.assertTrue(revoked.wait(8))
            results.append(PermissionEngine.authorize(
                User.objects.get(pk=self.member.pk), "dept.task.assign", department=self.dept,
            ))
            return results

        def revoke():
            self.assertTrue(observed.wait(8))
            revoke_permission_grant(User.objects.get(pk=self.admin.pk), grant)
            revoked.set()

        result, _ = self.parallel(read_scope, revoke)
        self.assertEqual(result, [True, False])
        grant.refresh_from_db()
        self.assertFalse(grant.is_active)
        self.assertEqual(grant.revoked_by_id, self.admin.pk)

    def test_task_progress_and_rsvp_both_persist(self):
        task = create_and_assign_task(
            actor=self.admin, department=self.dept, title="Synthetic task",
            deadline=timezone.now() + timedelta(days=1), assignees=[self.member],
        )
        club_event = ClubEventProfile.objects.create(
            event=self.event(), lead_department=self.dept,
            approval_status=ClubEventApprovalStatus.PUBLISHED,
        )

        def progress():
            actor = User.objects.get(pk=self.member.pk)
            update_task_progress(actor=actor, task=type(task).objects.get(pk=task.pk),
                                 new_status=TaskWorkflowStatus.IN_PROGRESS, progress_percent=40)

        def rsvp():
            respond_event_rsvp(actor=User.objects.get(pk=self.member.pk),
                               club_event=ClubEventProfile.objects.get(pk=club_event.pk), attending=True)

        self.parallel(progress, rsvp)
        assignee = ClubTaskAssignee.objects.get(task=task, user=self.member)
        self.assertEqual((assignee.personal_status, assignee.progress_percent), (TaskWorkflowStatus.IN_PROGRESS, 40))
        attendance = EventAttendance.objects.get(club_event=club_event, user=self.member)
        self.assertEqual(attendance.rsvp_status, RsvpStatus.CONFIRMED_ATTENDING)
        self.assertEqual(EventAttendanceHistory.objects.filter(attendance=attendance).count(), 1)

    def test_innodb_deadlock_retries_without_losing_committed_updates(self):
        left, right = self.member.pk, self.peer.pk
        start_values = dict(User.objects.filter(pk__in=[left, right]).values_list("pk", "authz_version"))
        locked = Barrier(2, timeout=8)
        error_codes = []

        def update(first, second):
            first_attempt = True

            def operation():
                nonlocal first_attempt
                User.objects.select_for_update().get(pk=first)
                if first_attempt:
                    first_attempt = False
                    locked.wait()
                try:
                    User.objects.select_for_update().get(pk=second)
                except OperationalError as exc:
                    error_codes.append(exc.args[0])
                    raise
                User.objects.filter(pk__in=[first, second]).update(authz_version=F("authz_version") + 1)

            return _run_atomic_with_retry(operation)

        self.parallel(lambda: update(left, right), lambda: update(right, left))
        self.assertIn(1213, error_codes)
        self.assertEqual(dict(User.objects.filter(pk__in=[left, right]).values_list("pk", "authz_version")),
                         {pk: version + 2 for pk, version in start_values.items()})

    def test_innodb_lock_wait_timeout_retries_after_holder_commits(self):
        pk = self.member.pk
        baseline = User.objects.get(pk=pk).authz_version
        row_locked, timed_out = Signal(), Signal()
        observed = []

        def hold():
            with transaction.atomic():
                User.objects.select_for_update().get(pk=pk)
                row_locked.set()
                self.assertTrue(timed_out.wait(8))
                User.objects.filter(pk=pk).update(authz_version=F("authz_version") + 1)

        def retry():
            self.assertTrue(row_locked.wait(8))
            with connection.cursor() as cursor:
                cursor.execute("SET SESSION innodb_lock_wait_timeout = 1")

            def operation():
                try:
                    User.objects.select_for_update().get(pk=pk)
                except OperationalError as exc:
                    observed.append(exc.args[0])
                    timed_out.set()
                    raise
                User.objects.filter(pk=pk).update(authz_version=F("authz_version") + 1)

            _run_atomic_with_retry(operation)

        self.parallel(hold, retry)
        self.assertEqual(observed, [1205])
        self.assertEqual(User.objects.get(pk=pk).authz_version, baseline + 2)
