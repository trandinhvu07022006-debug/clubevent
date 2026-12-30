"""V8 · Casting: chấm điểm có trọng số, dự bị, bổ sung hồ sơ, hai nguyện vọng và quyền xem đơn."""
from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, Role, User
from notifications.models import Notification
from operations.approvals import queues
from organization.models import GrantBundleCode, PositionCode
from organization.services import (
    appoint_officer,
    approve_club_member,
    bootstrap_organization_catalog,
    grant_delegated_permissions,
)
from organization.sync import legacy_department_for

from . import casting
from .models import SECOND_CHOICE, Application, ApplicationStatus, CastingScore, RecruitmentRound
from .services import RecruitmentError, record_casting_absence, review_application, submit_application

MARKS = {"performance": 8, "ear": 7, "learning": 9, "teamwork": 6, "attitude": 10}


class CastingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        catalog = bootstrap_organization_catalog()
        pos, depts = catalog["positions"], catalog["departments"]
        cls.admin = cls.make("cast_admin", role=Role.ADMIN)
        cls.chair, cls.head, cls.deputy, cls.media_head = (
            cls.make(f"cast_{n}") for n in ("chair", "head", "deputy", "media"))
        cls.applicant = cls.make("cast_applicant", phone="0911222333")
        appoint_officer(cls.admin, cls.chair, pos[PositionCode.CHAIRMAN])
        cls.chair = cls.fresh(cls.chair)
        approve_club_member(cls.chair, cls.deputy, departments=[depts["SPECIALTY"]])
        for user, code, dept in ((cls.head, PositionCode.DEPT_HEAD, "SPECIALTY"),
                                 (cls.deputy, PositionCode.DEPUTY_HEAD, "SPECIALTY"),
                                 (cls.media_head, PositionCode.DEPT_HEAD, "MEDIA_EVENT")):
            appoint_officer(cls.chair, user, pos[code], department=depts[dept])
        cls.chair, cls.head, cls.deputy, cls.media_head = map(
            cls.fresh, (cls.chair, cls.head, cls.deputy, cls.media_head))
        # Phó ban chỉ chấm casting khi Trưởng ban đã ủy quyền gói chuyên môn.
        grant_delegated_permissions(cls.head, cls.deputy.appointments.get(), GrantBundleCode.BUNDLE_TRAINING_CONTENT,
                                    "Hội đồng casting")
        cls.specialty = legacy_department_for(depts["SPECIALTY"], create=True)
        cls.media = legacy_department_for(depts["MEDIA_EVENT"], create=True)
        now = timezone.now()
        cls.round = RecruitmentRound.objects.create(name="Đợt thử", opens_at=now - timedelta(days=1),
                                                    closes_at=now + timedelta(days=5))

    def setUp(self):
        cache.clear()

    @staticmethod
    def make(name, role=Role.GUEST, **kw):
        return User.objects.create_user(name, email=f"{name}@example.test", password="x", full_name=f"Tên {name}",
                                        role=role, email_verified_at=timezone.now(), **kw)

    @staticmethod
    def fresh(user):
        return User.objects.get(pk=user.pk)

    def application(self, status=ApplicationStatus.INTERVIEW, **kw):
        return Application.objects.create(
            round=self.round, user=self.applicant, strengths="Guitar", motivation="Thích đàn", status=status,
            interview_at=timezone.now() - timedelta(hours=1) if status == ApplicationStatus.INTERVIEW else None,
            **{"department": self.specialty, **kw})

    def test_score_is_weighted_and_never_decides_by_itself(self):
        app = self.application()
        self.assertEqual(casting.save_score(self.head, app, MARKS).total, 28 + 14 + 18 + 9 + 10)
        app.refresh_from_db()
        self.assertEqual(app.status, ApplicationStatus.INTERVIEW)
        self.assertIn("ít nhất 2", casting.summary(app)["warnings"][0])

        casting.save_score(self.deputy, app, dict.fromkeys(MARKS, 5))
        report = casting.summary(app)
        self.assertEqual(report["average"], 64.5)
        self.assertEqual(len(report["warnings"]), 1)
        self.assertIn("29.0 điểm", report["warnings"][0])
        casting.save_score(self.deputy, app, dict.fromkeys(MARKS, 7))
        self.assertEqual(app.scores.count(), 2)
        self.assertEqual(casting.summary(app)["warnings"], [])

    def test_bad_marks_and_wrong_judges_are_refused(self):
        app = self.application()
        for marks in ({**MARKS, "ear": 11}, {**MARKS, "ear": ""}, {**MARKS, "ear": "nan"}, {}):
            with self.assertRaises(RecruitmentError):
                casting.save_score(self.head, app, marks)
        for user in (self.media_head, self.applicant):
            with self.assertRaises(PermissionDenied):
                casting.save_score(user, app, MARKS)
        self.assertFalse(CastingScore.objects.exists())

    def test_changing_the_rubric_keeps_scores_already_given(self):
        app = self.application()
        casting.save_score(self.head, app, MARKS)
        with override_settings(CASTING_RUBRICS={"SPECIALTY": (("solo", "Độc tấu", 100),)}):
            self.assertEqual(len(casting.rubric_for(app)), 5)
            self.assertEqual(casting.summary(app)["average"], 79.0)
        with patch.object(casting, "RUBRICS", {"SPECIALTY": (("solo", "Độc tấu", 90),)}):
            app.scores.all().delete()
            with self.assertRaisesMessage(RecruitmentError, "100%"):
                casting.rubric_for(app)

    def test_judge_sees_the_application_without_contact_or_decision(self):
        app = self.application()
        url = reverse("recruitment:review_detail", args=[app.pk])
        self.assertTrue(any(q.key == "casting" and q.count for q in queues(self.deputy)))
        self.client.force_login(self.deputy)
        page = self.client.get(url)
        self.assertContains(page, "Lưu phiếu chấm")
        self.assertNotContains(page, "cast_applicant@example.test")
        self.assertNotContains(page, "0911222333")
        self.assertNotContains(page, "Lưu quyết định")
        self.client.post(url, {"status": "ACCEPTED", "note": "thử"})
        app.refresh_from_db()
        self.assertEqual(app.status, ApplicationStatus.INTERVIEW)
        self.client.post(url, {"action": "score", **{f"mark_{k}": v for k, v in MARKS.items()}})
        self.assertEqual(app.scores.get().judge, self.deputy)
        self.assertFalse(any(q.key == "casting" and q.count for q in queues(self.deputy)))
        self.client.force_login(self.media_head)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_accepting_after_casting_needs_a_score_or_a_private_reason(self):
        app = self.application()
        with self.assertRaisesMessage(RecruitmentError, "phiếu chấm"):
            review_application(self.head, app, ApplicationStatus.ACCEPTED, note="Chào mừng")
        with self.captureOnCommitCallbacks(execute=True):
            review_application(self.head, app, ApplicationStatus.ACCEPTED, special_reason="Giải nhất cấp trường")
        self.assertTrue(AuditLog.objects.filter(note__contains="Giải nhất cấp trường").exists())
        self.assertFalse(Notification.objects.filter(user=self.applicant, message__contains="Giải nhất").exists())
        self.assertTrue(self.fresh(self.applicant).has_active_club_access)

    def test_reserve_reschedule_and_absence(self):
        app = self.application()
        record_casting_absence(self.head, app)
        later = timezone.now() + timedelta(days=2)
        review_application(self.head, app, ApplicationStatus.INTERVIEW, interview_at=later)
        app.refresh_from_db()
        self.assertEqual((app.casting_absences, app.interview_at), (1, later))
        with self.assertRaisesMessage(RecruitmentError, "sau giờ casting"):
            record_casting_absence(self.head, app)
        review_application(self.head, app, ApplicationStatus.RESERVE)
        casting.save_score(self.head, app, MARKS)
        review_application(self.head, app, ApplicationStatus.ACCEPTED)
        app.refresh_from_db()
        self.assertEqual(app.status, ApplicationStatus.ACCEPTED)

    def test_supplement_returns_the_application_to_the_queue(self):
        app = self.application(ApplicationStatus.PENDING)
        with self.assertRaises(RecruitmentError):
            review_application(self.head, app, ApplicationStatus.NEED_INFO)
        review_application(self.head, app, ApplicationStatus.NEED_INFO, note="Gửi thêm video")
        self.client.force_login(self.applicant)
        self.assertContains(self.client.get(reverse("recruitment:my_application")), "Gửi hồ sơ bổ sung")
        url = reverse("recruitment:supplement", args=[app.pk])
        data = {"strengths": "Guitar, hát", "portfolio_url": "https://example.test/v", "motivation": "Thích đàn"}
        self.client.post(url, data)
        app.refresh_from_db()
        self.assertEqual((app.status, app.strengths), (ApplicationStatus.PENDING, "Guitar, hát"))
        self.client.post(url, {**data, "strengths": "Sửa lần hai"})
        app.refresh_from_db()
        self.assertEqual(app.strengths, "Guitar, hát")
        self.client.force_login(self.head)
        self.assertEqual(self.client.post(url, data).status_code, 404)

    def test_second_choice_is_reviewed_afresh_by_its_own_department(self):
        app = self.application(second_department=self.media)
        casting.save_score(self.head, app, MARKS)
        review_application(self.head, app, SECOND_CHOICE)
        app.refresh_from_db()
        self.assertEqual((app.department, app.second_department, app.status, app.interview_at),
                         (self.media, None, ApplicationStatus.PENDING, None))
        self.assertEqual(casting.summary(app)["scores"], [])
        self.assertEqual(app.scores.count(), 1)
        self.assertFalse(app.can_be_reviewed_by(self.head))
        self.assertTrue(app.can_be_reviewed_by(self.media_head))

    def test_only_the_board_can_admit_to_two_departments(self):
        app = self.application(ApplicationStatus.PENDING, second_department=self.media)
        with self.assertRaisesMessage(RecruitmentError, "Ban mình"):
            review_application(self.head, app, ApplicationStatus.ACCEPTED, departments=[self.specialty, self.media])
        review_application(self.chair, app, ApplicationStatus.ACCEPTED, departments=[self.specialty, self.media])
        self.assertEqual(self.applicant.department_memberships.filter(status="ACTIVE").count(), 2)

    @override_settings(RECRUIT_KMA_ONLY=False)
    def test_the_same_department_cannot_be_chosen_twice(self):
        app = Application(department=self.media, second_department=self.media, strengths="x", motivation="y")
        with self.assertRaisesMessage(RecruitmentError, "khác nguyện vọng 1"):
            submit_application(self.applicant, self.round, app)
