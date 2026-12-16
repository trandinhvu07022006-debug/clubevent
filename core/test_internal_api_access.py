from datetime import timedelta

from django.conf import settings
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AccountStatus, Role, User
from evaluations.models import MemberRecognition, RecognitionScope, RecognitionStatus
from organization.models import (
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    DepartmentMembership,
    DeptMembershipStatus,
    PositionCode,
    ScopeType,
)
from organization.services import bootstrap_organization_catalog
from programs.models import PracticeParticipant, PracticeResponseStatus, PracticeSession, TrainingCourse


class InternalApiAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        catalog = bootstrap_organization_catalog()
        cls.department = catalog["departments"]["SPECIALTY"]
        other_department = catalog["departments"]["TECHNICAL"]
        for role in ("guest", "pending", "suspended", "unassigned", "member", "head", "advisor", "admin"):
            user = User.objects.create_user(
                username=role,
                role=Role.ADMIN if role == "admin" else Role.GUEST,
                account_status=AccountStatus.ACTIVE,
            )
            setattr(cls, role, user)
        for user, status in (
            (cls.pending, ClubMembershipStatus.PENDING),
            (cls.suspended, ClubMembershipStatus.SUSPENDED),
            (cls.unassigned, ClubMembershipStatus.ACTIVE),
            (cls.member, ClubMembershipStatus.ACTIVE),
            (cls.head, ClubMembershipStatus.ACTIVE),
        ):
            ClubMembership.objects.create(user=user, member_code=f"KMG-TEST-{user.pk}", status=status)
        for user in (cls.pending, cls.suspended, cls.member, cls.head):
            DepartmentMembership.objects.create(
                department=cls.department, user=user, status=DeptMembershipStatus.ACTIVE,
            )
        for user, position, scope, department in (
            (cls.head, PositionCode.DEPT_HEAD, ScopeType.DEPARTMENT, cls.department),
            (cls.pending, PositionCode.DEPT_HEAD, ScopeType.DEPARTMENT, other_department),
            (cls.advisor, PositionCode.ADVISOR, ScopeType.CLUB, None),
        ):
            Appointment.objects.create(
                user=user, position=catalog["positions"][position], scope_type=scope, department=department,
                appointed_by=cls.admin,
            )

        starts_at = timezone.now() + timedelta(days=1)
        ends_at = starts_at + timedelta(hours=2)
        cls.schedule_data = {
            "title": "Lịch kiểm thử", "location": "Phòng kiểm thử",
            "starts_at": starts_at.isoformat(), "ends_at": ends_at.isoformat(),
        }
        cls.course = TrainingCourse.objects.create(
            department=cls.department, title="Khóa nội bộ",
            starts_at=starts_at, ends_at=ends_at,
        )
        cls.practice = PracticeSession.objects.create(
            department=other_department, title="Buổi tập chéo ban",
            starts_at=starts_at, ends_at=ends_at,
        )
        for user in (cls.guest, cls.pending, cls.suspended, cls.unassigned, cls.member):
            PracticeParticipant.objects.create(session=cls.practice, user=user)

        recognitions = [
            (RecognitionStatus.VERIFIED, True, "Vinh danh công khai kiểm thử"),
            (RecognitionStatus.VERIFIED, False, "Vinh danh nội bộ kiểm thử"),
            (RecognitionStatus.PROPOSED, True, "Đề cử chưa xác nhận kiểm thử"),
        ]
        cls.awards = [
            MemberRecognition.objects.create(
                recipient=cls.member, department=cls.department, proposed_by=cls.head,
                status=status, is_public=public, title=title, citation="Nội dung kiểm thử",
            )
            for status, public, title in recognitions
        ]

    def _post(self, name, payload, *args):
        return self.client.post(reverse(f"api_v1:{name}", args=args), payload, content_type="application/json")

    def _nomination(self):
        return {
            "recipient_id": self.member.pk, "department_id": self.department.pk,
            "scope": RecognitionScope.DEPARTMENT, "title": "Đề cử kiểm thử", "citation": "Nội dung kiểm thử",
        }

    def _assert_denied(self, response, status, code="PERMISSION_DENIED"):
        self.assertEqual(response.status_code, status)
        self.assertFalse(response.json()["ok"])
        self.assertEqual(response.json()["error"]["code"], code)

    def test_internal_read_and_write_require_club_access(self):
        for actor in (None, self.guest, self.pending, self.suspended, self.unassigned):
            with self.subTest(actor=actor):
                self.client.logout()
                if actor is not None:
                    self.client.force_login(actor)
                status, code = {
                    None: (401, "AUTHENTICATION_REQUIRED"),
                    self.suspended: (403, "MEMBERSHIP_SUSPENDED"),
                }.get(actor, (403, "PERMISSION_DENIED"))
                for name in ("recognitions", "training_courses", "practice_sessions"):
                    self._assert_denied(self.client.get(reverse(f"api_v1:{name}")), status, code)
                self._assert_denied(self._post("recognitions", self._nomination()), status, code)
                self._assert_denied(
                    self._post("recognition_verify", {"decision": "APPROVE"}, self.awards[2].pk), status, code,
                )
                for name in ("training_courses", "practice_sessions"):
                    self._assert_denied(self._post(name, {
                        **self.schedule_data, "department_id": self.department.pk,
                    }), status, code)
                self._assert_denied(self._post("training_enroll", {}, self.course.pk), status, code)
                self._assert_denied(self._post("practice_attendance", {
                    "response_status": PracticeResponseStatus.CONFIRMED,
                }, self.practice.pk), status, code)

        self.assertEqual(MemberRecognition.objects.count(), 3)
        self.assertEqual(TrainingCourse.objects.count(), 1)
        self.assertEqual(PracticeSession.objects.count(), 1)
        self.assertFalse(self.course.enrollments.exists())
        self.assertFalse(
            self.practice.participants.exclude(response_status=PracticeResponseStatus.INVITED).exists()
        )

    def test_public_recognition_listing_preserves_the_verified_public_subset(self):
        url = reverse("api_v1:recognitions") + "?public_only=1"
        self._assert_denied(self.client.get(url), 401, "AUTHENTICATION_REQUIRED")
        self.client.force_login(self.guest)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.json()["data"]], [self.awards[0].pk])
        self._assert_denied(self.client.post(url, self._nomination(), content_type="application/json"), 403)

        self.client.logout()
        home = self.client.get(reverse("public_portal:home"))
        self.assertContains(home, self.awards[0].title)
        for award in self.awards[1:]:
            self.assertNotContains(home, award.title)

    def test_members_officers_advisors_and_admins_retain_internal_reads(self):
        for actor in (self.member, self.head, self.advisor, self.admin):
            self.client.force_login(actor)
            for name, ids in (
                ("recognitions", {award.pk for award in self.awards}),
                ("training_courses", {self.course.pk}),
                ("practice_sessions", {self.practice.pk}),
            ):
                with self.subTest(actor=actor, name=name):
                    response = self.client.get(reverse(f"api_v1:{name}"))
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual({row["id"] for row in response.json()["data"]}, ids)

    def test_writes_preserve_self_service_read_only_and_management_scope(self):
        self.client.force_login(self.member)
        self.assertEqual(self._post("training_enroll", {}, self.course.pk).status_code, 201)
        self.assertEqual(self._post("practice_attendance", {
            "response_status": PracticeResponseStatus.CONFIRMED,
        }, self.practice.pk).status_code, 200)
        self._assert_denied(self._post("recognitions", self._nomination()), 403)
        self._assert_denied(self._post("practice_attendance", {
            "user_id": self.guest.pk, "response_status": PracticeResponseStatus.CONFIRMED,
        }, self.practice.pk), 403)

        self.client.force_login(self.advisor)
        self._assert_denied(self._post("training_enroll", {}, self.course.pk), 403)
        self._assert_denied(self._post("recognition_verify", {"decision": "APPROVE"}, self.awards[2].pk), 403)

        self.client.force_login(self.head)
        self.assertEqual(self._post("recognitions", self._nomination()).status_code, 201)
        for name in ("training_courses", "practice_sessions"):
            self.assertEqual(self._post(name, {
                **self.schedule_data, "department_id": self.department.pk,
            }).status_code, 201)
            self._assert_denied(self._post(name, {
                **self.schedule_data, "department_id": self.practice.department_id,
            }), 403)

        self.client.force_login(self.admin)
        self.assertEqual(self._post("recognition_verify", {"decision": "APPROVE"}, self.awards[2].pk).status_code, 200)
        for name in ("training_courses", "practice_sessions"):
            self.assertEqual(self._post(name, {
                **self.schedule_data, "department_id": self.practice.department_id,
            }).status_code, 201)

    def test_anonymous_writes_return_401_and_authenticated_writes_require_csrf(self):
        client = Client(enforce_csrf_checks=True)
        endpoints = (
            ("recognitions", ()), ("recognition_verify", (self.awards[2].pk,)),
            ("training_courses", ()), ("training_enroll", (self.course.pk,)),
            ("practice_sessions", ()), ("practice_attendance", (self.practice.pk,)),
        )
        for name, args in endpoints:
            with self.subTest(endpoint=name):
                self._assert_denied(client.post(reverse(f"api_v1:{name}", args=args)), 401, "AUTHENTICATION_REQUIRED")

        client.force_login(self.member)
        url = reverse("api_v1:training_enroll", args=[self.course.pk])
        self.assertEqual(client.post(url).status_code, 403)
        self.assertFalse(self.course.enrollments.exists())
        token = "a" * 32
        client.cookies[settings.CSRF_COOKIE_NAME] = token
        self.assertEqual(client.post(url, headers={"X-CSRFToken": token}).status_code, 201)
