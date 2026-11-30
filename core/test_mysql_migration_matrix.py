"""Bộ kiểm thử tích hợp MySQL 8.4 toàn diện cho SQL-TASK-01 (SQL-T01 .. SQL-T25)."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import OperationalError, connection
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from deployment.sqlite_to_mysql import (
    MigrationAbortError,
    STATUS_BLOCKED_UNKNOWN,
    STATUS_EXCLUDED_APPROVED,
    STATUS_MIGRATE,
    STATUS_REMAP,
    _canonical_row_bytes,
    _update_row_sha256,
    backup_sqlite_source,
    run_sqlite_to_mysql_migration,
)

_BUILDER_SCRIPT = r'''
import hashlib, json, os, sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings_test"
sqlite_path = Path(sys.argv[1])
media_root = Path(sys.argv[2])
vault_root = Path(sys.argv[3])
media_root.mkdir(parents=True, exist_ok=True)
vault_root.mkdir(parents=True, exist_ok=True)

import django
django.setup()

from django.conf import settings
from django.contrib.admin.models import LogEntry, ADDITION
from django.contrib.auth.models import Group, Permission as DjangoPermission
from django.contrib.contenttypes.models import ContentType
from django.contrib.sessions.models import Session
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.utils import timezone

settings.DATABASES["default"]["NAME"] = sqlite_path
settings.MEDIA_ROOT = media_root
settings.PRIVATE_VAULT_ROOT = vault_root

call_command("migrate", verbosity=0, interactive=False)

from accounts.models import AccountStatus, AuditLog, Role, User, UserProfile
from aiassist.models import AIInteractionLog, ClubKnowledge, MusicLearningProfile, MusicPracticeLog
from evaluations.models import (
    EvaluationCriterion, EvaluationCriterionScore, EvaluationCycle,
    EvaluationStatus, MemberEvaluation, OverallRating,
)
from events.models import Event, EventCategory, EventStatus, EventVisibility, TicketType
from feedback.models import Feedback
from finance.models import (
    AdjustmentDirection, FinancialTransaction, FundCategory, FundCategoryType,
    MemberContribution, TransactionStatus, TransactionType,
)
from notifications.models import Notification, NotificationKind, ReminderStage, ReminderTargetType, ScheduledReminder
from operations.models import (
    CheckinStatus, ClubEventApprovalStatus, ClubEventProfile, ClubEventScope,
    ClubTask, EventAttendance, EventDeptRoleType, RsvpStatus, TaskPriority,
)
from organization.models import (
    ClubMembership, ClubMembershipStatus, Department, DepartmentMembership,
    DeptMembershipStatus, GrantBundleCode, LifecycleEventType,
    MembershipApplication, PermissionGrant, PolicyVersion, Position, PositionCode,
    ResourceAccessRule, ResourceClassification, ScopeType, Skill, SkillProficiency,
)
from organization.services import (
    appoint_officer, approve_club_member, bootstrap_organization_catalog,
    declare_user_skill, grant_delegated_permissions, revoke_permission_grant,
    verify_user_skill,
)
from organizing.models import Department as LegacyDept, Expense as LegacyExpense, Task as LegacyTask
from programs.models import (
    AclPermissionLevel, AclSubjectType, ConfidentialDocument, DepartmentProposal,
    DocumentACLEntry, DocumentClassification, DocumentVersion, ProposalScope, ProposalType,
    TrainingCourse, TrainingEnrollment,
)
from public_portal.models import ContactSubmission
from recruitment.models import Application as LegacyApp, RecruitmentRound
from registrations.models import Ticket, TicketStatus, TicketTransfer
from social.crypto import encrypt_message_text, generate_wrapped_dek, unwrap_dek
from social.models import (
    ChatAttachment, ChatMessage, Conversation, ConversationMember, ConversationMemberRole,
    ConversationType, SocialComment, SocialPost, SocialPostVisibility,
)

now = timezone.now()
cat = bootstrap_organization_catalog()
depts = cat["departments"]
positions = cat["positions"]
dept_cm = depts["SPECIALTY"]
dept_tt = depts["MEDIA_EVENT"]

def mk_user(uname, full_name, role=Role.MEMBER, email="", phone="", mssv=None, locked=False, superuser=False):
    u = User.objects.create_user(
        username=uname,
        password="TestPassword!123",
        email=email,
        full_name=full_name,
        display_name=full_name,
        phone=phone,
        mssv=mssv,
        role=role,
        is_superuser=superuser,
        is_staff=superuser,
        is_locked=locked,
        account_status=AccountStatus.LOCKED if locked else AccountStatus.ACTIVE,
        email_verified_at=now if email else None,
    )
    UserProfile.objects.create(user=u, bio=f"Hồ sơ {full_name}", privacy_show_email=True)
    return u

u_admin = mk_user("mig_admin", "Quản Trị Viên", Role.ADMIN, "mig_admin@example.invalid", "0991000001", "AT990001", superuser=True)
u_chair = mk_user("mig_chair", "Chủ Nhiệm Mẫu", Role.LEAD, "mig_chair@example.invalid", "0991000002", "AT990002")
u_vice = mk_user("mig_vice", "Phó Chủ Nhiệm Mẫu", Role.LEAD, "mig_vice@example.invalid", "0991000003", "AT990003")
u_advisor = mk_user("mig_advisor", "Cố Vấn Độc Lập", Role.MEMBER, "mig_adv@example.invalid", "0991000004", "AT990004")
u_head = mk_user("mig_head", "Trưởng Ban Chuyên Môn", Role.LEAD, "mig_head@example.invalid", "0991000005", "AT990005")
u_dep_ok = mk_user("mig_dep_ok", "Phó Ban Ủy Quyền", Role.STAFF, "mig_dep1@example.invalid", "0991000006", "AT990006")
u_dep_rev = mk_user("mig_dep_rev", "Phó Ban Bị Thu Hồi", Role.STAFF, "mig_dep2@example.invalid", "0991000007", "AT990007")
u_member = mk_user("mig_member", "Nguyễn Thảo My 🎸", Role.MEMBER, "mig_mem@example.invalid", "0991000008", "AT990008")
u_locked = mk_user("mig_locked", "Tài Khoản Bị Khóa", Role.MEMBER, "mig_lock@example.invalid", "0991000009", "AT990009", locked=True)
u_guest = mk_user("mig_guest", "Khách Tham Gia 🎶", Role.GUEST, "mig_guest@example.invalid", "0991000010", "AT990010")
u_blank = mk_user("mig_blank", "Người Dùng Trống", Role.GUEST, "", "", None)

# Permissions + Groups (REMAP)
grp = Group.objects.create(name="KMG_TEST_GRP")
dp = DjangoPermission.objects.filter(codename="view_event").first() or DjangoPermission.objects.first()
grp.permissions.add(dp)
u_member.groups.add(grp)
u_member.user_permissions.add(dp)

# Membership & Appointments & Delegations
ClubMembership.objects.create(user=u_chair, member_code="KMG-MIG-0001", status=ClubMembershipStatus.ACTIVE, approved_by=u_admin)
DepartmentMembership.objects.create(user=u_chair, department=dept_cm, status=DeptMembershipStatus.ACTIVE)
appoint_officer(actor=u_admin, target_user=u_chair, position=positions[PositionCode.CHAIRMAN], term_label="2026-2027")

approve_club_member(actor=u_chair, target_user=u_vice, departments=[dept_tt])
appt_vice = appoint_officer(actor=u_admin, target_user=u_vice, position=positions[PositionCode.VICE_CHAIRMAN], term_label="2026-2027")
grant_delegated_permissions(actor=u_chair, bound_appointment=appt_vice, bundle_code=GrantBundleCode.PORTFOLIO_FINANCE_DOC, reason="Phụ trách tài chính")

approve_club_member(actor=u_chair, target_user=u_advisor, departments=[dept_cm])
appoint_officer(actor=u_admin, target_user=u_advisor, position=positions[PositionCode.ADVISOR], term_label="2026-2027")

approve_club_member(actor=u_chair, target_user=u_head, departments=[dept_cm])
appoint_officer(actor=u_admin, target_user=u_head, position=positions[PositionCode.DEPT_HEAD], department=dept_cm, term_label="2026-2027")

approve_club_member(actor=u_chair, target_user=u_dep_ok, departments=[dept_cm])
appt_dep1 = appoint_officer(actor=u_head, target_user=u_dep_ok, position=positions[PositionCode.DEPUTY_HEAD], department=dept_cm, term_label="2026-2027")
grant_delegated_permissions(actor=u_head, bound_appointment=appt_dep1, bundle_code=GrantBundleCode.BUNDLE_TASK_OPS, department=dept_cm, reason="Ủy quyền việc")

approve_club_member(actor=u_chair, target_user=u_dep_rev, departments=[dept_cm])
appt_dep2 = appoint_officer(actor=u_head, target_user=u_dep_rev, position=positions[PositionCode.DEPUTY_HEAD], department=dept_cm, term_label="2026-2027")
rev_grant = grant_delegated_permissions(actor=u_head, bound_appointment=appt_dep2, bundle_code=GrantBundleCode.BUNDLE_TASK_OPS, department=dept_cm, reason="Tạm cấp")
revoke_permission_grant(actor=u_head, grant=rev_grant, reason="Thu hồi kiểm thử")

approve_club_member(actor=u_chair, target_user=u_member, departments=[dept_cm, dept_tt])
approve_club_member(actor=u_chair, target_user=u_locked, departments=[dept_cm])

skill_g = Skill.objects.get(code="GUITAR_ACOUSTIC")
us = declare_user_skill(user=u_member, skill=skill_g, proficiency=SkillProficiency.ADVANCED, experience_note="Fingerstyle 🎸")
verify_user_skill(actor=u_head, user_skill=us, department=dept_cm, approved=True, review_note="Đạt chuẩn")

MembershipApplication.objects.create(user=u_guest, primary_department=dept_cm, motivation="Muốn học guitar")
PolicyVersion.objects.create(policy_key="MIG_POL", version_number=1, title="Chính sách mẫu", config={"max_absences": 3}, approved_by=u_chair)
rar = ResourceAccessRule.objects.create(resource_code="ACL-MIG-01", title="Tài liệu ACL mẫu", department=dept_cm, classification=ResourceClassification.RESTRICTED_ACL, created_by=u_head)
rar.allowed_users.add(u_member)
rar.allowed_positions.add(positions[PositionCode.DEPT_HEAD])

# Legacy organizing + recruitment
ld = LegacyDept.objects.create(name="Ban Nhạc Cũ", slug="ban-nhac-cu", lead=u_head)
ld.members.add(u_member)
LegacyTask.objects.create(title="Việc cũ", department=ld, assignee=u_member, created_by=u_head)
rr = RecruitmentRound.objects.create(name="Đợt tuyển mẫu", opens_at=now - timedelta(days=1), closes_at=now + timedelta(days=5), created_by=u_chair)
rr.departments.add(ld)
LegacyApp.objects.create(round=rr, user=u_guest, department=ld, strengths="Hát", motivation="Yêu nhạc")

# Events, Tickets, Transfers, Attendance, Feedback
ev = Event.objects.create(
    name="Đêm Nhạc KMG Tiếng Việt 🎶",
    description="Acoustic Show",
    location="Hội trường A2",
    category=EventCategory.MUSIC,
    starts_at=now + timedelta(days=10),
    ends_at=now + timedelta(days=10, hours=3),
    register_deadline=now + timedelta(days=8),
    capacity=100,
    budget=2000000,
    status=EventStatus.OPEN,
    visibility=EventVisibility.PUBLIC,
    created_by=u_chair,
)
ev.cover.save("mig_cover.png", ContentFile(b"\x89PNG\r\n\x1a\n" + b"0" * 32), save=True)
tt = TicketType.objects.create(event=ev, name="Vé chuẩn", price=50000, quota=50, sold=2)
t1 = Ticket.objects.create(event=ev, ticket_type=tt, user=u_member, status=TicketStatus.CONFIRMED, booking_ref="MIGREF01", price=50000, confirmed_at=now)
t2 = Ticket.objects.create(event=ev, ticket_type=tt, user=u_guest, status=TicketStatus.PENDING, booking_ref="MIGREF02", price=50000)
TicketTransfer.objects.create(ticket=t1, from_user=u_guest, to_user=u_member, old_code="OLDMIGCODE01")
Feedback.objects.create(event=ev, user=u_member, rating=5, content="Rất tuyệt vời 🎸")

ce = ClubEventProfile.objects.create(event=ev, event_scope=ClubEventScope.PUBLIC_SHOW, approval_status=ClubEventApprovalStatus.PUBLISHED, lead_department=dept_cm, proposed_by=u_head, approved_by=u_chair, approved_at=now, published_at=now)
EventAttendance.objects.create(club_event=ce, user=u_member, rsvp_status=RsvpStatus.CONFIRMED_ATTENDING, checkin_status=CheckinStatus.PRESENT, checked_in_by=u_head, checked_in_at=now)

# Tasks, Proposals (DecimalField), Documents + PrivateVault + ACL
task = ClubTask.objects.create(title="Dàn dựng tiết mục 🎸", department=dept_cm, event=ev, deadline=now + timedelta(days=3), priority=TaskPriority.HIGH, created_by=u_head)
DepartmentProposal.objects.create(
    code="PROP-MIG-01",
    title="Đề xuất Workshop Guitar",
    proposal_type=ProposalType.TRAINING,
    scope=ProposalScope.DEPARTMENT,
    department=dept_cm,
    proposer=u_member,
    summary="Đào tạo cơ bản",
    estimated_budget=Decimal("12345678"),
)
doc = ConfidentialDocument.objects.create(code="DOC-MIG-SEC", title="Tài liệu Mật KMG", department=dept_cm, classification=DocumentClassification.RESTRICTED, owner=u_head)
doc.recommended_skills.add(skill_g)
doc_bytes = b"%PDF-1.4\n%KMG Vault Test PDF\n"
dv = DocumentVersion.objects.create(
    document=doc,
    version_number=1,
    original_filename="secret_score.pdf",
    content_type="application/pdf",
    file_size=len(doc_bytes),
    checksum_sha256=hashlib.sha256(doc_bytes).hexdigest(),
    uploaded_by=u_head,
)
dv.file.save("secret_score.pdf", ContentFile(doc_bytes), save=True)
DocumentACLEntry.objects.create(document=doc, subject_type=AclSubjectType.USER, user=u_member, permission_level=AclPermissionLevel.DOWNLOAD, granted_by=u_head)

course = TrainingCourse.objects.create(department=dept_cm, title="Guitar Acoustic K1", location="B204", starts_at=now + timedelta(days=2), ends_at=now + timedelta(days=2, hours=2), created_by=u_head)
TrainingEnrollment.objects.create(course=course, user=u_member)

# Evaluations
cyc = EvaluationCycle.objects.create(code="MIG-2026Q4", name="Kỳ mẫu", starts_on=now.date(), ends_on=(now + timedelta(days=30)).date(), created_by=u_chair)
mev = MemberEvaluation.objects.create(cycle=cyc, member=u_member, department=dept_cm, status=EvaluationStatus.CONFIRMED, overall_rating=OverallRating.STRONG, telemetry_snapshot={"tasks": 1}, drafted_by=u_head, finalized_by=u_chair, finalized_at=now)
EvaluationCriterionScore.objects.create(evaluation=mev, criterion=EvaluationCriterion.PROFESSIONAL_SKILL, rating_level=5, comment="Tốt")

# Finance: CONFIRMED INCOME, CONFIRMED EXPENSE, PENDING, REJECTED, ADJUSTMENT CREDIT & DEBIT, plus legacy_expense
cat_in = FundCategory.objects.create(code="MIG-IN", name="Thu mẫu", tx_type=FundCategoryType.INCOME)
cat_ex = FundCategory.objects.create(code="MIG-EX", name="Chi mẫu", tx_type=FundCategoryType.EXPENSE)
cat_adj = FundCategory.objects.create(code="MIG-ADJ", name="Điều chỉnh mẫu", tx_type=FundCategoryType.ADJUSTMENT)
lexp = LegacyExpense.objects.create(event=ev, title="Chi loa mẫu", amount=120000, paid_by=u_head, created_by=u_chair)

tx_in = FinancialTransaction.objects.create(
    tx_code="TX-MIG-IN1", tx_type=TransactionType.INCOME, status=TransactionStatus.CONFIRMED,
    category=cat_in, department=dept_cm, title="Thu quỹ mẫu", amount=500000,
    created_by=u_head, approved_by=u_vice, approved_at=now,
)
FinancialTransaction.objects.create(
    tx_code="TX-MIG-EX1", tx_type=TransactionType.EXPENSE, status=TransactionStatus.CONFIRMED,
    category=cat_ex, department=dept_cm, legacy_expense=lexp, title="Chi loa mẫu", amount=120000,
    created_by=u_head, approved_by=u_vice, approved_at=now,
)
FinancialTransaction.objects.create(
    tx_code="TX-MIG-PEND", tx_type=TransactionType.EXPENSE, status=TransactionStatus.PENDING_APPROVAL,
    category=cat_ex, department=dept_cm, title="Chờ duyệt", amount=80000, created_by=u_head,
)
FinancialTransaction.objects.create(
    tx_code="TX-MIG-REJ", tx_type=TransactionType.EXPENSE, status=TransactionStatus.REJECTED,
    category=cat_ex, department=dept_cm, title="Từ chối", amount=40000, created_by=u_head,
)
FinancialTransaction.objects.create(
    tx_code="TX-MIG-ADJC", tx_type=TransactionType.ADJUSTMENT, adjustment_direction=AdjustmentDirection.CREDIT,
    adjusted_from=tx_in, status=TransactionStatus.CONFIRMED, category=cat_adj, department=dept_cm,
    title="Bù tăng", amount=30000, created_by=u_head, approved_by=u_vice, approved_at=now,
)
FinancialTransaction.objects.create(
    tx_code="TX-MIG-ADJD", tx_type=TransactionType.ADJUSTMENT, adjustment_direction=AdjustmentDirection.DEBIT,
    adjusted_from=tx_in, status=TransactionStatus.CONFIRMED, category=cat_adj, department=dept_cm,
    title="Giảm trừ", amount=10000, created_by=u_head, approved_by=u_vice, approved_at=now,
)
MemberContribution.objects.create(member=u_member, department=dept_cm, period_label="2026-11", title="Quỹ tháng", amount=50000, ledger_transaction=tx_in, recorded_by=u_head)

# Encrypted Chat + Social + Notifications + AI + Portal + System
wrapped_dek = generate_wrapped_dek()
conv = Conversation.objects.create(conv_type=ConversationType.CUSTOM_GROUP, title="Phòng tập KMG 🎶", encrypted_dek=wrapped_dek, created_by=u_head)
ConversationMember.objects.create(conversation=conv, user=u_member, member_role=ConversationMemberRole.OWNER)
ConversationMember.objects.create(conversation=conv, user=u_head, member_role=ConversationMemberRole.MEMBER)
iv, ct = encrypt_message_text(dek=unwrap_dek(wrapped_dek), plaintext="Tin nhắn mật KMG 🎶 Tiếng Việt có dấu", conversation_id=conv.id, sender_id=u_member.id)
cmsg = ChatMessage.objects.create(conversation=conv, sender=u_member, iv_nonce=iv, ciphertext=ct, has_attachment=True)
att_bytes = b"\x89PNG\r\n\x1a\nchat"
catt = ChatAttachment.objects.create(message=cmsg, original_filename="tab.png", content_type="image/png", file_size=len(att_bytes), checksum_sha256=hashlib.sha256(att_bytes).hexdigest())
catt.file.save("tab.png", ContentFile(att_bytes), save=True)

post = SocialPost.objects.create(author=u_member, department=dept_cm, visibility=SocialPostVisibility.DEPARTMENT, content="Bài viết Tiếng Việt 🎸")
cmt = SocialComment.objects.create(post=post, author=u_head, content="Hay quá!")
cmt.mentioned_users.add(u_member)

Notification.objects.create(user=u_member, kind=NotificationKind.ANNOUNCEMENT, title="Thông báo mẫu", message="Nội dung")
ScheduledReminder.objects.create(target_type=ReminderTargetType.CLUB_TASK, target_id=task.id, recipient=u_member, stage=ReminderStage.ASSIGNED, sent_in_app=True)
ClubKnowledge.objects.create(knowledge_id="KMG-MIG-01", title="FAQ mẫu", content="Nội dung", source_urls=["https://example.invalid"])
AIInteractionLog.objects.create(question="Hỏi mẫu", intent="general", source="rules")
mlp = MusicLearningProfile.objects.create(user=u_member, instrument="Guitar", active_plan={"week": 1})
MusicPracticeLog.objects.create(profile=mlp, focus_topic="Hợp âm F", duration_minutes=25)
ContactSubmission.objects.create(full_name="Khách Liên Hệ", email="contact@example.invalid", message="Xin hỏi thông tin")
AuditLog.write(u_chair, "MIG_FIXTURE", target="system", note="Khởi tạo fixture", metadata={"ok": True})

# Session (EXCLUDED_APPROVED) & Admin LogEntry (REMAP)
Session.objects.create(session_key="migsessionkey0001", session_data="e30=", expire_date=now + timedelta(days=7))
ct_event = ContentType.objects.get_for_model(Event)
LogEntry.objects.create(user_id=u_admin.id, content_type_id=ct_event.id, object_id=str(ev.id), object_repr="Event", action_flag=ADDITION, change_message="Created")
'''


@unittest.skipUnless(connection.vendor == "mysql", "Requires live MySQL 8.4 (CI test-mysql-redis)")
class RealMySqlMigrationMatrixTests(TransactionTestCase):
    """Kiểm chứng đầy đủ 25 kịch bản thực tế SQL-T01 .. SQL-T25 trên MySQL 8.4."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._master_tmp = tempfile.TemporaryDirectory(prefix="kmg-mig-matrix-", ignore_cleanup_errors=True)
        cls.master_root = Path(cls._master_tmp.name)
        cls.master_sqlite = cls.master_root / "master.sqlite3"
        cls.master_media = cls.master_root / "media"
        cls.master_vault = cls.master_root / "private_vault"
        env = dict(os.environ)
        env["KMG_TEST_DB_ENGINE"] = "sqlite"
        res = subprocess.run(
            [sys.executable, "-c", _BUILDER_SCRIPT, str(cls.master_sqlite), str(cls.master_media), str(cls.master_vault)],
            env=env,
            cwd=str(Path(settings.BASE_DIR)),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Builder failed: {res.stderr}\n{res.stdout}")

    def setUp(self):
        super().setUp()
        self.enterContext(self._with_storage())

    @classmethod
    def tearDownClass(cls):
        cls._master_tmp.cleanup()
        super().tearDownClass()

    def _copy_master(self, tmp_dir: Path, name: str = "src.sqlite3") -> Path:
        dst = tmp_dir / name
        shutil.copy2(self.master_sqlite, dst)
        return dst

    def _with_storage(self):
        return override_settings(MEDIA_ROOT=self.master_media, PRIVATE_VAULT_ROOT=self.master_vault)

    # SQL-T01 & SQL-T02
    def test_sql_t01_t02_inventory_and_valid_mysql_dry_run(self):
        from accounts.models import User

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            src = self._copy_master(Path(tmp))
            with self._with_storage():
                rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.mysql_schema_status, "VERIFIED")
            self.assertTrue(rep.mysql_schema_checked)
            self.assertEqual(rep.unknown_tables, [])
            self.assertIn("django_session", rep.excluded_tables)
            self.assertIn("django_migrations", rep.excluded_tables)
            self.assertEqual(rep.table_inventory.get("django_content_type"), STATUS_REMAP)
            self.assertEqual(rep.table_inventory.get("auth_permission"), STATUS_REMAP)
            self.assertEqual(rep.table_inventory.get("organizing_department_members"), STATUS_MIGRATE)
            self.assertEqual(User.objects.count(), 0)

    def test_file_references_block_dry_run_and_execute_before_writes(self):
        from accounts.models import User
        from django.core.management import call_command, CommandError
        from io import StringIO

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            vault = tmp_dir / "vault"
            vault.mkdir()
            (tmp_dir / "outside.pdf").write_bytes(b"fixture")
            with sqlite3.connect(src) as sq:
                sq.execute("UPDATE programs_documentversion SET file = ?", ("../outside.pdf",))
            sq.close()
            with override_settings(MEDIA_ROOT=tmp_dir / "media", PRIVATE_VAULT_ROOT=vault):
                dry = run_sqlite_to_mysql_migration(source_sqlite=src)
                executed = run_sqlite_to_mysql_migration(
                    source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "backups"
                )
                with self.assertRaises(CommandError):
                    call_command("migrate_sqlite_to_mysql", source=str(src), stdout=StringIO())
            for report in (dry, executed):
                self.assertFalse(report.ok)
                self.assertEqual(report.failed_stage, "SOURCE_FILE_REFERENCES", report.errors)
                self.assertEqual(report.error_type, "UnavailableSourceFiles")
                self.assertIn("programs_documentversion.file", report.media_reconciliation["missing_referenced_files"])
                self.assertNotIn("outside.pdf", str(report.as_dict()))
                self.assertEqual(report.target_rows, {})
            self.assertEqual(User.objects.count(), 0)

    def test_execute_requires_foreign_key_checks_enabled(self):
        from accounts.models import User

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            with connection.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS = 0")
                try:
                    report = run_sqlite_to_mysql_migration(
                        source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "backups"
                    )
                    cur.execute("SELECT @@FOREIGN_KEY_CHECKS")
                    self.assertEqual(cur.fetchone()[0], 0)
                finally:
                    cur.execute("SET FOREIGN_KEY_CHECKS = 1")
            self.assertFalse(report.ok)
            self.assertEqual(report.failed_stage, "PRE_EXECUTION_STATE", report.errors)
            self.assertEqual(report.error_type, "ForeignKeyChecksUnverified")
            self.assertEqual(User.objects.count(), 0)

    # SQL-T03, SQL-T11, SQL-T12, SQL-T13, SQL-T15, SQL-T16, SQL-T22, SQL-T25
    def test_sql_t03_full_real_mysql_migration_and_domain_verification(self):
        from accounts.models import User
        from finance.models import FundCategory
        from finance.services import compute_club_fund_summary
        from organization.models import Department
        from organization.permissions import PermissionEngine
        from programs.models import ConfidentialDocument
        from programs.services import can_access_document
        from registrations.models import Ticket
        from social.crypto import decrypt_message_text, unwrap_dek
        from social.models import ChatMessage

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            with self._with_storage():
                rep = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=tmp_dir / "backups",
                    allow_nonempty=False,
                    batch_size=3,  # SQL-T22: nhiều batch
                )
            self.assertTrue(rep.ok, rep.errors)
            self.assertTrue(Path(rep.backup_path).exists())
            self.assertGreater(rep.batch_stats.get("total_batches", 0), 1)
            self.assertEqual(rep.fk_orphans, {})
            self.assertEqual(rep.acl_reconciliation.get("mismatches"), [])
            self.assertEqual(rep.crypto_reconciliation.get("mismatches"), [])
            self.assertEqual(rep.media_reconciliation.get("missing_referenced_files"), [])

            # Kiểm tra tất cả bảng đã migrate đều có content_match=True
            for tbl, cres in rep.content_reconciliation.items():
                self.assertTrue(cres["content_match"], f"Content hash mismatch on {tbl}: {cres}")

            # SQL-T11 & SQL-T12: NULL/chuỗi rỗng & Tiếng Việt + Emoji
            blank_u = User.objects.get(username="mig_blank")
            self.assertIsNone(blank_u.mssv)
            self.assertIsNone(blank_u.normalized_email)
            self.assertIsNone(blank_u.normalized_phone)
            viet_u = User.objects.get(username="mig_member")
            self.assertEqual(viet_u.full_name, "Nguyễn Thảo My 🎸")
            self.assertEqual(Ticket.objects.get(booking_ref="MIGREF01").code[:12] != "", True)

            # SQL-T13: Phân quyền & Ủy quyền & Thu hồi & Khóa & Cố vấn Read-Only & Django Auth Perm REMAP
            dept_cm = Department.objects.get(code="SPECIALTY")
            u_dep_ok = User.objects.get(username="mig_dep_ok")
            u_dep_rev = User.objects.get(username="mig_dep_rev")
            u_locked = User.objects.get(username="mig_locked")
            u_advisor = User.objects.get(username="mig_advisor")
            u_guest = User.objects.get(username="mig_guest")
            self.assertTrue(PermissionEngine.authorize(u_dep_ok, "dept.task.assign", dept_cm))
            self.assertFalse(PermissionEngine.authorize(u_dep_rev, "dept.task.assign", dept_cm))
            self.assertFalse(PermissionEngine.authorize(u_locked, "dept.task.assign", dept_cm))
            self.assertFalse(PermissionEngine.authorize(u_advisor, "dept.task.assign", dept_cm))
            self.assertFalse(PermissionEngine.authorize(u_guest, "dept.task.assign", dept_cm))
            self.assertTrue(viet_u.has_perm("events.view_event"))
            self.assertFalse(u_guest.has_perm("events.view_event"))

            # SQL-T25: Document ACL sau migration
            doc = ConfidentialDocument.objects.get(code="DOC-MIG-SEC")
            self.assertTrue(can_access_document(viet_u, doc))
            self.assertFalse(can_access_document(u_guest, doc))
            self.assertEqual(doc.versions.first().checksum_sha256, hashlib.sha256(b"%PDF-1.4\n%KMG Vault Test PDF\n").hexdigest())

            # SQL-T15: Tài chính đủ trạng thái + Decimal
            fin = compute_club_fund_summary()
            self.assertEqual(fin["confirmed_income"], 530000)
            self.assertEqual(fin["confirmed_expense"], 130000)
            self.assertEqual(fin["net_club_balance"], 400000)
            self.assertEqual(fin["pending_count"], 1)
            self.assertEqual(fin["rejected_count"], 1)
            self.assertEqual(fin["confirmed_count"], 4)
            self.assertEqual(fin["legacy_expense_locked_count"], 1)
            self.assertEqual(rep.finance_reconciliation["target_detail"]["net_balance"], 400000)
            from programs.models import DepartmentProposal
            self.assertEqual(DepartmentProposal.objects.get(code="PROP-MIG-01").estimated_budget, Decimal("12345678"))

            # SQL-T16: Tin nhắn mã hóa giải mã thành công trên MySQL
            cmsg = ChatMessage.objects.select_related("conversation").first()
            dek = unwrap_dek(cmsg.conversation.encrypted_dek)
            pt = decrypt_message_text(
                dek=dek,
                iv_nonce=bytes(cmsg.iv_nonce),
                ciphertext=bytes(cmsg.ciphertext),
                conversation_id=cmsg.conversation_id,
                sender_id=cmsg.sender_id,
            )
            self.assertEqual(pt, "Tin nhắn mật KMG 🎶 Tiếng Việt có dấu")

            # Kiểm tra AUTO_INCREMENT tiếp tục hoạt động sau nạp PK tường minh
            new_cat = FundCategory.objects.create(code="POST-MIG-INC", name="Sau chuyển đổi", tx_type="INCOME")
            self.assertGreater(new_cat.id, 0)

    # SQL-T04
    def test_sql_t04_unknown_source_table_blocked(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            src = self._copy_master(Path(tmp))
            con = sqlite3.connect(str(src))
            try:
                con.execute("CREATE TABLE rogue_unknown_legacy_table (id INTEGER PRIMARY KEY, x TEXT)")
                con.commit()
            finally:
                con.close()
            rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertFalse(rep.ok)
            self.assertIn("rogue_unknown_legacy_table", rep.unknown_tables)
            self.assertEqual(rep.table_inventory.get("rogue_unknown_legacy_table"), STATUS_BLOCKED_UNKNOWN)

    # SQL-T05
    def test_sql_t05_missing_target_table_or_required_column_rejected(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            # Case A: MySQL đích thiếu bảng
            src_a = self._copy_master(tmp_dir, "missing_tbl.sqlite3")
            con = sqlite3.connect(str(src_a))
            try:
                con.execute("CREATE TABLE ghost_missing_mysql_table (id INTEGER PRIMARY KEY)")
                con.commit()
            finally:
                con.close()
            with patch("deployment.sqlite_to_mysql._ordered_django_tables", return_value=["finance_fundcategory", "ghost_missing_mysql_table"]):
                rep_a = run_sqlite_to_mysql_migration(source_sqlite=src_a, dry_run=False, backup_dir=tmp_dir / "b1")
            self.assertFalse(rep_a.ok)
            self.assertIn("thiếu bảng", " ".join(rep_a.errors))

            # Case B: SQLite thiếu cột bắt buộc không có default trên MySQL
            src_b = tmp_dir / "missing_col.sqlite3"
            con_b = sqlite3.connect(str(src_b))
            try:
                con_b.execute("CREATE TABLE finance_fundcategory (id INTEGER PRIMARY KEY, code TEXT, name TEXT)")
                con_b.execute("INSERT INTO finance_fundcategory VALUES (1, 'X', 'Test')")
                con_b.commit()
            finally:
                con_b.close()
            rep_b = run_sqlite_to_mysql_migration(source_sqlite=src_b, dry_run=True)
            self.assertFalse(rep_b.ok)
            self.assertIn("Thiếu giá trị cho cột bắt buộc", " ".join(rep_b.errors))

    # SQL-T06, SQL-T07, SQL-T08, SQL-T09
    def test_sql_t06_t07_t08_t09_dry_run_catches_overflow_uniques_and_collation(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            # SQL-T06: VARCHAR overflow (code max_length=32)
            s_ov = self._copy_master(tmp_dir, "ov.sqlite3")
            con = sqlite3.connect(str(s_ov))
            con.execute("UPDATE finance_fundcategory SET code = ? WHERE code = 'MIG-IN'", ("X" * 40,))
            con.commit()
            con.close()
            r_ov = run_sqlite_to_mysql_migration(source_sqlite=s_ov, dry_run=True)
            self.assertFalse(r_ov.ok)
            self.assertIn("VARCHAR(32)", " ".join(r_ov.errors))

            # SQL-T07: Single-column UNIQUE duplicate (case-insensitive allowed in SQLite, rejected by MySQL)
            s_u1 = self._copy_master(tmp_dir, "u1.sqlite3")
            con = sqlite3.connect(str(s_u1))
            con.execute("UPDATE finance_fundcategory SET code = 'mig-in' WHERE code = 'MIG-EX'")
            con.commit()
            con.close()
            r_u1 = run_sqlite_to_mysql_migration(source_sqlite=s_u1, dry_run=True)
            self.assertFalse(r_u1.ok)
            self.assertIn("UNIQUE", " ".join(r_u1.errors))

            # SQL-T08: Composite multi-column UNIQUE duplicate (user_id, department_id)
            s_u2 = self._copy_master(tmp_dir, "u2.sqlite3")
            con = sqlite3.connect(str(s_u2))
            con.execute("PRAGMA foreign_keys = OFF")
            con.execute("CREATE TABLE _tmp_dm AS SELECT * FROM organization_departmentmembership")
            con.execute("DROP TABLE organization_departmentmembership")
            con.execute(
                "CREATE TABLE organization_departmentmembership ("
                "id INTEGER PRIMARY KEY, user_id INTEGER, department_id INTEGER, "
                "status TEXT, joined_at TEXT, left_at TEXT, note TEXT, created_at TEXT, updated_at TEXT)"
            )
            con.execute("INSERT INTO organization_departmentmembership SELECT * FROM _tmp_dm")
            con.execute("DROP TABLE _tmp_dm")
            row = con.execute(
                "SELECT user_id, department_id, status, joined_at, left_at, note, created_at, updated_at "
                "FROM organization_departmentmembership LIMIT 1"
            ).fetchone()
            con.execute(
                "INSERT INTO organization_departmentmembership "
                "(user_id, department_id, status, joined_at, left_at, note, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                row,
            )
            con.commit()
            con.close()
            r_u2 = run_sqlite_to_mysql_migration(source_sqlite=s_u2, dry_run=True)
            self.assertFalse(r_u2.ok)
            self.assertIn("user_id, department_id", " ".join(r_u2.errors))

            # SQL-T09: Collation conflict under MySQL utf8mb4_0900_ai_ci ('Đào' vs 'Dao')
            s_col = self._copy_master(tmp_dir, "col.sqlite3")
            con = sqlite3.connect(str(s_col))
            con.execute("UPDATE finance_fundcategory SET code = 'ĐÀO' WHERE code = 'MIG-IN'")
            con.execute("UPDATE finance_fundcategory SET code = 'Dao' WHERE code = 'MIG-EX'")
            con.commit()
            con.close()
            r_col = run_sqlite_to_mysql_migration(source_sqlite=s_col, dry_run=True)
            self.assertFalse(r_col.ok)
            self.assertIn("UNIQUE", " ".join(r_col.errors))

    # SQL-T10
    def test_sql_t10_orphan_fk_blocked_and_never_committed(self):
        from organization.models import DepartmentMembership

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            con = sqlite3.connect(str(src))
            con.execute("PRAGMA foreign_keys = OFF")
            con.execute("DELETE FROM accounts_user WHERE username = 'mig_member'")
            con.commit()
            con.close()
            # Backup snapshot chạy PRAGMA foreign_key_check -> chặn ngay
            rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "bkp")
            self.assertFalse(rep.ok)
            self.assertEqual(DepartmentMembership.objects.count(), 0)

    # SQL-T14
    def test_sql_t14_unmappable_natural_key_blocks_migration(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            con = sqlite3.connect(str(src))
            con.execute("INSERT INTO django_content_type (id, app_label, model) VALUES (99999, 'unknown_app', 'missing_model')")
            con.commit()
            con.close()
            rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "bkp")
            self.assertFalse(rep.ok)
            self.assertIn("django_content_type", " ".join(rep.errors))

    # SQL-T17 & SQL-T18
    def test_sql_t17_t18_invalid_snapshot_and_invalid_target_rejected(self):
        from finance.models import FundCategory

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            # SQL-T17: tampered snapshot SHA-256
            snap = backup_sqlite_source(src, tmp_dir / "bkp_good")
            with patch("deployment.sqlite_to_mysql.backup_sqlite_source", return_value=snap):
                snap.with_suffix(".sqlite3").write_bytes(b"corrupted-sqlite-bytes")
                rep_bad_snap = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "bkp_unused")
            self.assertFalse(rep_bad_snap.ok)

            # SQL-T18: bad target alias & non-empty target DB
            rep_alias = run_sqlite_to_mysql_migration(source_sqlite=src, target_alias="missing_alias", dry_run=False, backup_dir=tmp_dir / "b1")
            self.assertFalse(rep_alias.ok)

            FundCategory.objects.create(code="PRE-EXIST", name="Đã có", tx_type="INCOME")
            rep_nonempty = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "b2", allow_nonempty=False)
            self.assertFalse(rep_nonempty.ok)
            self.assertEqual(rep_nonempty.failed_stage, "TARGET_NONEMPTY_GUARD")

    # SQL-T19, SQL-T20, SQL-T23: Real post-INSERT rollback & reconciliation mismatch rollback
    def test_sql_t19_t20_t23_real_rollback_after_insert_preserves_pre_state(self):
        from accounts.models import Role, User
        from finance.models import FundCategory
        from organization.models import Department, DepartmentMembership, DeptMembershipStatus
        from organization.services import bootstrap_organization_catalog
        from registrations.models import Ticket

        # Tạo trạng thái có quan hệ FK + nội dung cụ thể trước migration để kiểm chứng rollback sâu (SQL-T23 + Item 5)
        bootstrap_organization_catalog()
        canary_fc = FundCategory.objects.create(code="CANARY-KEEP", name="Giữ nguyên sau rollback", tx_type="INCOME")
        pre_user = User.objects.create_user(username="canary_pre_u", password="StrongPassword!123", role=Role.MEMBER)
        pre_dept = Department.objects.filter(is_active=True).order_by("id").first()
        self.assertIsNotNone(pre_dept)
        pre_dm = DepartmentMembership.objects.create(
            user=pre_user,
            department=pre_dept,
            status=DeptMembershipStatus.ACTIVE,
            note="Canary pre-rollback",
        )
        pre_fc_count = FundCategory.objects.count()
        pre_user_count = User.objects.count()
        pre_dm_count = DepartmentMembership.objects.count()

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)

            # SQL-T19: Lỗi sau khi đã INSERT dữ liệu thật vào nhiều bảng
            observed = {}

            def fail_after_real_inserts(conn, report):
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) FROM `accounts_user`")
                    observed["users_written"] = int(cur.fetchone()[0])
                    cur.execute("SELECT COUNT(*) FROM `registrations_ticket`")
                    observed["tickets_written"] = int(cur.fetchone()[0])
                raise RuntimeError("Simulated mid-transaction crash after real INSERT")

            with patch("deployment.sqlite_to_mysql._post_write_verification_hook", side_effect=fail_after_real_inserts):
                rep_t19 = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=tmp_dir / "b_t19",
                    allow_nonempty=True,
                )
            self.assertGreater(observed.get("users_written", 0), 5)
            self.assertGreater(observed.get("tickets_written", 0), 0)
            self.assertFalse(rep_t19.ok)
            self.assertTrue(rep_t19.post_rollback_verified)
            self.assertTrue(rep_t19.rollback_verification.get("counts_match"))
            self.assertTrue(rep_t19.rollback_verification.get("content_hashes_match"))
            self.assertTrue(rep_t19.rollback_verification.get("relationships_intact"))
            self.assertTrue(rep_t19.rollback_verification.get("foreign_key_checks_restored"))
            self.assertEqual(User.objects.count(), pre_user_count)
            self.assertEqual(Ticket.objects.count(), 0)
            self.assertEqual(FundCategory.objects.count(), pre_fc_count)
            self.assertEqual(FundCategory.objects.get(pk=canary_fc.pk).name, "Giữ nguyên sau rollback")
            self.assertEqual(DepartmentMembership.objects.count(), pre_dm_count)
            pre_dm_after = DepartmentMembership.objects.select_related("user", "department").get(pk=pre_dm.pk)
            self.assertEqual(pre_dm_after.user.username, "canary_pre_u")
            self.assertEqual(pre_dm_after.department.code, pre_dept.code)
            self.assertEqual(pre_dm_after.note, "Canary pre-rollback")
            # Xác minh FOREIGN_KEY_CHECKS đã được khôi phục về 1
            with connection.cursor() as cur:
                cur.execute("SELECT @@FOREIGN_KEY_CHECKS")
                self.assertEqual(int(cur.fetchone()[0]), 1)

            # SQL-T20: Sai lệch đối soát cuối buộc rollback
            with patch("deployment.sqlite_to_mysql._target_finance_totals", return_value={"INCOME": -1}):
                rep_t20 = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=tmp_dir / "b_t20",
                    allow_nonempty=True,
                )
            self.assertFalse(rep_t20.ok)
            self.assertEqual(rep_t20.failed_stage, "RECONCILE_FINANCE")
            self.assertTrue(rep_t20.post_rollback_verified)
            self.assertTrue(rep_t20.rollback_verification.get("content_hashes_match"))
            self.assertEqual(User.objects.count(), pre_user_count)
            self.assertTrue(FundCategory.objects.filter(code="CANARY-KEEP").exists())

    # SQL-T21
    def test_sql_t21_second_run_rejected_without_allow_nonempty(self):
        from accounts.models import User

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            with self._with_storage():
                r1 = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "b1")
            self.assertTrue(r1.ok, r1.errors)
            first_users = User.objects.count()

            # Chạy lần hai mặc định (allow_nonempty=False) phải từ chối
            r2 = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "b2", allow_nonempty=False)
            self.assertFalse(r2.ok)
            self.assertEqual(r2.failed_stage, "TARGET_NONEMPTY_GUARD")
            self.assertEqual(User.objects.count(), first_users)

    # SQL-T24
    def test_sql_t24_empty_source_tables_handled_cleanly(self):
        from pages.models import ClubOfficer

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            con = sqlite3.connect(str(src))
            # Xóa sạch toàn bộ pages_clubofficer ở SQLite nguồn -> MySQL đích phải khớp 0 dòng sau migration
            con.execute("DELETE FROM pages_clubofficer")
            con.commit()
            con.close()
            with self._with_storage():
                rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "bkp")
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.source_rows.get("pages_clubofficer"), 0)
            self.assertEqual(rep.target_rows.get("pages_clubofficer"), 0)
            self.assertEqual(ClubOfficer.objects.count(), 0)

    def test_dry_run_catches_bad_json_decimal_int_datetime_check_and_iv(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir, "bad_types.sqlite3")
            con = sqlite3.connect(str(src))
            con.execute("PRAGMA ignore_check_constraints = ON")
            con.execute("UPDATE accounts_auditlog SET metadata = '{bad-json'")
            con.execute("UPDATE programs_departmentproposal SET estimated_budget = '99999999999999'")
            con.execute("UPDATE events_tickettype SET price = -500")
            con.execute("UPDATE accounts_user SET created_at = 'not-a-datetime' WHERE username = 'mig_guest'")
            con.execute("UPDATE finance_financialtransaction SET approved_by_id = NULL WHERE tx_code = 'TX-MIG-IN1'")
            con.execute("UPDATE social_chatmessage SET iv_nonce = X'0102'")
            con.commit()
            con.close()
            rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertFalse(rep.ok)
            joined = "\n".join(rep.errors)
            self.assertIn("JSON", joined)
            self.assertIn("DECIMAL", joined)
            self.assertIn("vượt phạm vi", joined)
            self.assertIn("DateTime", joined)
            self.assertIn("fin_confirmed_independent_checker", joined)
            self.assertIn("iv_nonce", joined)

    def test_cli_migrate_sqlite_to_mysql_command_dry_run_execute_and_error(self):
        from io import StringIO
        from django.core.management import call_command
        from django.core.management.base import CommandError

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            r_dry = tmp_dir / "dry.json"
            r_exec = tmp_dir / "exec.json"
            out = StringIO()
            with self._with_storage():
                call_command(
                    "migrate_sqlite_to_mysql",
                    source=str(src),
                    report_json=str(r_dry),
                    stdout=out,
                )
            self.assertTrue(json.loads(r_dry.read_text(encoding="utf-8"))["ok"])

            with self._with_storage():
                call_command(
                    "migrate_sqlite_to_mysql",
                    source=str(src),
                    execute=True,
                    backup_dir=str(tmp_dir / "cli_bkp"),
                    report_json=str(r_exec),
                    stdout=StringIO(),
                )
            self.assertTrue(json.loads(r_exec.read_text(encoding="utf-8"))["ok"])

            with self.assertRaises(CommandError):
                call_command(
                    "migrate_sqlite_to_mysql",
                    source=str(src),
                    execute=True,
                    backup_dir=str(tmp_dir / "cli_bkp2"),
                    stdout=StringIO(),
                )

    def test_legacy_sqlite_missing_json_default_cols_and_reconcile_mismatch_branches(self):
        from aiassist.models import ClubKnowledge
        from django.utils import timezone

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            # 1) Kiểm tra cột bắt buộc không có model default (`source_note`) bị thiếu -> fail-closed
            # và legacy SQLite chỉ thiếu các cột mới có model default (`source_urls`, `revision_history`, `approval_status`, `version`, `is_admin_edited`) -> thành công
            leg_bad = tmp_dir / "legacy_missing_required.sqlite3"
            now_str = timezone.now().strftime("%Y-%m-%d %H:%M:%S.%f")
            con_bad = sqlite3.connect(str(leg_bad))
            con_bad.execute(
                "CREATE TABLE aiassist_clubknowledge ("
                "id INTEGER PRIMARY KEY, title TEXT, category TEXT, keywords TEXT, "
                "content TEXT, priority INTEGER, is_active INTEGER, updated_at TEXT)"
            )
            con_bad.execute(
                "INSERT INTO aiassist_clubknowledge VALUES (701, 'Legacy KB', 'GENERAL', 'kmg', 'Nội dung cũ', 1, 1, ?)",
                (now_str,),
            )
            con_bad.commit()
            con_bad.close()

            rep_bad = run_sqlite_to_mysql_migration(
                source_sqlite=leg_bad,
                dry_run=True,
                allow_nonempty=True,
            )
            self.assertFalse(rep_bad.ok)
            self.assertTrue(any("source_note" in e for e in rep_bad.errors), rep_bad.errors)

            leg = tmp_dir / "legacy_ai.sqlite3"
            con = sqlite3.connect(str(leg))
            con.execute(
                "CREATE TABLE aiassist_clubknowledge ("
                "id INTEGER PRIMARY KEY, title TEXT, category TEXT, keywords TEXT, "
                "content TEXT, source_note TEXT, priority INTEGER, is_active INTEGER, updated_at TEXT)"
            )
            con.execute(
                "INSERT INTO aiassist_clubknowledge VALUES (701, 'Legacy KB', 'GENERAL', 'kmg', 'Nội dung cũ', '', 1, 1, ?)",
                (now_str,),
            )
            con.commit()
            con.close()

            rep_leg = run_sqlite_to_mysql_migration(
                source_sqlite=leg,
                dry_run=False,
                backup_dir=tmp_dir / "bkp_leg",
                allow_nonempty=False,
            )
            self.assertTrue(rep_leg.ok, rep_leg.errors)
            kb = ClubKnowledge.objects.get(pk=701)
            self.assertEqual(kb.source_urls, [])
            self.assertEqual(kb.approval_status, "APPROVED")

            # 2) Lệch nội dung khi đối soát cuối buộc rollback (`RECONCILE_CONTENT_HASH`)
            def corrupt_after_insert(conn, report):
                with conn.cursor() as cur:
                    cur.execute("UPDATE `aiassist_clubknowledge` SET title = 'TAMPERED' WHERE id = 701")

            with patch("deployment.sqlite_to_mysql._post_write_verification_hook", side_effect=corrupt_after_insert):
                rep_hash_err = run_sqlite_to_mysql_migration(
                    source_sqlite=leg,
                    dry_run=False,
                    backup_dir=tmp_dir / "bkp_corrupt",
                    allow_nonempty=True,
                )
            self.assertFalse(rep_hash_err.ok)
            self.assertEqual(rep_hash_err.failed_stage, "RECONCILE_CONTENT_HASH")
            self.assertTrue(rep_hash_err.post_rollback_verified)
            self.assertTrue(rep_hash_err.rollback_verification.get("content_hashes_match"))
            self.assertEqual(ClubKnowledge.objects.get(pk=701).title, "Legacy KB")

    # SQL-ERR-01: Cột nguồn legacy có dữ liệu nhưng thiếu ở đích
    def test_sql_err_01_extra_legacy_column_with_data_blocked_unless_approved_policy(self):
        from finance.models import FundCategory

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            now_str = timezone.now().strftime("%Y-%m-%d %H:%M:%S.%f")
            src = tmp_dir / "legacy_extra_col.sqlite3"
            con = sqlite3.connect(str(src))
            con.execute(
                "CREATE TABLE finance_fundcategory ("
                "id INTEGER PRIMARY KEY, code TEXT, name TEXT, tx_type TEXT, "
                "legacy_desc TEXT, is_active INTEGER, display_order INTEGER, created_at TEXT)"
            )
            con.execute(
                "INSERT INTO finance_fundcategory VALUES (801, 'LEG1', 'Quỹ cũ', 'INCOME', 'Dữ liệu legacy quan trọng', 1, 1, ?)",
                (now_str,),
            )
            con.commit()
            con.close()

            # Không có chính sách -> chặn cả dry-run và execute (không được âm thầm bỏ qua!)
            rep_dry = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertFalse(rep_dry.ok)
            self.assertTrue(any("SQL-ERR-01" in e or "legacy_desc" in e for e in rep_dry.errors), rep_dry.errors)

            rep_exec = run_sqlite_to_mysql_migration(
                source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "bkp1", allow_nonempty=False
            )
            self.assertFalse(rep_exec.ok)
            self.assertEqual(FundCategory.objects.count(), 0)

            # Khi có chính sách REMAP được phê duyệt -> nạp nguyên vẹn sang `description` & khớp SHA-256
            with patch.dict(
                "deployment.sqlite_to_mysql.APPROVED_EXTRA_SOURCE_COLUMN_POLICIES",
                {("finance_fundcategory", "legacy_desc"): {"action": "REMAP", "target_col": "description", "reason": "Merged field"}},
            ):
                rep_remap = run_sqlite_to_mysql_migration(
                    source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "bkp2", allow_nonempty=False
                )
            self.assertTrue(rep_remap.ok, rep_remap.errors)
            fc = FundCategory.objects.get(pk=801)
            self.assertEqual(fc.description, "Dữ liệu legacy quan trọng")
            self.assertTrue(rep_remap.content_reconciliation["finance_fundcategory"]["content_match"])

            # Khi có chính sách EXCLUDE được phê duyệt -> loại trừ có kiểm soát cột dư & ghi nhận audit
            src_excl = tmp_dir / "legacy_extra_exclude.sqlite3"
            ce = sqlite3.connect(str(src_excl))
            ce.execute(
                "CREATE TABLE finance_fundcategory ("
                "id INTEGER PRIMARY KEY, code TEXT, name TEXT, tx_type TEXT, "
                "description TEXT, legacy_note TEXT, is_active INTEGER, display_order INTEGER, created_at TEXT)"
            )
            ce.execute(
                "INSERT INTO finance_fundcategory VALUES (802, 'LEG2', 'Quỹ loại trừ', 'INCOME', 'Mô tả chuẩn', 'Ghi chú bỏ qua', 1, 2, ?)",
                (now_str,),
            )
            ce.commit()
            ce.close()
            with patch.dict(
                "deployment.sqlite_to_mysql.APPROVED_EXTRA_SOURCE_COLUMN_POLICIES",
                {("finance_fundcategory", "legacy_note"): {"action": "EXCLUDE", "reason": "Deprecated legacy note"}},
            ):
                rep_excl = run_sqlite_to_mysql_migration(
                    source_sqlite=src_excl, dry_run=False, backup_dir=tmp_dir / "bkp3", allow_nonempty=True
                )
            self.assertTrue(rep_excl.ok, rep_excl.errors)
            self.assertEqual(rep_excl.column_policy_actions["finance_fundcategory"][0]["action"], "EXCLUDE")
            self.assertEqual(FundCategory.objects.get(pk=802).description, "Mô tả chuẩn")

            # Các nhánh chính sách không hợp lệ & cột NULL toàn bộ phát cảnh báo
            src_null = tmp_dir / "legacy_extra_null.sqlite3"
            cn = sqlite3.connect(str(src_null))
            cn.execute(
                "CREATE TABLE finance_fundcategory ("
                "id INTEGER PRIMARY KEY, code TEXT, name TEXT, tx_type TEXT, "
                "description TEXT, empty_legacy TEXT, is_active INTEGER, display_order INTEGER, created_at TEXT)"
            )
            cn.execute(
                "INSERT INTO finance_fundcategory VALUES (803, 'LEG3', 'Quỹ null', 'INCOME', '', NULL, 1, 3, ?)",
                (now_str,),
            )
            cn.commit()
            cn.close()
            rep_null_warn = run_sqlite_to_mysql_migration(source_sqlite=src_null, dry_run=True)
            self.assertTrue(rep_null_warn.ok, rep_null_warn.errors)
            self.assertTrue(any("empty_legacy" in w for w in rep_null_warn.warnings), rep_null_warn.warnings)

            for bad_pol in (
                {"action": "REMAP", "target_col": "nonexistent_col"},
                {"action": "REMAP", "target_col": "code"},
                {"action": "INVALID_OP"},
            ):
                with patch.dict(
                    "deployment.sqlite_to_mysql.APPROVED_EXTRA_SOURCE_COLUMN_POLICIES",
                    {("finance_fundcategory", "empty_legacy"): bad_pol},
                ):
                    rep_bp = run_sqlite_to_mysql_migration(source_sqlite=src_null, dry_run=True)
                self.assertFalse(rep_bp.ok)

    # SQL-ERR-02 (MySQL thực tế): Kiểm chứng 2 bản ghi ("a|S:b", "c") và ("a", "b|S:c") cho digest khác nhau
    def test_sql_err_02_real_mysql_pipe_delimiter_pair_distinct_digests(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            now_str = timezone.now().strftime("%Y-%m-%d %H:%M:%S.%f")

            def make_src(fname: str, code_val: str, name_val: str) -> Path:
                p = tmp_dir / fname
                c = sqlite3.connect(str(p))
                c.execute(
                    "CREATE TABLE finance_fundcategory ("
                    "id INTEGER PRIMARY KEY, code TEXT, name TEXT, tx_type TEXT, "
                    "description TEXT, is_active INTEGER, display_order INTEGER, created_at TEXT)"
                )
                c.execute(
                    "INSERT INTO finance_fundcategory VALUES (901, ?, ?, 'INCOME', '', 1, 1, ?)",
                    (code_val, name_val, now_str),
                )
                c.commit()
                c.close()
                return p

            s1 = make_src("p1.sqlite3", "a|S:b", "c")
            s2 = make_src("p2.sqlite3", "a", "b|S:c")
            r1 = run_sqlite_to_mysql_migration(source_sqlite=s1, dry_run=False, backup_dir=tmp_dir / "b1", allow_nonempty=True)
            r2 = run_sqlite_to_mysql_migration(source_sqlite=s2, dry_run=False, backup_dir=tmp_dir / "b2", allow_nonempty=True)
            self.assertTrue(r1.ok, r1.errors)
            self.assertTrue(r2.ok, r2.errors)
            d1 = r1.content_reconciliation["finance_fundcategory"]["target_digest"]
            d2 = r2.content_reconciliation["finance_fundcategory"]["target_digest"]
            self.assertNotEqual(d1, d2)

    # SQL-ERR-03: Kiểm tra toàn bộ bảng nghiệp vụ đích kể cả bảng thiếu ở nguồn, chặn tạo DB lai
    def test_sql_err_03_hybrid_target_table_missing_from_source_blocked(self):
        from events.models import Event, EventStatus

        now = timezone.now()
        Event.objects.create(
            name="Sự kiện đã tồn tại ở đích",
            location="KMA",
            starts_at=now + timedelta(days=3),
            register_deadline=now + timedelta(days=2),
            status=EventStatus.OPEN,
        )
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = tmp_dir / "partial_only_fund.sqlite3"
            con = sqlite3.connect(str(src))
            con.execute(
                "CREATE TABLE finance_fundcategory ("
                "id INTEGER PRIMARY KEY, code TEXT, name TEXT, tx_type TEXT, "
                "description TEXT, is_active INTEGER, display_order INTEGER, created_at TEXT)"
            )
            con.execute(
                "INSERT INTO finance_fundcategory VALUES (910, 'PART1', 'Nguồn một phần', 'INCOME', '', 1, 1, ?)",
                (now.strftime("%Y-%m-%d %H:%M:%S.%f"),),
            )
            con.commit()
            con.close()

            # Chặn cả allow_nonempty=False lẫn allow_nonempty=True vì `events_event` không có trong nguồn SQLite
            rep_no = run_sqlite_to_mysql_migration(
                source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "b1", allow_nonempty=False
            )
            self.assertFalse(rep_no.ok)
            self.assertIn("events_event", rep_no.failed_tables)

            rep_yes = run_sqlite_to_mysql_migration(
                source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "b2", allow_nonempty=True
            )
            self.assertFalse(rep_yes.ok)
            self.assertEqual(rep_yes.failed_stage, "HYBRID_TARGET_GUARD")
            self.assertEqual(rep_yes.error_type, "HybridTargetDatabaseBlocked")
            self.assertEqual(Event.objects.count(), 1)

    # Hàng rào xác minh danh tính & môi trường DB đích trước EXECUTE
    def test_target_environment_guard_blocks_real_db_even_with_allow_nonempty(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            # Đảm bảo kết nối hiện tại đang trỏ tới DB kiểm thử cách ly trước khi patch NAME
            connection.ensure_connection()
            orig_cfg = dict(connection.settings_dict)

            # 1) DB thật `clubevent` + allow_nonempty=True -> bị chặn trước cả khi mở cursor/query DB
            with patch.dict(connection.settings_dict, {**orig_cfg, "NAME": "clubevent"}):
                rep_real = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=tmp_dir / "bkp_real",
                    allow_nonempty=True,
                )
            self.assertFalse(rep_real.ok)
            self.assertEqual(rep_real.failed_stage, "TARGET_ENVIRONMENT_GUARD")
            self.assertEqual(rep_real.error_type, "ProtectedDatabaseBlocked")

            # 2) DB tên `test_wrong_target` nhưng SELECT DATABASE() thực là `test_kmg_ci` -> lệch danh tính
            with patch.dict(connection.settings_dict, {**orig_cfg, "NAME": "test_wrong_target"}):
                rep_id = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=tmp_dir / "bkp_id",
                    allow_nonempty=True,
                )
            self.assertFalse(rep_id.ok)
            self.assertEqual(rep_id.failed_stage, "TARGET_ENVIRONMENT_GUARD", rep_id.errors)
            self.assertEqual(
                rep_id.error_type,
                "TargetDatabaseIdentityMismatch",
                f"env={rep_id.target_env_info} errors={rep_id.errors}",
            )

            # 3) Kể cả ngoài chế độ test, DB `clubevent` / `KMG_ENV=prod` vẫn bị chặn nếu thiếu xác nhận đặc biệt
            with (
                patch("deployment.sqlite_to_mysql._is_test_execution_context", return_value=False),
                patch.dict(connection.settings_dict, {**orig_cfg, "NAME": "clubevent"}),
                override_settings(KMG_ENV="prod"),
            ):
                rep_prod = run_sqlite_to_mysql_migration(
                    source_sqlite=src,
                    dry_run=False,
                    backup_dir=tmp_dir / "bkp_prod",
                    allow_nonempty=True,
                )
            self.assertFalse(rep_prod.ok)
            self.assertEqual(rep_prod.failed_stage, "TARGET_ENVIRONMENT_GUARD")
            self.assertEqual(rep_prod.error_type, "ProtectedDatabaseBlocked")


    def test_target_identity_query_fails_closed(self):
        from accounts.models import User

        responses = {
            "driver error": None,
            "no row": "SELECT NULL WHERE FALSE",
            "short row": "SELECT DATABASE()",
            "missing name": "SELECT NULL, VERSION(), @@sql_mode, 1, 'utf8mb4', 'utf8mb4_0900_ai_ci'",
            "blank name": "SELECT ' ', VERSION(), @@sql_mode, 1, 'utf8mb4', 'utf8mb4_0900_ai_ci'",
        }
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            connection.ensure_connection()
            for mode in ("DRY_RUN", "EXECUTE"):
                for index, (label, response) in enumerate(responses.items()):
                    with self.subTest(mode=mode, response=label):
                        statements = []

                        def intercept_identity(execute, sql, params, many, context):
                            statements.append(sql)
                            if not sql.startswith("SELECT DATABASE(),"):
                                return execute(sql, params, many, context)
                            if response is None:
                                raise OperationalError("test: target identity lookup unavailable")
                            return execute(response, None, many, context)

                        with connection.execute_wrapper(intercept_identity):
                            report = run_sqlite_to_mysql_migration(
                                source_sqlite=src,
                                dry_run=mode == "DRY_RUN",
                                backup_dir=tmp_dir / f"identity-{index}",
                                allow_nonempty=True,
                            )
                        self.assertFalse(report.ok)
                        self.assertEqual(report.failed_stage, "TARGET_ENVIRONMENT_GUARD")
                        self.assertEqual(report.error_type, "TargetIdentityUnverified")
                        self.assertFalse(report.target_env_info["identity_verified"])
                        self.assertFalse(report.target_env_info["target_isolated"])
                        self.assertEqual(report.target_rows, {})
                        self.assertTrue(any(sql.startswith("SELECT DATABASE(),") for sql in statements))
                        self.assertTrue(all(sql.startswith(("SELECT ", "SHOW ")) for sql in statements))
                        self.assertEqual(User.objects.count(), 0)

    def test_execute_rejects_missing_and_unisolated_target_names(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            connection.ensure_connection()
            for name, reason in [
                ("", "TargetIdentityUnverified"),
                ("migration_copy", "TargetIsolationNotVerified"),
            ]:
                with (
                    self.subTest(name=name),
                    patch.dict(connection.settings_dict, {"NAME": name}),
                    self.assertNumQueries(0),
                ):
                    report = run_sqlite_to_mysql_migration(
                        source_sqlite=src,
                        dry_run=False,
                        backup_dir=tmp_dir / "backups",
                        allow_nonempty=True,
                        confirm_isolated_target=name,
                    )
                    self.assertFalse(report.ok)
                    self.assertEqual(report.failed_stage, "TARGET_ENVIRONMENT_GUARD")
                    self.assertEqual(report.error_type, reason)
                    self.assertFalse(report.target_env_info["identity_verified"])

    def test_dry_run_reports_unsupported_mysql_version_and_session_mode(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            src = self._copy_master(Path(tmp))
            for version in ("5.7.44", "8.0.40"):
                with self.subTest(version=version):

                    def replace_server_metadata(execute, sql, params, many, context):
                        if sql.startswith("SELECT DATABASE(),"):
                            return execute(
                                "SELECT DATABASE(), %s, '', @@FOREIGN_KEY_CHECKS, "
                                "@@character_set_database, @@collation_database",
                                (version,),
                                many,
                                context,
                            )
                        return execute(sql, params, many, context)

                    with connection.execute_wrapper(replace_server_metadata):
                        report = run_sqlite_to_mysql_migration(source_sqlite=src)
                    self.assertEqual(report.target_env_info["mysql_version"], version)
                    self.assertTrue(any("STRICT_TRANS_TABLES" in warning for warning in report.warnings))
                    if version.startswith("5."):
                        self.assertFalse(report.ok)
                        self.assertEqual(report.failed_stage, "TARGET_VALIDATION")
                        self.assertTrue(any("5.7.44" in error for error in report.errors))
                    else:
                        self.assertTrue(report.ok, report.errors)
                        self.assertEqual(report.mysql_schema_status, "VERIFIED")
                        self.assertTrue(any("8.0.40" in warning for warning in report.warnings))

    def test_execute_fails_safely_when_foreign_key_state_cannot_be_read_before_writes(self):
        from accounts.models import User

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            for inside_atomic in (False, True):
                with self.subTest(inside_atomic=inside_atomic):
                    failed_queries = []

                    def intercept_fk(execute, sql, params, many, context):
                        if sql == "SELECT @@FOREIGN_KEY_CHECKS" and connection.in_atomic_block == inside_atomic:
                            if not failed_queries:
                                failed_queries.append(sql)
                                if inside_atomic:
                                    return execute("SELECT NULL", None, many, context)
                                raise OperationalError("test: initial FK state unavailable")
                        return execute(sql, params, many, context)

                    with connection.execute_wrapper(intercept_fk):
                        report = run_sqlite_to_mysql_migration(
                            source_sqlite=src, dry_run=False, backup_dir=tmp_dir / "backups"
                        )
                    self.assertEqual(len(failed_queries), 1)
                    self.assertFalse(report.ok)
                    self.assertEqual(report.failed_stage, "PRE_EXECUTION_STATE")
                    self.assertEqual(
                        report.error_type,
                        "ForeignKeyChecksUnverified" if inside_atomic else "PreStateSnapshotError",
                    )
                    if inside_atomic:
                        self.assertIs(report.post_rollback_verified, True)
                    else:
                        self.assertIsNone(report.post_rollback_verified)
                    self.assertEqual(report.target_rows, {})
                    self.assertEqual(User.objects.count(), 0)

    def test_rollback_restores_data_but_reports_unverified_when_fk_query_is_unavailable(self):
        from accounts.models import User
        from registrations.models import Ticket

        canary = User.objects.create_user(username="rollback-fk-canary")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            src = self._copy_master(tmp_dir)
            for late_error, invalid_row in [
                (RuntimeError, False),
                (MigrationAbortError, False),
                (RuntimeError, True),
            ]:
                with self.subTest(late_error=late_error.__name__, invalid_row=invalid_row):
                    fault_armed = False
                    observed_queries = []

                    def abort_after_insert(conn, report):
                        nonlocal fault_armed
                        self.assertGreater(Ticket.objects.count(), 0)
                        self.assertFalse(User.objects.filter(username=canary.username).exists())
                        fault_armed = True
                        if late_error is MigrationAbortError:
                            report.errors.append("test: reconciliation requested rollback after insert")
                        raise late_error("test: abort after inserts")

                    def intercept_fk(execute, sql, params, many, context):
                        if fault_armed and sql == "SELECT @@FOREIGN_KEY_CHECKS":
                            self.assertFalse(connection.in_atomic_block)
                            observed_queries.append(sql)
                            if invalid_row:
                                return execute("SELECT NULL", None, many, context)
                            raise OperationalError("test: post-rollback FK state unavailable")
                        return execute(sql, params, many, context)

                    with (
                        patch("deployment.sqlite_to_mysql._post_write_verification_hook", side_effect=abort_after_insert),
                        connection.execute_wrapper(intercept_fk),
                    ):
                        report = run_sqlite_to_mysql_migration(
                            source_sqlite=src,
                            dry_run=False,
                            backup_dir=tmp_dir / "backups",
                            allow_nonempty=True,
                        )
                    self.assertTrue(fault_armed)
                    self.assertEqual(len(observed_queries), 1)
                    self.assertFalse(report.ok)
                    self.assertEqual(report.error_type, late_error.__name__)
                    self.assertIs(report.post_rollback_verified, False)
                    if invalid_row:
                        self.assertIsNone(report.rollback_verification["foreign_key_checks_after"])
                        self.assertFalse(report.rollback_verification["foreign_key_checks_restored"])
                        self.assertTrue(report.rollback_verification["content_hashes_match"])
                    else:
                        self.assertFalse(report.rollback_verification["verified"])
                        self.assertIn("OperationalError", report.rollback_verification["verification_error"])
                    self.assertEqual(list(User.objects.values_list("pk", "username")), [(canary.pk, canary.username)])
                    self.assertEqual(Ticket.objects.count(), 0)
                    with connection.cursor() as cur:
                        cur.execute("SELECT @@FOREIGN_KEY_CHECKS")
                        self.assertEqual(cur.fetchone(), (1,))


class CanonicalHashCollisionRegressionTests(TestCase):
    """Kiểm thử hồi quy biểu diễn SHA-256 không nhập nhằng trên mọi backend (`SQL-ERR-02`)."""

    def test_sql_err_02_unambiguous_hash_no_pipe_or_newline_collision(self):
        def row_digest(cols: list[str], vals: tuple[Any, ...]) -> str:
            h = hashlib.sha256()
            _update_row_sha256(h, _canonical_row_bytes(cols, vals, {}))
            return h.hexdigest()

        d_left = row_digest(["c1", "c2"], ("a|S:b", "c"))
        d_right = row_digest(["c1", "c2"], ("a", "b|S:c"))
        self.assertNotEqual(d_left, d_right)

        # Khác biệt kiểu dữ liệu int vs str, None vs "NULL", xuống dòng giữa các trường
        self.assertNotEqual(row_digest(["c1", "c2"], (123, "x")), row_digest(["c1", "c2"], ("123", "x")))
        self.assertNotEqual(row_digest(["c1", "c2"], (None, "x")), row_digest(["c1", "c2"], ("NULL", "x")))
        self.assertNotEqual(row_digest(["c1", "c2"], ("x\ny", "z")), row_digest(["c1", "c2"], ("x", "y\nz")))


class DryRunBlockedOnSqliteTests(TestCase):
    """Xác minh khi chạy dry-run trên SQLite không báo sai rằng schema MySQL đã đạt (`SQL-MIG-03`)."""

    def test_dry_run_on_non_mysql_marks_blocked_no_mysql(self):
        if connection.vendor == "mysql":
            self.skipTest("Chỉ kiểm tra trên SQLite fallback.")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            src = Path(tmp) / "tiny.sqlite3"
            con = sqlite3.connect(str(src))
            con.execute("CREATE TABLE finance_fundcategory (id INTEGER PRIMARY KEY, code TEXT, name TEXT)")
            con.commit()
            con.close()
            rep = run_sqlite_to_mysql_migration(source_sqlite=src, dry_run=True)
            self.assertFalse(rep.mysql_schema_checked)
            self.assertEqual(rep.mysql_schema_status, "BLOCKED_NO_MYSQL")
            self.assertTrue(rep.mysql_checks_blocked_reason)
