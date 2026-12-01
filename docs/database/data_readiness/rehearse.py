"""Rehearse approved synthetic imports on a freshly migrated isolated database."""
import csv
from datetime import date, timedelta
from decimal import Decimal
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.apps import apps
from django.core.management import call_command
from django.db import connection, IntegrityError
from django.db.models import FileField
from django.utils import timezone

from accounts.models import AccountStatus, Role, User
from accounts.services import set_account_lock_state
from finance.models import AdjustmentDirection, FinancialTransaction, TransactionStatus, TransactionType
from finance.services import compute_club_fund_summary
from organization.importers import _target_identity, run_org_import
from operations.models import ClubTask, ExtensionStatus, TaskReview, TaskSubmission
from operations.services import request_task_extension, review_task_extension
from organization.models import (
    Appointment, ClubMembership, ClubMembershipStatus, DepartmentMembership, DeptMembershipStatus,
    GrantBundleCode, LifecycleEventType, MemberLifecycleEvent, PermissionGrant, PositionCode, UserSkill,
)
from organization.services import (
    approve_club_member, mark_member_left_club, record_lifecycle_event, revoke_permission_grant,
)
from programs.models import ConfidentialDocument, DocumentClassification, DocumentVersion, PracticeSession, TrainingCourse
from programs.services import can_access_document

ROOT = Path(__file__).resolve().parent


def require(condition, code):
    if not condition:
        raise RuntimeError(code)


def verify_finance():
    credit, debit, violations = Decimal(0), Decimal(0), 0
    states = {state.value: FinancialTransaction.objects.filter(status=state).count() for state in TransactionStatus}
    require(all(states[key] for key in (TransactionStatus.PENDING_APPROVAL, TransactionStatus.CONFIRMED,
                                         TransactionStatus.REJECTED)), "FINANCE_FIXTURE_STATUS_MISSING")
    adjustments = FinancialTransaction.objects.filter(tx_type=TransactionType.ADJUSTMENT).count()
    require(adjustments > 0, "FINANCE_ADJUSTMENT_FIXTURE_MISSING")
    entries = FinancialTransaction.objects.filter(status=TransactionStatus.CONFIRMED)
    for kind, direction, amount, maker, checker, when in entries.values_list(
        "tx_type", "adjustment_direction", "amount", "created_by_id", "approved_by_id", "approved_at"
    ):
        violations += int(not checker or checker == maker or when is None)
        if kind == TransactionType.INCOME or (kind, direction) == (TransactionType.ADJUSTMENT, AdjustmentDirection.CREDIT):
            credit += amount
        if kind == TransactionType.EXPENSE or (kind, direction) == (TransactionType.ADJUSTMENT, AdjustmentDirection.DEBIT):
            debit += amount
    actual = compute_club_fund_summary()
    expected = (int(credit), int(debit), int(credit - debit))
    require((actual["confirmed_income"], actual["confirmed_expense"], actual["net_club_balance"]) == expected,
            "FINANCE_CONTENT_MISMATCH")
    require(violations == 0, "MAKER_CHECKER_VIOLATION")
    return {"record_count": FinancialTransaction.objects.count(), "checked_confirmed": entries.count(),
            "statuses": states, "adjustments": adjustments,
            "maker_checker_violations": violations, "misreconciled": 0, "income": expected[0],
            "expense": expected[1], "net": expected[2]}


def verify_operational_fixtures(actor):
    member = User.objects.get(username="thanhvien_daban")
    head = User.objects.get(username="truongban_kt")
    position_codes = set(Appointment.objects.filter(is_active=True).values_list("position__code", flat=True))
    require({PositionCode.CHAIRMAN, PositionCode.DEPT_HEAD, PositionCode.DEPUTY_HEAD, PositionCode.ADVISOR}
            <= position_codes and actor.is_server_admin, "GOVERNANCE_FIXTURE_MISSING")

    task = ClubTask.objects.get(created_by=head, assignees__user=member, title__contains="line mixer B204")
    deadline = task.deadline + timedelta(days=1)
    extension = request_task_extension(actor=member, task=task, requested_deadline=deadline, reason="Synthetic extension")
    review_task_extension(actor=head, extension_request=extension, approved=True, review_note="Synthetic review")
    task.refresh_from_db()
    extension.refresh_from_db()
    require(extension.status == ExtensionStatus.APPROVED and extension.requested_by_id != extension.reviewed_by_id
            and task.deadline == deadline, "EXTENSION_NOT_RECONCILED")

    exiting = User.objects.create_user(username="syn_rehearsal_exit", role=Role.GUEST, email_verified_at=timezone.now())
    approve_club_member(actor, exiting, [task.department])
    left = mark_member_left_club(actor, exiting, as_alumni=False, reason="Synthetic exit")
    locked = User.objects.create_user(username="syn_rehearsal_locked", role=Role.GUEST, email_verified_at=timezone.now())
    approve_club_member(actor, locked, [task.department])
    set_account_lock_state(actor, locked, True, reason="Synthetic account lock")
    locked.refresh_from_db()
    grant = PermissionGrant.objects.get(grantee__username="phoban_cm_uyquyen", bundle_code=GrantBundleCode.BUNDLE_TRAINING_CONTENT)
    grantor = User.objects.get(username="truongban_cm")
    revoke_permission_grant(actor=grantor, grant=grant, reason="Synthetic permission revocation")
    grant.refresh_from_db()
    require(left.status == ClubMembershipStatus.LEFT and locked.is_locked and not grant.is_active
            and grant.revoked_by_id == grantor.pk and grant.revoked_at is not None, "LIFECYCLE_NOT_RECONCILED")

    memberships = set(ClubMembership.objects.values_list("status", flat=True))
    require({ClubMembershipStatus.ACTIVE, ClubMembershipStatus.SUSPENDED, ClubMembershipStatus.LEFT} <= memberships,
            "MEMBERSHIP_FIXTURE_MISSING")
    require(UserSkill.objects.filter(user=member).exists() and TrainingCourse.objects.exists()
            and PracticeSession.objects.exists() and TaskSubmission.objects.exists() and TaskReview.objects.exists(),
            "LEARNING_OR_TASK_FIXTURE_MISSING")
    return {"left": 1, "locked": 1, "grant_revoked": 1, "extension_approved": 1}


def verify_files(actor, guest):
    classifications = set(ConfidentialDocument.objects.values_list("classification", flat=True))
    require({DocumentClassification.PUBLIC, DocumentClassification.CLUB_INTERNAL, DocumentClassification.RESTRICTED}
            <= classifications, "DOCUMENT_CLASSIFICATION_FIXTURE_MISSING")
    checked, missing = 0, 0
    for model in apps.get_models():
        for field in model._meta.concrete_fields:
            if isinstance(field, FileField):
                for name in model.objects.exclude(**{field.name: ""}).exclude(**{field.name + "__isnull": True}).values_list(field.name, flat=True):
                    checked += 1
                    missing += int(not field.storage.exists(name))
    require(missing == 0, "MISSING_FILES")
    docs = 0
    for version in DocumentVersion.objects.select_related("document"):
        with version.file.open("rb") as file:
            checksum = hashlib.file_digest(file, "sha256").hexdigest()
        require(checksum == version.checksum_sha256, "VAULT_CHECKSUM_MISMATCH")
        require(can_access_document(actor, version.document) and not can_access_document(guest, version.document), "VAULT_ACL_MISMATCH")
        docs += 1
    require(docs > 0, "NO_VAULT_FIXTURES")
    return {"refs": checked, "missing": missing, "vault_checksums": docs, "acl_mismatches": 0}


def import_templates(actor):
    counts = {key: 0 for key in ("valid", "created", "updated", "skipped", "rejected", "duplicates", "rolled_back", "reconciled")}
    for pass_no in (0, 1):
        for kind in ("structure", "members", "appointments", "skills", "history"):
            options = {"kind": kind, "file_path": ROOT / "templates" / (kind + ".csv"),
                       "actor": actor if kind == "appointments" else None}
            preview = run_org_import(**options)
            require(preview.ok, "TEMPLATE_DRY_RUN_REJECTED:" + kind + ":" + str(preview.errors))
            result = run_org_import(**options, dry_run=False, approval_token=preview.approval_token)
            require(result.ok, "TEMPLATE_EXECUTION_REJECTED:" + kind + ":" + str(result.errors))
            require(result.created == (1 if pass_no == 0 else 0), "PASSES_NOT_IDEMPOTENT")
            counts["valid"] += result.total_rows
            for key in counts.keys() - {"valid"}:
                counts[key] += getattr(result, key)
    user = User.objects.get(username="syn_template_member")
    require(not user.is_superuser and not user.is_staff and not user.has_usable_password() and user.role == Role.MEMBER,
            "UNEXPECTED_IMPORTED_AUTHORITY")
    require(not user.groups.exists() and not user.user_permissions.exists(), "UNEXPECTED_IMPORTED_AUTHORITY")
    with (ROOT / "templates" / "members.csv").open(encoding="utf-8-sig", newline="") as source:
        row = next(csv.DictReader(source))
    membership = ClubMembership.objects.get(user=user)
    department = DepartmentMembership.objects.select_related("department").get(user=user)
    event = MemberLifecycleEvent.objects.select_related("department").get(user=user, event_type=LifecycleEventType.APPROVED_CLUB)
    joined = date.fromisoformat(row["joined_at"])
    checks = {
        "profile": (user.full_name, user.display_name, user.school) == (row["full_name"], row["display_name"], row["school"]),
        "normalized_identity": (
            user.email, user.normalized_email, user.email_canonical, user.phone, user.normalized_phone, user.mssv,
        ) == (row["email"], row["email"], row["email"], row["phone"], row["phone"], row["mssv"]),
        "club_membership": (membership.member_code, membership.status, membership.joined_at)
        == (row["member_code"], ClubMembershipStatus.ACTIVE, joined),
        "department_membership": (department.department.code, department.status, department.joined_at)
        == (row["department_code"], DeptMembershipStatus.ACTIVE, joined),
        "lifecycle_event": (
            event.department_id, event.title, event.note, event.actor_id, event.metadata, event.created_at is not None,
        ) == (department.department_id, "Nhập hồ sơ thành viên KMG", row["note"], None, {}, True),
    }
    mismatches = [group for group, matches in checks.items() if not matches]
    require(not mismatches, "MEMBER_CREATION_CONTENT_MISMATCH:" + ",".join(mismatches))
    return counts, {"rows": 1, "groups": list(checks), "mismatches": mismatches}


def profile_update_rehearsal():
    user = User.objects.create_user(
        username="syn_rehearsal_existing", full_name="Synthetic Existing", display_name="Synthetic Previous",
        school="Synthetic School", email="syn_existing@example.invalid", role=Role.LEAD,
        account_status=AccountStatus.ACTIVE,
    )
    dept = DepartmentMembership.objects.get(user__username="syn_template_member").department
    ClubMembership.objects.create(user=user, member_code="SYN-EXISTING", status=ClubMembershipStatus.ACTIVE)
    DepartmentMembership.objects.create(user=user, department=dept)
    record_lifecycle_event(user, LifecycleEventType.APPROVED_CLUB, "Synthetic existing approval", department=dept)

    def related_state():
        return {
            "club_membership": list(ClubMembership.objects.filter(user=user).values()),
            "department_membership": list(DepartmentMembership.objects.filter(user=user).values()),
            "lifecycle_event": list(MemberLifecycleEvent.objects.filter(user=user).values()),
            "authority": (user.role, user.account_status, user.is_staff, user.is_superuser,
                          list(user.groups.values_list("pk", flat=True)), list(user.user_permissions.values_list("pk", flat=True))),
        }

    previous_state = related_state()
    with TemporaryDirectory() as directory:
        path = Path(directory) / "synthetic-update.csv"
        path.write_text(
            "username,full_name,display_name,school,department_code\n"
            "syn_rehearsal_existing,  Synthetic Updated  , Synthetic Display , ,SPECIALTY\n",
            encoding="utf-8",
        )
        options = {"kind": "members", "file_path": path, "update_existing": True}
        preview = run_org_import(**options)
        require(preview.ok and preview.planned["updated"] == 1, "PROFILE_UPDATE_PLAN_MISMATCH")
        user.refresh_from_db()
        require(user.full_name == "Synthetic Existing" and related_state() == previous_state, "PROFILE_PREVIEW_WROTE")
        result = run_org_import(**options, dry_run=False, approval_token=preview.approval_token)
        require(result.ok and (result.updated, result.reconciled) == (1, 1), "PROFILE_UPDATE_NOT_RECONCILED")
        again = run_org_import(**options)
        rerun = run_org_import(**options, dry_run=False, approval_token=again.approval_token)
        require(rerun.ok and (rerun.created, rerun.updated, rerun.skipped) == (0, 0, 1), "PROFILE_RERUN_NOT_IDEMPOTENT")

    user.refresh_from_db()
    checks = {group: actual == previous_state[group] for group, actual in related_state().items()}
    checks["profile"] = (user.full_name, user.display_name, user.school, user.email) == (
        "Synthetic Updated", "Synthetic Display", "Synthetic School", "syn_existing@example.invalid",
    )
    mismatches = [group for group, matches in checks.items() if not matches]
    require(not mismatches, "MEMBER_UPDATE_CONTENT_MISMATCH:" + ",".join(mismatches))
    return {"rows": result.reconciled, "rerun_skipped": rerun.skipped, "groups": list(checks), "mismatches": mismatches}


def fault_rehearsal():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "synthetic-faults.csv"
        path.write_text("username,full_name,joined_at\nsyn_undo_a,Fixture A,2026-01-01\nsyn_undo_b,Fixture B,2026-01-01\n", encoding="utf-8")
        preview = run_org_import(kind="members", file_path=path)
        require(preview.ok, "FAULT_FIXTURE_INVALID")

        def injected(**kwargs):
            if kwargs["user"].username == "syn_undo_b":
                require(ClubMembership.objects.filter(user__username__startswith="syn_undo_").count() == 2, "FAULT_NOT_AFTER_WRITE")
                raise IntegrityError("synthetic rollback marker")
            return record_lifecycle_event(**kwargs)

        with patch("organization.importers.record_lifecycle_event", side_effect=injected):
            result = run_org_import(kind="members", file_path=path, dry_run=False, approval_token=preview.approval_token)
        require(not result.ok and result.rolled_back == 1 and result.attempted == 2, "ROLLBACK_NOT_REPORTED")
        require(not User.objects.filter(username__startswith="syn_undo_").exists(), "ROLLBACK_NOT_ATOMIC")

        def corrupt_first_profile(**kwargs):
            event = record_lifecycle_event(**kwargs)
            if kwargs["user"].username == "syn_undo_b":
                require(MemberLifecycleEvent.objects.filter(user__username__startswith="syn_undo_").count() == 2,
                        "FAULT_NOT_AFTER_WRITE")
                require(User.objects.filter(username="syn_undo_a").update(full_name="Changed after write") == 1,
                        "FAULT_NOT_INJECTED")
            return event

        with patch("organization.importers.record_lifecycle_event", side_effect=corrupt_first_profile):
            mismatch = run_org_import(kind="members", file_path=path, dry_run=False, approval_token=preview.approval_token)
        require(mismatch.errors == [{"row": 2, "field": "", "code": "CONTENT_MISMATCH"}]
                and (mismatch.attempted, mismatch.rolled_back, mismatch.reconciled) == (2, 2, 0),
                "POST_WRITE_MISMATCH_NOT_REPORTED")
        remaining = User.objects.filter(username__startswith="syn_undo_").count()
        require(remaining == 0, "MISMATCH_ROLLBACK_NOT_ATOMIC")
        path.write_text("username,full_name,joined_at\nsyn_invalid,Fixture,2026-02-30\n", encoding="utf-8")
        invalid = run_org_import(kind="members", file_path=path)
        require(not invalid.ok and invalid.rejected == 1 and not invalid.approval_token, "INVALID_ROW_ACCEPTED")
        path.write_text("username,full_name,joined_at\nsyn_dup,Fixture,2026-01-01\nsyn_dup,Fixture,2026-01-01\n", encoding="utf-8")
        duplicate = run_org_import(kind="members", file_path=path)
        require(not duplicate.ok and duplicate.duplicates == 1 and not duplicate.approval_token, "DUPLICATE_ACCEPTED")
        return {"attempts": result.attempted, "completed_rows_rolled_back": result.rolled_back,
                "writes_remaining": 0, "invalid_rejected": invalid.rejected,
                "duplicates_rejected": duplicate.duplicates,
                "post_write_mismatch": {"group": "profile", "errors": mismatch.errors,
                                        "completed_rows_rolled_back": mismatch.rolled_back, "writes_remaining": remaining}}


def run():
    require(connection.vendor == "mysql", "ISOLATED_MYSQL_REQUIRED")
    _target_identity()
    scale = os.environ.get("KMG_REHEARSAL_SCALE", "smoke")
    require(scale in ("smoke", "medium"), "UNAPPROVED_REHEARSAL_SCALE")
    require(not connection.introspection.table_names(), "FRESH_DATABASE_REQUIRED")
    call_command("migrate", interactive=False, verbosity=0)
    require(not User.objects.exists(), "FRESH_DATABASE_REQUIRED")
    output = StringIO()
    call_command("bootstrap_kmg", stdout=output)
    call_command("seed_kmg", stdout=output)
    output = StringIO()
    call_command("seed_staging", seed=2026, scale=scale, stdout=output)
    payload = json.loads(output.getvalue())
    actor = User.objects.create_superuser(username="syn_rehearsal_actor", email="syn_rehearsal_actor@example.invalid")
    guest = User.objects.create_user(username="syn_rehearsal_guest", role=Role.GUEST)
    imports, member_create = import_templates(actor)
    member_update = profile_update_rehearsal()
    fault = fault_rehearsal()
    operational = verify_operational_fixtures(actor)
    connection.check_constraints()
    finance = verify_finance()
    files = verify_files(actor, guest)
    report = {"synthetic": True, "seed": 2026, "scale": scale, "staging": payload["counts"], "imports": imports,
              "member_content": {"created": member_create, "updated": member_update},
              "rollback": fault, "operations": operational, "finance": finance, "files": files, "confirmed_fk_orphans": 0,
              "data_access_changes_outside_policy": 0}
    print("SQL_TASK_02=" + json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    run()
