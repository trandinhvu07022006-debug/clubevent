"""Held-out KMG AI checks using the public endpoint and synthetic data."""
import json
from datetime import timedelta
from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from aiassist.management.commands.import_ai_dataset import DEFAULT_CANDIDATES_PATH
from aiassist.models import ApprovalStatus, ClubKnowledge, KnowledgeCategory, KnowledgeVisibility
from aiassist.services import retrieve_knowledge_with_sources
from events.models import Event, EventStatus, EventVisibility
from organization.models import ClubMembership, ClubMembershipStatus, DepartmentMembership
from organization.services import bootstrap_organization_catalog


class StagingVerificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        department = bootstrap_organization_catalog()["departments"]["SPECIALTY"]
        cls.guest = User.objects.create_user(username="verification_guest", role=Role.GUEST)
        cls.member = User.objects.create_user(username="verification_member", role=Role.MEMBER)
        ClubMembership.objects.create(
            user=cls.member, status=ClubMembershipStatus.ACTIVE, member_code="VERIFY-0001",
        )
        DepartmentMembership.objects.create(user=cls.member, department=department)

    def setUp(self):
        cache.clear()

    def ask(self, question, user=None):
        self.client.logout()
        if user:
            self.client.force_login(user)
        response = self.client.post(reverse("aiassist:chat_api"), {"question": question},
                                    content_type="application/json")
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_dry_run_and_unapproved_import_keep_all_46_candidates_inactive(self):
        out = StringIO()
        candidates = [json.loads(line) for line in DEFAULT_CANDIDATES_PATH.read_text(encoding="utf-8").splitlines()]
        ids = {item["knowledge_id"] for item in candidates}
        reviewers = {item["review_status"] for item in candidates}
        self.assertEqual(reviewers, {"pending_owner_review", "pending_music_mentor_review"})
        self.assertEqual(sum(item["review_status"] == "pending_owner_review" for item in candidates), 22)
        self.assertEqual(sum(item["review_status"] == "pending_music_mentor_review" for item in candidates), 24)
        self.assertTrue(all(item.get("source_note") or item.get("source_urls") for item in candidates))

        call_command("import_ai_dataset", dry_run=True, stdout=out)
        self.assertIn("46/46", out.getvalue())
        self.assertFalse(ClubKnowledge.objects.filter(knowledge_id__in=ids).exists())

        call_command("import_ai_dataset", stdout=StringIO())
        pending = ClubKnowledge.objects.filter(knowledge_id__in=ids, approval_status=ApprovalStatus.PENDING, is_active=False)
        self.assertEqual(pending.count(), 46)
        self.assertEqual(set(pending.values_list("knowledge_id", flat=True)), ids)
        _, sources = retrieve_knowledge_with_sources("Thanh toán vé VietQR", user=self.member)
        self.assertFalse(ids & {source.get("knowledge_id") for source in sources})

    def test_heldout_variants_multiple_details_and_live_public_schedule(self):
        now = timezone.now()
        public = Event.objects.create(
            name="Đêm nhạc kiểm định", location="Phòng Nhịp Phách",
            starts_at=now + timedelta(days=2), register_deadline=now + timedelta(days=1),
            status=EventStatus.OPEN, visibility=EventVisibility.PUBLIC,
        )
        internal = Event.objects.create(
            name="Tập dượt giới hạn", location="Phòng nội bộ kiểm định",
            starts_at=now + timedelta(days=3), register_deadline=now + timedelta(days=2),
            status=EventStatus.OPEN, visibility=EventVisibility.INTERNAL,
        )
        accented = "Chương trình sắp tới bắt đầu lúc nào và diễn ra ở đâu?"
        plain = "chuong trinh sap toi bat dau luc nao va dien ra o dau?"
        for query in (accented, plain):
            with self.subTest(query=query):
                reply = self.ask(query, self.guest)
                self.assertIn(public.name, reply["text"])
                self.assertIn(public.location, reply["text"])
                self.assertIn(timezone.localtime(public.starts_at).strftime("%H:%M %d/%m"), reply["text"])
                self.assertEqual([link["url"] for link in reply["links"]], [reverse("events:detail", args=[public.pk])])
                self.assertNotIn(internal.name, reply["text"])
        self.assertIn(internal.name, self.ask(accented, self.member)["text"])

        previous_location, previous_time = public.location, public.starts_at
        Event.objects.filter(pk=public.pk).update(location="Phòng Nhịp Mới", starts_at=now + timedelta(days=5, hours=2))
        public.refresh_from_db()
        changed = self.ask(plain, self.guest)
        self.assertIn(public.location, changed["text"])
        self.assertIn(timezone.localtime(public.starts_at).strftime("%H:%M %d/%m"), changed["text"])
        self.assertNotIn(previous_location, changed["text"])
        self.assertNotIn(timezone.localtime(previous_time).strftime("%H:%M %d/%m"), changed["text"])

    def test_missing_public_schedule_and_out_of_scope_finance(self):
        reply = self.ask("Lịch chương trình sắp tới có thông tin gì?", self.guest)
        self.assertIn("Hiện chưa có sự kiện", reply["text"])
        self.assertEqual([link["url"] for link in reply["links"]], [reverse("events:list")])

        for user in (self.guest, self.member):
            with self.subTest(user=user.username):
                denied = self.ask("Mình xem số tổng thu chi của sổ quỹ CLB ở đâu?", user)
                self.assertEqual(denied["intent"], "finance_summary")
                self.assertIn("không có quyền", denied["text"])
                self.assertFalse(denied["links"])

    def test_approved_source_visibility_for_guest_and_member(self):
        for visibility in KnowledgeVisibility:
            ClubKnowledge.objects.create(
                knowledge_id=f"VERIFY-{visibility.value}", title=f"Bản hòa âm kiểm định {visibility.value}",
                keywords="hòa âm kiểm định", content=f"Nguồn kiểm định {visibility.value}",
                category=KnowledgeCategory.GENERAL, visibility=visibility,
                approval_status=ApprovalStatus.APPROVED, is_active=True,
            )

        for user, allowed in ((self.guest, {"PUBLIC"}), (self.member, {"PUBLIC", "INTERNAL"})):
            with self.subTest(user=user.username):
                _, sources = retrieve_knowledge_with_sources("bản hòa âm kiểm định", user=user)
                self.assertEqual({source["visibility"] for source in sources}, allowed)
                self.assertEqual({source["knowledge_id"] for source in sources}, {f"VERIFY-{v}" for v in allowed})
