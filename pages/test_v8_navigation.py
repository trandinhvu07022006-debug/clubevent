"""V8 · Menu, Tạo nhanh, thanh dưới, tìm kiếm, trung tâm phê duyệt và lịch thống nhất theo vai trò."""
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from events.agenda import agenda
from events.models import Event, EventDuty, EventStaff, EventStatus, EventVisibility
from events.templatetags.kmg_navigation import access_for
from operations.approvals import queues
from organization.models import PositionCode, TransferStatus
from organization.services import (
    GovernanceError,
    appoint_officer,
    approve_club_member,
    bootstrap_organization_catalog,
)
from organization.transfers import advance_transfer, request_transfer, waiting_for
from pages.search import search
from programs.models import PracticeParticipant, PracticeSession


def fresh(user):
    return User.objects.get(pk=user.pk)


class ClubRoles(TestCase):
    """Một CLB nhỏ có đủ các vai trò dùng để đối chiếu quyền."""

    @classmethod
    def setUpTestData(cls):
        catalog = bootstrap_organization_catalog()
        cls.media, cls.specialty = catalog["departments"]["MEDIA_EVENT"], catalog["departments"]["SPECIALTY"]
        pos = catalog["positions"]
        cls.admin = cls.make("nav_admin", Role.ADMIN)
        cls.guest = cls.make("nav_guest")
        cls.staff = cls.make("nav_staff", Role.STAFF)
        cls.chairman, cls.vice, cls.head, cls.media_head, cls.advisor = (
            cls.make(f"nav_{n}") for n in ("chairman", "vice", "head", "mediahead", "advisor"))
        appoint_officer(cls.admin, cls.chairman, pos[PositionCode.CHAIRMAN])
        cls.chairman = fresh(cls.chairman)
        appoint_officer(cls.admin, cls.vice, pos[PositionCode.VICE_CHAIRMAN])
        appoint_officer(cls.chairman, cls.head, pos[PositionCode.DEPT_HEAD], department=cls.specialty)
        appoint_officer(cls.chairman, cls.media_head, pos[PositionCode.DEPT_HEAD], department=cls.media)
        appoint_officer(cls.admin, cls.advisor, pos[PositionCode.ADVISOR])
        cls.member, cls.door = cls.make("nav_member"), cls.make("nav_door", phone="0900000000")
        for user in (cls.member, cls.door):
            approve_club_member(cls.chairman, user, departments=[cls.specialty])
        cls.show = cls.event("Đêm nhạc Acoustic", timezone.now() + timedelta(days=3))
        EventStaff.objects.create(event=cls.show, user=cls.door, duty=EventDuty.CHECKIN)
        EventStaff.objects.create(event=cls.show, user=cls.door, duty=EventDuty.PAYMENT)
        cls.ROLES = {n: fresh(getattr(cls, n)) for n in (
            "admin", "guest", "staff", "chairman", "vice", "head", "advisor", "member", "door")}

    def setUp(self):
        cache.clear()

    @staticmethod
    def make(name, role=Role.GUEST, **kw):
        return User.objects.create_user(name, email=f"{name}@example.test", password="x", full_name=f"Họ Tên {name}",
                                        role=role, email_verified_at=timezone.now(), **kw)

    @classmethod
    def event(cls, name, starts_at, **kw):
        return Event.objects.create(name=name, starts_at=starts_at, ends_at=starts_at + timedelta(hours=2),
                                    location="Hội trường", register_deadline=starts_at - timedelta(hours=1),
                                    created_by=cls.admin, **{"status": EventStatus.OPEN, **kw})

    def nav(self, user):
        """Menu đúng như trang thật đã hiển thị cho người này."""
        self.client.force_login(user)
        return self.client.get(reverse("events:list")).context["nav"]


class NavigationTests(ClubRoles):
    def test_every_menu_item_opens_for_the_role_that_sees_it(self):
        for role, user in self.ROLES.items():
            cache.clear()
            nav = self.nav(user)
            links = {link.url: link.label for section in nav["sections"] for link in section.links}
            links |= {link.url: f"Tạo {link.label}" for link in nav["create"]}
            links |= {link.url: link.label for link, _ in nav["dock"]}
            self.assertGreaterEqual(len(links), 6, role)
            for url, label in links.items():
                with self.subTest(role=role, item=label, url=url):
                    path, _, anchor = url.partition("#")
                    response = self.client.get(path, follow=True)
                    self.assertEqual(response.status_code, 200)
                    if anchor:
                        self.assertContains(response, f'id="{anchor}"')

    def test_menu_shows_each_role_its_own_scope(self):
        def labels(user):
            cache.clear()
            return {link.label for section in self.nav(user)["sections"] for link in section.links}

        guest, member, door = (labels(self.ROLES[r]) for r in ("guest", "member", "door"))
        self.assertFalse(guest & {"Việc của tôi", "Chờ duyệt", "Tài chính", "Bảng tin", "Tài khoản và phân quyền"})
        self.assertFalse(member & {"Chờ duyệt", "Thanh toán vé", "Quản trị tổ chức", "AI Studio"})
        self.assertIn("Thanh toán vé", door)
        self.assertNotIn("Tạo sự kiện", door)
        self.assertIn("Quản trị tổ chức", labels(self.ROLES["chairman"]))
        self.assertNotIn("Tài khoản và phân quyền", labels(self.ROLES["chairman"]))
        advisor = labels(self.ROLES["advisor"])
        self.assertIn("Giám sát CLB", advisor)
        self.assertFalse(advisor & {"Việc của tôi", "Chờ duyệt"})

    def test_dashboard_offers_duties_only_to_people_who_have_some(self):
        for role, expected in (("member", False), ("guest", False), ("door", True), ("head", True), ("chairman", True)):
            cache.clear()
            self.client.force_login(self.ROLES[role])
            page = self.client.get(reverse("pages:dashboard") + "?space=org")
            self.assertEqual(page.context["has_duties"], expected, role)
            self.assertEqual(page.context["space"], "org" if expected else "me", role)
        self.client.force_login(self.ROLES["advisor"])
        self.assertRedirects(self.client.get(reverse("pages:dashboard")), reverse("organization:advisor_overview"))


class SearchTests(ClubRoles):
    def find(self, user, query):
        access = access_for(user, club_access=user.has_active_club_access, assigns=False, payments=False)
        return {label: [hit.title for hit in hits] for label, hits, _ in search(user, query, access)}

    def test_search_ignores_accents_and_respects_visibility(self):
        self.event("Họp nội bộ ban nhạc", timezone.now() + timedelta(days=5), visibility=EventVisibility.INTERNAL)
        self.event("Ban nhạc bản nháp", timezone.now() + timedelta(days=6), status=EventStatus.DRAFT)
        self.assertEqual(self.find(self.ROLES["guest"], "dem nhac")["Sự kiện"], ["Đêm nhạc Acoustic"])
        self.assertNotIn("Sự kiện", self.find(self.ROLES["guest"], "ban nhac"))
        self.assertEqual(self.find(self.ROLES["member"], "ban nhac")["Sự kiện"], ["Họp nội bộ ban nhạc"])
        self.assertIn("Vé của tôi", self.find(self.ROLES["guest"], "ma qr")["Chức năng"])
        self.assertEqual(self.find(self.ROLES["admin"], "a"), {})

    def test_people_are_found_by_name_only_and_only_inside_the_club(self):
        self.assertEqual(self.find(self.ROLES["member"], "nav_door")["Thành viên"], ["Họ Tên nav_door"])
        self.assertNotIn("Thành viên", self.find(self.ROLES["guest"], "nav_door"))
        for private in ("nav_door@example.test", "0900000000"):
            self.assertEqual(self.find(self.ROLES["member"], private), {})
        self.client.force_login(self.member)
        page = self.client.get(reverse("pages:search"), {"q": "nav_door"})
        self.assertContains(page, "Họ Tên nav_door")
        self.assertNotContains(page, "nav_door@example.test")


class CalendarTests(ClubRoles):
    def test_overlapping_commitments_are_flagged(self):
        start = self.show.starts_at + timedelta(minutes=30)
        rehearsal = PracticeSession.objects.create(title="Tập band", created_by=self.head, department=self.specialty,
                                                   starts_at=start, ends_at=start + timedelta(hours=2), location="P1")
        PracticeParticipant.objects.create(session=rehearsal, user=self.door)
        rows = agenda(self.ROLES["door"], timezone.now(), timezone.now() + timedelta(days=7))
        clash = {e.kind: e.clash for e in rows if e.mine}
        self.assertIn("Đêm nhạc Acoustic", clash["practice"])
        self.assertEqual(clash["duty"], "Tập band")
        self.client.force_login(self.door)
        page = self.client.get(reverse("events:calendar"), {"cua-toi": "1", "y": timezone.localtime(start).year, "m": timezone.localtime(start).month})
        self.assertContains(page, "Tập band")

    def test_other_people_do_not_see_a_private_rehearsal_or_duty(self):
        kinds = {e.kind for e in agenda(self.ROLES["guest"], timezone.now(), timezone.now() + timedelta(days=7))}
        self.assertEqual(kinds, {"event"})


class TransferTests(ClubRoles):
    def open_request(self, **kw):
        return request_transfer(self.ROLES["member"], self.media, reason="Muốn học làm truyền thông", **kw)

    def test_request_goes_through_both_departments_then_the_board(self):
        request = self.open_request()
        self.assertEqual(waiting_for(self.ROLES["head"]), [request])
        self.assertEqual(waiting_for(fresh(self.media_head)), [])
        self.assertIn("transfers", [q.key for q in queues(self.ROLES["head"]) if q.count])
        with self.assertRaises(GovernanceError):
            self.open_request()

        request = advance_transfer(self.ROLES["head"], request, expected=TransferStatus.SUBMITTED, approve=True)
        with self.assertRaisesMessage(GovernanceError, "người khác xử lý"):
            advance_transfer(self.ROLES["chairman"], request, expected=TransferStatus.SUBMITTED, approve=True)
        request = advance_transfer(fresh(self.media_head), request, expected=TransferStatus.RELEASED, approve=True)
        self.assertEqual(waiting_for(self.ROLES["head"]), [])
        request = advance_transfer(self.ROLES["chairman"], request, expected=TransferStatus.ACCEPTED, approve=True)
        self.assertEqual(request.status, TransferStatus.APPROVED)
        member = fresh(self.member)
        self.assertEqual(member.club_membership.primary_department, self.media)
        self.assertEqual(list(member.department_memberships.filter(status="ACTIVE").values_list("department", flat=True)),
                         [self.media.pk])

    def test_keeping_the_old_department_makes_it_concurrent(self):
        request = self.open_request(keep_old=True)
        for step in (TransferStatus.SUBMITTED, TransferStatus.RELEASED, TransferStatus.ACCEPTED):
            request = advance_transfer(self.ROLES["chairman"], request, expected=step, approve=True)
        self.assertEqual(fresh(self.member).club_membership.primary_department, self.media)
        self.assertEqual(self.member.department_memberships.filter(status="ACTIVE").count(), 2)

    def test_rejection_needs_a_reason_and_changes_nothing(self):
        request = self.open_request()
        with self.assertRaises(GovernanceError):
            advance_transfer(self.ROLES["head"], request, expected=TransferStatus.SUBMITTED, approve=False)
        advance_transfer(self.ROLES["head"], request, expected=TransferStatus.SUBMITTED, approve=False, note="Đang mùa diễn")
        self.assertEqual(fresh(self.member).club_membership.primary_department, self.specialty)

    def test_web_flow_and_strangers(self):
        self.client.force_login(self.member)
        self.client.post(reverse("organization:transfer_request_create"),
                         {"to_department": self.media.pk, "reason": "Muốn học làm truyền thông"})
        self.assertEqual(self.member.transfer_requests.count(), 1)
        self.assertNotContains(self.client.get(reverse("organization:transfer_requests")), "Xác nhận đã bàn giao")
        self.client.force_login(self.head)
        self.assertContains(self.client.get(reverse("organization:transfer_requests")), "Xác nhận đã bàn giao")
