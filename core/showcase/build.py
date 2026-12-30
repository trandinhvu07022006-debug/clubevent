"""Dựng bộ dữ liệu trình diễn theo dòng thời gian, từ lúc lập CLB tới hôm nay."""
from __future__ import annotations

from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management import call_command
from django.test.utils import override_settings
from django.utils import timezone

from accounts.models import AccountStatus, Affiliation, Role, User, UserProfile
from evaluations import services as evaluations
from events import services as events
from events.models import Event, EventDuty, TicketType
from feedback.services import submit_feedback
from finance import dues
from finance import services as finance
from finance.models import FundCategory
from operations import services as operations
from operations.models import (
    AppealTargetType,
    CheckinStatus,
    ClubEventScope,
    EventAttendance,
    EventDeptRoleType,
    TaskPriority,
    TaskReviewDecision,
    TaskWorkflowStatus,
)
from organization import services as organization
from organization import transfers
from organization.models import (
    Appointment,
    Department,
    GrantBundleCode,
    Position,
    PositionCode,
    Skill,
    SkillProficiency,
)
from organization.departments import vn_slug
from organization.sync import legacy_department_for
from pages.models import ClubOfficer
from programs import services as programs
from programs.models import (
    AclSubjectType,
    DocumentClassification,
    PracticeResponseStatus,
    ProposalReviewDecision,
    ProposalScope,
    TrainingEnrollmentStatus,
)
from recruitment import casting
from recruitment import services as recruitment
from recruitment.models import SECOND_CHOICE, Application, ApplicationStatus, RecruitmentRound
from registrations import payments
from registrations import services as tickets
from registrations.models import RefundRequest, Ticket, TicketStatus
from social import services as social
from social.models import SocialPostVisibility, SocialReactionType

from . import data
from .clock import at
from .files import docx, picture

MEDIA, SPECIALTY, TECHNICAL = data.MEDIA, data.SPECIALTY, data.TECHNICAL


class ShowcaseError(Exception):
    """Không dựng được bộ trình diễn; thông điệp đã sẵn sàng cho người vận hành."""


def default_show_start(now=None):
    """19:30 hôm nay nếu còn đủ thời gian trình bày, ngược lại là 19:30 ngày mai."""
    local = timezone.localtime(now or timezone.now())
    day = local.date() if local.hour < 15 else local.date() + timedelta(days=1)
    return timezone.make_aware(datetime.combine(day, time(19, 30)))


class Showcase:
    """`run()` dựng toàn bộ. Chỉ chạy trên cơ sở dữ liệu chưa có tài khoản nào."""

    def __init__(self, *, password: str, admin_password: str, show_start=None, cast=None):
        self.now = timezone.now().replace(microsecond=0)
        self.show_start = show_start or default_show_start(self.now)
        if self.show_start <= self.now + timedelta(hours=2):
            raise ShowcaseError("Giờ diễn phải cách hiện tại ít nhất 2 giờ để còn đặt vé và check-in.")
        self.password, self.admin_password = make_password(password), make_password(admin_password)
        self.accounts: list[tuple[str, str, str]] = []
        self.cast = cast
        samples = {row[0]: row[1] for row in (*data.MEMBERS, data.ADVISOR, *data.GUESTS, *data.CANDIDATES)}
        self.names = {username: cast.name(username) if cast else name for username, name in samples.items()}
        self.program = [tuple(self.recast(text, samples) for text in row) for row in data.PROGRAM]

    def recast(self, text, samples):
        """Thay tên hư cấu trong một câu bằng tên đang dùng cho vai đó."""
        for username, name in samples.items():
            text = text.replace(name, self.names[username])
        return text

    def unit(self, name) -> Department | None:
        """Ban theo tên trong danh sách CLB; để trống hoặc "Vô Gia Cư" là chưa có Ban."""
        if vn_slug(name) in {"", "vo-gia-cu", "chua-co-ban", "ban-chu-nhiem"}:
            return None
        found = next((d for d in self.departments.values() if vn_slug(d.name) == vn_slug(name)), None)
        if found is None:
            raise ShowcaseError(f'Tệp tên: không có Ban nào tên "{name}".')
        return found

    # --- Tiện ích ---------------------------------------------------------------------------------
    def ago(self, days, hour=None, minute=0):
        """Thời điểm trong quá khứ; có `hour` thì lấy đúng giờ đó của ngày."""
        moment = timezone.localtime(self.now - timedelta(days=days))
        return moment if hour is None else moment.replace(hour=hour, minute=minute, second=0)

    def ahead(self, days, hour, minute=0):
        day = timezone.localtime(self.now).date() + timedelta(days=days)
        return timezone.make_aware(datetime.combine(day, time(hour, minute)))

    @staticmethod
    def u(username) -> User:
        """Luôn đọc lại từ CSDL: quyền được nhớ tạm trên đối tượng người dùng."""
        return User.objects.get(username=username)

    def users(self, *usernames):
        return [self.u(name) for name in usernames]

    def account(self, username, full_name, note, *, days, kma=True, **extra) -> User:
        with at(self.ago(days)):
            index = len(self.accounts) + 1
            user = User(
                username=username, full_name=full_name, email=f"{username}@demo.kmg.invalid", password=self.password,
                affiliation=Affiliation.KMA if kma else Affiliation.PUBLIC, mssv=f"DEMO{index:03d}" if kma else None,
                account_status=AccountStatus.ACTIVE, email_verified_at=timezone.now(), **extra,
            )
            user.save()
            UserProfile.objects.get_or_create(user=user)
        self.accounts.append((username, full_name, note))
        return user

    # --- Các bước ---------------------------------------------------------------------------------
    def run(self) -> dict:
        """Dựng dữ liệu trình diễn theo từng bước; từ chối chạy nếu cơ sở dữ liệu đã có dữ liệu."""
        if User.objects.exists() or Event.objects.exists():
            raise ShowcaseError("Cơ sở dữ liệu đã có dữ liệu. Bộ trình diễn chỉ dựng trên cơ sở dữ liệu trống.")
        # Không một email nào rời khỏi máy trong lúc dựng dữ liệu.
        with override_settings(EMAIL_BACKEND="django.core.mail.backends.dummy.EmailBackend"):
            for step in (
                self.catalog, self.people, self.officers, self.member_changes, self.skills, self.documents,
                self.past_show, self.main_show, self.other_events, self.work, self.practice, self.main_tickets,
                self.recruitment_round, self.finance_ledger, self.proposals, self.community, self.conduct,
                self.evaluation_cycle, self.knowledge, self.other_members,
            ):
                step()
        return self.summary()

    def catalog(self):
        with at(self.ago(650)):
            self.departments = organization.bootstrap_organization_catalog()["departments"]
            for department in self.departments.values():
                legacy_department_for(department, create=True)
            finance.bootstrap_finance_categories()
        self.media, self.specialty, self.technical = (self.departments[c] for c in (MEDIA, SPECIALTY, TECHNICAL))

    def people(self):
        """Tạo các tài khoản mẫu và cho gia nhập CLB qua đúng quy trình thật."""
        self.account("quantri", "Quản trị hệ thống", "Quản trị hệ thống, mật khẩu riêng", days=640, kma=False,
                     role=Role.ADMIN, is_staff=True, is_superuser=True)
        User.objects.filter(username="quantri").update(password=self.admin_password)
        for username, _, note, codes, days in data.MEMBERS:
            user = self.account(username, self.names[username], note, days=days + 5)
            units = [self.departments[c] for c in codes]
            main = self.unit(self.cast.units.get(username, "")) if self.cast else None
            if main:  # Ban thật là Ban chính, các Ban mà kịch bản cần thành Ban kiêm nhiệm.
                units = [main, *(d for d in units if d != main)]
            with at(self.ago(days)):
                organization.activate_membership(self.u("quantri"), user, units, note="Hồ sơ trình diễn")
        self.account(data.ADVISOR[0], self.names[data.ADVISOR[0]], data.ADVISOR[2], days=500, kma=False)
        for index, (username, _, note) in enumerate(data.GUESTS):
            self.account(username, self.names[username], note, days=60 - index, kma=note.startswith("Sinh viên"))
        for index, (username, _, note) in enumerate(data.CANDIDATES):
            self.account(username, self.names[username], note, days=14 - index)

    def other_members(self):
        """Thành viên thật không có vai trong kịch bản. Thêm sau kỳ thu quỹ để không ai bị ghi là chưa nộp."""
        for name, unit in self.cast.extra if self.cast else ():
            base = vn_slug(name).replace("-", ".") or "thanh.vien"
            username, number = base, 2
            while User.objects.filter(username=username).exists():
                username, number = f"{base}.{number}", number + 1
            department = self.unit(unit)
            user = self.account(username, name, department.name if department else "Chưa có Ban", days=100)
            with at(self.ago(95)):
                organization.activate_membership(
                    self.u("quantri"), user, [department] if department else [], note="Danh sách CLB")

    def officers(self):
        """Bổ nhiệm Ban Chủ nhiệm, Trưởng ban, Phó ban và giao các gói quyền mẫu."""
        positions = {p.code: p for p in Position.objects.all()}

        def appoint(actor, username, code, department=None, **extra):
            return organization.appoint_officer(self.u(actor), self.u(username), positions[code], department, **extra)

        with at(self.ago(110)):
            appoint("quantri", "chunhiem", PositionCode.CHAIRMAN, self.specialty)
            events_vice = appoint("chunhiem", "phocn.sukien", PositionCode.VICE_CHAIRMAN, self.media)
            people_vice = appoint("chunhiem", "phocn.nhansu", PositionCode.VICE_CHAIRMAN, self.specialty)
            appoint("quantri", "covan", PositionCode.ADVISOR)
            for code, department in ((MEDIA, "truyenthong"), (SPECIALTY, "chuyenmon"), (TECHNICAL, "kythuat")):
                appoint("chunhiem", f"tb.{department}", PositionCode.DEPT_HEAD, self.departments[code])
        with at(self.ago(105)):
            chair = self.u("chunhiem")
            for appointment, bundle in (
                (events_vice, GrantBundleCode.PORTFOLIO_EVENT), (events_vice, GrantBundleCode.PORTFOLIO_OPS),
                (people_vice, GrantBundleCode.PORTFOLIO_HR), (people_vice, GrantBundleCode.FINANCE_CHECKER),
            ):
                organization.grant_delegated_permissions(chair, appointment, bundle, "Phân công nhiệm kỳ")
            for department, name in ((self.media, "truyenthong"), (self.specialty, "chuyenmon"), (self.technical, "kythuat")):
                ends = {"ends_at": self.ahead(12, 23, 59)} if name == "kythuat" else {}
                deputy = appoint(f"tb.{name}", f"pb.{name}", PositionCode.DEPUTY_HEAD, department, **ends)
                appoint(f"tb.{name}", f"nc.{name}", PositionCode.CORE_MEMBER, department)
                bundle = {"truyenthong": GrantBundleCode.BUNDLE_TASK_OPS,
                          "chuyenmon": GrantBundleCode.BUNDLE_TRAINING_CONTENT}.get(name)
                if bundle:
                    organization.grant_delegated_permissions(
                        self.u(f"tb.{name}"), deputy, bundle, "Hỗ trợ Trưởng ban trong nhiệm kỳ")
            treasurer = appoint("tb.truyenthong", "thuquy", PositionCode.CORE_MEMBER, self.media, title_note="Thủ quỹ CLB")
            for bundle in (GrantBundleCode.FINANCE_MAKER, GrantBundleCode.FINANCE_RECONCILE, GrantBundleCode.FINANCE_EXPORT):
                organization.grant_delegated_permissions(self.u("chunhiem"), treasurer, bundle, "Thủ quỹ nhiệm kỳ này")
        titles = {PositionCode.DEPT_HEAD: "Trưởng", PositionCode.VICE_CHAIRMAN: "Phó Chủ nhiệm",
                  PositionCode.CHAIRMAN: "Chủ nhiệm", PositionCode.ADVISOR: "Cố vấn"}
        for order, row in enumerate(
            Appointment.objects.filter(position__code__in=titles).select_related("user", "position", "department")
            .order_by("position__rank_order", "department__display_order", "pk"), start=1,
        ):
            label = titles[row.position.code]
            if row.department:
                label = f"{label} {row.department.name[0].lower()}{row.department.name[1:]}"
            # Người đã có sẵn trong bảng (nạp từ migration) thì gắn vào tài khoản, không tạo dòng thứ hai.
            officer = ClubOfficer.objects.filter(name=row.user.full_name, user=None).first() or ClubOfficer(name=row.user.full_name)
            officer.position, officer.user, officer.order, officer.term = label, row.user, order, row.term_label
            officer.department = legacy_department_for(row.department) if row.department else None
            # Vai chưa có người thật giữ thì không đưa lên trang công khai.
            officer.is_current = not self.cast or row.user.username in self.cast.names
            officer.save()
        ClubOfficer.objects.filter(user=None).update(is_current=False)

    def member_changes(self):
        """Tạo các trường hợp thay đổi thành viên: xin chuyển Ban, bảo lưu và rời CLB."""
        with at(self.ago(48)):
            request = transfers.request_transfer(
                self.u("chuyenban"), self.technical, reason="Muốn học vận hành âm thanh để phục vụ đêm nhạc.")
        for days, actor in ((46, "tb.truyenthong"), (45, "tb.kythuat"), (44, "phocn.nhansu")):
            with at(self.ago(days)):
                request = transfers.advance_transfer(
                    self.u(actor), request, expected=request.status, approve=True, note="Đồng ý")
        with at(self.ago(2)):
            request = transfers.request_transfer(
                self.u("choduyetban"), self.specialty, reason="Muốn tham gia đội hát bè của Ban Chuyên môn.", keep_old=True)
        with at(self.ago(1)):
            transfers.advance_transfer(
                self.u("tb.truyenthong"), request, expected=request.status, approve=True, note="Đã bàn giao công việc")
        with at(self.ago(20)):
            organization.suspend_club_member(
                self.u("chunhiem"), self.u("baoluu"), "Thực tập xa trường, xin bảo lưu.",
                suspended_until=self.ahead(40, 23, 59), on_leave=True)
        with at(self.ago(90)):
            organization.mark_member_left_club(self.u("chunhiem"), self.u("cuuthanhvien"), reason="Đã tốt nghiệp")

    def skills(self):
        """Khai và xác minh kỹ năng mẫu."""
        rows = [
            ("nc.chuyenmon", "GUITAR_ACOUSTIC", SkillProficiency.ADVANCED, "tb.chuyenmon", self.specialty),
            ("thanhvien", "GUITAR_ACOUSTIC", SkillProficiency.INTERMEDIATE, "tb.chuyenmon", self.specialty),
            ("tv01", "VOCAL_LEAD", SkillProficiency.ADVANCED, "tb.chuyenmon", self.specialty),
            ("tv04", "DRUMS_CAJON", SkillProficiency.INTERMEDIATE, "tb.chuyenmon", self.specialty),
            ("nc.truyenthong", "GRAPHIC_DESIGN", SkillProficiency.ADVANCED, "tb.truyenthong", self.media),
            ("tv06", "PHOTO_VIDEO", SkillProficiency.INTERMEDIATE, "tb.truyenthong", self.media),
            ("nc.kythuat", "LIVE_SOUND", SkillProficiency.ADVANCED, "tb.kythuat", self.technical),
            ("tv08", "STAGE_LIGHTING", SkillProficiency.INTERMEDIATE, None, None),
            ("daban", "STAGE_MC", SkillProficiency.INTERMEDIATE, None, None),
        ]
        with at(self.ago(70)):
            for username, code, level, reviewer, department in rows:
                skill = organization.declare_user_skill(
                    self.u(username), Skill.objects.get(code=code), level, "Đã tham gia biểu diễn hoặc hậu cần của CLB")
                if reviewer:
                    organization.verify_user_skill(self.u(reviewer), skill, department, True, "Đã xem thực hành")

    def documents(self):
        """Đưa lên các tài liệu mẫu ở nhiều mức độ mật và cấp quyền xem."""
        def upload(actor, title, level, lines, *, days, department=None):
            with at(self.ago(days)):
                document, _version = programs.create_confidential_document(
                    actor=self.u(actor), title=title, classification=level, department=department,
                    uploaded_file=docx("tai-lieu.docx", title, lines), description=lines[0])
            return document

        self.rules_document = upload(
            "chunhiem", "Quy chế sinh hoạt CLB", DocumentClassification.CLUB_INTERNAL, [
                "Quy chế áp dụng cho mọi thành viên chính thức.",
                "Mỗi thành viên có một Ban chính và có thể kiêm nhiệm nhiều Ban.",
                "Báo vắng sự kiện toàn CLB trước hạn phản hồi và ghi rõ lý do.",
            ], days=100)
        self.script_document = upload(
            "tb.truyenthong", f"Kịch bản chương trình {data.SHOW}", DocumentClassification.DEPT_INTERNAL,
            [f"{hour}  {item}  ({owner})" for hour, item, owner in self.program], days=12, department=self.media)
        upload("tb.kythuat", "Sơ đồ âm thanh hội trường", DocumentClassification.DEPT_INTERNAL, [
            "Bốn micro, hai DI box, một mixer 12 kênh.", "Loa chính hai bên, loa kiểm tra đặt trước ca sĩ.",
        ], days=11, department=self.technical)
        minutes = upload("chunhiem", "Biên bản họp Ban Chủ nhiệm", DocumentClassification.HIGHLY_RESTRICTED, [
            "Thống nhất phương án tổ chức và trần chi phí của đêm nhạc.", "Không chia sẻ ra ngoài Ban Chủ nhiệm.",
        ], days=22)
        with at(self.ago(11)):
            for department in (self.specialty, self.technical):
                programs.grant_document_acl(
                    actor=self.u("tb.truyenthong"), document=self.script_document,
                    subject_type=AclSubjectType.DEPARTMENT, department=department, reason="Phối hợp đêm nhạc")
            programs.grant_document_acl(
                actor=self.u("chunhiem"), document=minutes, subject_type=AclSubjectType.USER,
                target_user=self.u("phocn.sukien"), reason="Phụ trách sự kiện")

    # --- Sự kiện ----------------------------------------------------------------------------------
    def _public_show(self, name, start, *, opened, ticket_types, budget, description, capacity, lead="tb.truyenthong"):
        """Đề xuất, duyệt hai cấp, lập sự kiện, mở bán: đúng quy trình của một show công khai."""
        end = start + timedelta(hours=2)
        with at(self.ago(opened + 8)):
            proposal = programs.create_proposal(
                actor=self.u("pb.truyenthong"), department=self.media, title=f"Tổ chức {name}",
                summary=description, scope=ProposalScope.CLUB, estimated_budget=budget, proposed_start_at=start,
                objectives="Tạo sân chơi biểu diễn cho thành viên và giới thiệu CLB với sinh viên.",
                proposed_location=data.VENUE, submit_immediately=True)
        with at(self.ago(opened + 7)):
            programs.review_proposal(actor=self.u("tb.truyenthong"), proposal=proposal,
                                     decision=ProposalReviewDecision.ESCALATE_BCN, feedback="Đã đủ kế hoạch, trình Ban Chủ nhiệm.")
        with at(self.ago(opened + 5)):
            proposal.refresh_from_db()
            programs.review_proposal(actor=self.u("chunhiem"), proposal=proposal,
                                     decision=ProposalReviewDecision.APPROVE, feedback="Đồng ý. Giữ chi phí trong dự toán.")
        with at(self.ago(opened + 4)):
            profile = operations.create_club_event(
                actor=self.u(lead), lead_department=self.media, name=name, location=data.VENUE, starts_at=start,
                ends_at=end, register_deadline=start - timedelta(hours=1), event_scope=ClubEventScope.PUBLIC_SHOW,
                capacity=capacity, budget=budget, description=description, proposal_note=proposal.summary,
                supporting_departments=[
                    (self.specialty, EventDeptRoleType.CO_ORGANIZER, "Tiết mục và luyện tập"),
                    (self.technical, EventDeptRoleType.SUPPORT, "Âm thanh, ánh sáng, soát vé"),
                ])
            proposal.refresh_from_db()
            proposal.linked_event = profile
            proposal.save(update_fields=["linked_event", "updated_at"])
            event = profile.event
            event.cover.save("cover.webp", picture(), save=True)
            kinds = [TicketType.objects.create(event=event, name=n, price=p, quota=q) for n, p, q in ticket_types]
            operations.submit_club_event_for_approval(self.u(lead), profile)
        with at(self.ago(opened)):
            profile = operations.review_club_event(actor=self.u("phocn.sukien"), club_event=profile, approved=True,
                                                   review_note="Đủ điều kiện mở bán vé", auto_publish=True)
            for username, duty in (("tb.truyenthong", EventDuty.MANAGER), ("btc.checkin", EventDuty.CHECKIN),
                                   ("tv16", EventDuty.CHECKIN), ("btc.thanhtoan", EventDuty.PAYMENT)):
                events.assign_event_staff(self.u("phocn.sukien"), profile.event, self.u(username), duty)
        return Event.objects.get(pk=profile.event_id), profile, kinds

    def _buy(self, username, kind, quantity, when, *, paid=True):
        with at(when):
            issued = tickets.book_tickets(self.u(username), kind.pk, quantity)
            ref = issued[0].booking_ref
            if issued[0].status == TicketStatus.PENDING and paid:
                tickets.claim_payment(self.u(username), ref)
        if issued[0].status == TicketStatus.PENDING and paid:
            with at(when + timedelta(minutes=6)):
                tickets.confirm_booking(self.u("btc.thanhtoan"), ref)
        return ref

    def past_show(self):
        """Dựng một đêm nhạc đã kết thúc, có vé, check-in và phản hồi của khách."""
        start = self.ago(5, 19, 30)
        event, profile, (standard, front) = self._public_show(
            data.PAST_SHOW, start, opened=26, budget=3_500_000, capacity=90,
            ticket_types=[("Vé phổ thông", 40_000, 70), ("Vé hàng đầu", 70_000, 20)],
            description="Đêm nhạc chào tân thành viên, với tám tiết mục do ba Ban cùng chuẩn bị.")
        self.past_event, self.past_profile = event, profile
        audience = [g[0] for g in data.GUESTS] + ["tv01", "tv05", "tv07", "tv09", "tv11", "thanhvien", "daban", "tv13"]
        for index, username in enumerate(audience):
            self._buy(username, front if index % 5 == 0 else standard, 1 + index % 3, self.ago(25 - index * 0.9, 20, index))
        for index, ticket in enumerate(Ticket.objects.filter(event=event, status=TicketStatus.CONFIRMED).order_by("pk")):
            if index % 9 == 8:
                continue  # Một phần khách đã mua vé nhưng không tới
            with at(start - timedelta(minutes=35) + timedelta(seconds=50 * index)):
                tickets.check_in(self.u("btc.checkin"), ticket.code, event)
        with at(self.ago(4, 1)):
            events.advance_event_statuses()
        for index, (rating, content) in enumerate(data.FEEDBACK):
            with at(self.ago(4, 9 + index)):
                viewer = self.u(audience[index])
                if Ticket.objects.filter(event=event, user=viewer, status=TicketStatus.CHECKED_IN).exists():
                    submit_feedback(viewer, event, rating, content)

    def main_show(self):
        self.show, self.show_profile, self.show_tickets = self._public_show(
            data.SHOW, self.show_start, opened=9, budget=6_000_000, capacity=110,
            ticket_types=[("Vé phổ thông", 50_000, 80), ("Vé hàng đầu", 90_000, 20), ("Khách mời", 0, 10)],
            description="Đêm nhạc acoustic của ba Ban: hòa tấu guitar, song ca, fingerstyle và phần hát cùng khán giả. "
                        "Cửa mở trước giờ diễn 30 phút.")
        # Các đơn chờ thanh toán dựng sẵn được giữ 24 giờ để còn nguyên trong lúc trình diễn; `main_tickets` trả về mức 15 phút.
        self.show.payment_hold_minutes = 24 * 60
        self.show.save(update_fields=["payment_hold_minutes"])

    def main_tickets(self):
        """Bán vé cho đêm nhạc sắp tới với đủ tình huống: chờ thanh toán, chuyển vé, hủy và hoàn tiền."""
        standard, front, invited = self.show_tickets
        buyers = [("khach02", standard, 2), ("khach03", standard, 1), ("khach04", front, 2), ("khach05", standard, 3),
                  ("khach06", standard, 2), ("khach07", front, 1), ("khach08", standard, 4), ("tv02", standard, 2),
                  ("tv06", standard, 1), ("tv10", front, 2), ("tv12", standard, 2), ("thanhvien", standard, 2)]
        for index, (username, kind, quantity) in enumerate(buyers):
            self._buy(username, kind, quantity, self.ago(8 - index * 0.55))
        for username in ("khach09", "khach10", "khach11"):
            self._buy(username, invited, 1, self.ago(1.4))
        first = Ticket.objects.filter(event=self.show, user__username="thanhvien").order_by("pk")
        with at(self.ago(1.2)):
            offer = tickets.transfer_ticket(self.u("thanhvien"), first[0].pk, "khach12")
        with at(self.ago(1.1)):
            tickets.accept_transfer(self.u("khach12"), offer.pk)
        # Hai khách trả vé đã thanh toán: một lượt đã hoàn xong qua ba người, một lượt đang chờ kiểm tra
        for username, days in (("khach08", 4), ("khach06", 1.5)):
            with at(self.ago(days)):
                paid = Ticket.objects.filter(event=self.show, user__username=username, status=TicketStatus.CONFIRMED).first()
                tickets.cancel_ticket(self.u(username), paid.pk)
        returned = RefundRequest.objects.get(user__username="khach08")
        for days, actor, action, reference in ((3.8, "btc.thanhtoan", "check", ""), (3.5, "phocn.nhansu", "approve", ""),
                                               (3.2, "thuquy", "execute", "DEMO-HOAN-VE")):
            with at(self.ago(days)):
                payments.advance_refund(self.u(actor), returned.pk, action, reference=reference)
        # Ba khách mời thử cổng soát vé trong buổi chạy thử
        with at(self.now - timedelta(minutes=20)):
            for ticket in Ticket.objects.filter(event=self.show, ticket_type=invited):
                tickets.check_in(self.u("btc.checkin"), ticket.code, self.show)
        recent = self.now - timedelta(minutes=15)
        self._buy("khach", standard, 2, recent, paid=False)
        short = self._buy("tv08", standard, 2, recent, paid=False)
        with at(self.now - timedelta(minutes=9)):
            tickets.auto_confirm_transfer(f"CK VE KMG {short}", 50_000, settings.BANK_ACCOUNT, "DEMO-THIEU-TIEN")
            tickets.auto_confirm_transfer("chuyen tien ve dem nhac", 90_000, settings.BANK_ACCOUNT, "DEMO-KHONG-MA")
        with at(self.now - timedelta(minutes=5)):
            waiting = self._buy("tv13", front, 1, self.now - timedelta(minutes=5), paid=False)
            tickets.claim_payment(self.u("tv13"), waiting)
        self.show.payment_hold_minutes = None
        self.show.save(update_fields=["payment_hold_minutes"])

    def other_events(self):
        """Dựng thêm sự kiện khác: lớp học, họp CLB, sự kiện bị hủy và danh sách chờ."""
        # Workshop công khai đã hết chỗ, có danh sách chờ
        with at(self.ago(6)):
            workshop = operations.create_club_event(
                actor=self.u("tb.chuyenmon"), lead_department=self.specialty, name="WORKSHOP FINGERSTYLE CƠ BẢN",
                location="Phòng sinh hoạt CLB", starts_at=self.ahead(4, 18, 30), ends_at=self.ahead(4, 20, 30),
                register_deadline=self.ahead(3, 22), event_scope=ClubEventScope.PUBLIC_SHOW, capacity=12,
                description="Buổi thực hành fingerstyle cho người mới. Mang theo đàn của bạn.")
            Event.objects.filter(pk=workshop.event_id).update(require_id_check=True, max_tickets_per_user=1)
            seats = TicketType.objects.create(event=workshop.event, name="Chỗ thực hành", price=0, quota=12)
            operations.submit_club_event_for_approval(self.u("tb.chuyenmon"), workshop)
            operations.review_club_event(actor=self.u("phocn.sukien"), club_event=workshop, approved=True, auto_publish=True)
        learners = [g[0] for g in data.GUESTS[1:9]] + ["tv05", "tv07", "tv09", "tv13"]
        for index, username in enumerate(learners):
            self._buy(username, seats, 1, self.ago(5 - index * 0.2))
        with at(self.ago(2)):
            for username in ("khach10", "khach11", "tv16"):
                tickets.join_waitlist(self.u(username), seats.pk)

        # Sự kiện toàn CLB cần phản hồi tham gia
        with at(self.ago(4)):
            meeting = operations.create_club_event(
                actor=self.u("tb.truyenthong"), lead_department=self.media, name="HỌP TOÀN CLB TỔNG KẾT KỲ",
                location="Phòng họp A2", starts_at=self.ahead(6, 19), ends_at=self.ahead(6, 21),
                rsvp_freeze_at=self.ahead(5, 12), event_scope=ClubEventScope.CLUB_WIDE,
                description="Tổng kết hoạt động, công bố khen thưởng và kế hoạch kỳ tới.")
            operations.submit_club_event_for_approval(self.u("tb.truyenthong"), meeting)
            operations.review_club_event(actor=self.u("phocn.sukien"), club_event=meeting, approved=True, auto_publish=True)
        with at(self.ago(3)):
            meeting.refresh_from_db()
            for username in ("tb.truyenthong", "tb.kythuat", "nc.chuyenmon", "tv01", "tv02", "tv05", "tv08", "tv11", "daban"):
                operations.respond_event_rsvp(actor=self.u(username), club_event=meeting, attending=True)
            for username, reason in (("tv03", "Có lịch thi cuối kỳ cùng giờ."), ("tv12", "Về quê có việc gia đình.")):
                operations.respond_event_rsvp(actor=self.u(username), club_event=meeting, attending=False, decline_reason=reason)
        with at(self.ago(2)):
            operations.review_rsvp_exemption(
                actor=self.u("phocn.sukien"), exempted=True, note="Đồng ý, lịch thi trùng giờ",
                attendance=EventAttendance.objects.get(club_event=meeting, user__username="tv03"))

        # Hoạt động nội bộ một Ban
        with at(self.ago(3)):
            internal = operations.create_club_event(
                actor=self.u("tb.kythuat"), lead_department=self.technical, name="THỰC HÀNH CÂN CHỈNH ÂM THANH",
                location="Kho thiết bị", starts_at=self.ahead(2, 18), ends_at=self.ahead(2, 20),
                description="Thực hành nối mixer, cân micro và xử lý hú.")
            operations.review_club_event(actor=self.u("tb.kythuat"), club_event=internal, approved=True, auto_publish=True)

        # Chờ duyệt, nháp, bị từ chối và đã hủy
        with at(self.ago(2)):
            spring = operations.create_club_event(
                actor=self.u("tb.truyenthong"), lead_department=self.media, name="ĐÊM NHẠC MÙA XUÂN", location="Sân trường",
                starts_at=self.ahead(45, 19), ends_at=self.ahead(45, 21), event_scope=ClubEventScope.PUBLIC_SHOW,
                capacity=200, budget=9_000_000, description="Đêm nhạc ngoài trời đầu xuân.")
            TicketType.objects.create(event=spring.event, name="Vé phổ thông", price=50_000, quota=200)
            operations.submit_club_event_for_approval(self.u("tb.truyenthong"), spring)
            operations.create_club_event(
                actor=self.u("tb.chuyenmon"), lead_department=self.specialty, name="GIAO LƯU CÁC CLB ÂM NHẠC",
                location="Chưa chốt", starts_at=self.ahead(60, 18), event_scope=ClubEventScope.PUBLIC_SHOW,
                capacity=150, description="Bản nháp, đang liên hệ CLB bạn.")
        with at(self.ago(15)):
            busking = operations.create_club_event(
                actor=self.u("tb.truyenthong"), lead_department=self.media, name="HÁT RONG CUỐI TUẦN", location="Phố đi bộ",
                starts_at=self.ahead(9, 17), ends_at=self.ahead(9, 19), event_scope=ClubEventScope.PUBLIC_SHOW,
                capacity=60, description="Biểu diễn ngoài trời cuối tuần.")
            free = TicketType.objects.create(event=busking.event, name="Đăng ký tham dự", price=0, quota=60)
            operations.submit_club_event_for_approval(self.u("tb.truyenthong"), busking)
            operations.review_club_event(actor=self.u("phocn.sukien"), club_event=busking, approved=True, auto_publish=True)
        self._buy("khach03", free, 2, self.ago(13))
        with at(self.ago(7)):
            events.cancel_event(self.u("phocn.sukien"), Event.objects.get(pk=busking.event_id))

    # --- Công việc, luyện tập ---------------------------------------------------------------------
    def work(self):
        """Tạo công việc ở đủ trạng thái: mới giao, đang làm, xin gia hạn, chờ nghiệm thu, đã xong."""
        show = self.show

        def assign(actor, department, title, people, *, created, due, done=None, **extra):
            with at(self.ago(created)):
                return operations.create_and_assign_task(
                    actor=self.u(actor), department=department, title=title, deadline=due,
                    assignees=self.users(*people), **{"event": show, **extra})

        def submit(task, username, note, *, days, attachment=None):
            with at(self.ago(days)):
                task.refresh_from_db()
                operations.submit_task_deliverable(
                    actor=self.u(username), task=task, submission_note=note, attachment=attachment)

        def review(task, username, decision, feedback, *, days, score=5):
            with at(self.ago(days)):
                task.refresh_from_db()
                operations.finalize_task_review(
                    actor=self.u(username), task=task, decision=decision, quality_score=score, feedback=feedback)

        def progress(task, username, percent, *, days):
            with at(self.ago(days)):
                task.refresh_from_db()
                operations.update_task_progress(
                    actor=self.u(username), task=task, new_status=TaskWorkflowStatus.IN_PROGRESS, progress_percent=percent)

        approved = TaskReviewDecision.APPROVED
        poster = assign("tb.truyenthong", self.media, f"Thiết kế poster {data.SHOW}", ["nc.truyenthong"], created=9,
                        due=self.ahead(-6, 21), priority=TaskPriority.HIGH, category_tag="Ấn phẩm")
        submit(poster, "nc.truyenthong", "Bản poster cuối, đã sửa cỡ chữ theo góp ý.", days=7, attachment=picture())
        review(poster, "tb.truyenthong", approved, "Bố cục rõ, dùng được ngay.", days=6.8)
        setlist = assign("tb.chuyenmon", self.specialty, "Chốt danh sách tiết mục", ["nc.chuyenmon", "pb.chuyenmon"],
                         created=9, due=self.ahead(-5, 21), category_tag="Tiết mục")
        submit(setlist, "nc.chuyenmon", "Bảy tiết mục, tổng thời lượng 95 phút.", days=6)
        review(setlist, "tb.chuyenmon", approved, "Đủ thời lượng, thứ tự hợp lý.", days=5.5, score=4)

        script = assign("tb.truyenthong", self.media, "Viết lời dẫn cho MC", ["daban"], created=6,
                        due=self.show_start - timedelta(hours=4), category_tag="Kịch bản")
        submit(script, "daban", "Lời dẫn cho bảy tiết mục và phần cảm ơn khách mời.", days=0.6,
               attachment=docx("loi-dan.docx", "Lời dẫn MC", [f"{h}  {i}" for h, i, _ in self.program]))
        rig = assign("tb.kythuat", self.technical, "Kiểm tra mixer, micro và dây tín hiệu", ["nc.kythuat", "tv08"],
                     created=5, due=self.show_start - timedelta(hours=3), priority=TaskPriority.URGENT, category_tag="Âm thanh")
        submit(rig, "nc.kythuat", "Đã thử bốn micro, hai DI box. Đã thay một dây jack.", days=0.4)

        overdue = assign("tb.truyenthong", self.media, "Đăng bài truyền thông đợt cuối", ["tv05", "tv07"], created=5,
                         due=self.ago(1, 20), priority=TaskPriority.HIGH, category_tag="Truyền thông")
        progress(overdue, "tv05", 60, days=2)
        assign("tb.kythuat", self.technical, "Lập danh sách thiết bị cần thuê", ["tv09"], created=6,
               due=self.ago(2, 18), category_tag="Hậu cần")
        harmony = assign("tb.chuyenmon", self.specialty, "Thu bản nháp phần bè cho tiết mục kết", ["thanhvien", "tv11"],
                         created=5, due=self.show_start - timedelta(hours=5), category_tag="Tiết mục")
        submit(harmony, "thanhvien", "Bản thu nháp hai bè.", days=2)
        review(harmony, "tb.chuyenmon", TaskReviewDecision.REVISION_REQUESTED, "Bè hai còn vào sớm, thu lại đoạn kết.", days=1.5, score=3)
        lighting = assign("tb.kythuat", self.technical, "Lập sơ đồ ánh sáng sân khấu", ["tv12", "chuyenban"], created=4,
                          due=self.show_start - timedelta(hours=6), category_tag="Ánh sáng")
        progress(lighting, "tv12", 45, days=1)
        with at(self.ago(0.5)):
            operations.request_task_extension(
                actor=self.u("tv12"), task=lighting, requested_deadline=self.show_start - timedelta(hours=2),
                reason="Cần đo lại vị trí đèn sau buổi tổng duyệt.")
        assign("pb.truyenthong", self.media, "Chuẩn bị bàn đón khách và vòng tay", ["tv13", "tv10"], created=1,
               due=self.show_start - timedelta(hours=1), category_tag="Hậu cần")
        assign("tb.chuyenmon", self.specialty, "Luyện đoạn chuyển hợp âm của tiết mục mở màn", ["thanhvien"], created=1,
               due=self.show_start - timedelta(hours=2), category_tag="Luyện tập")
        inventory = assign("tb.kythuat", self.technical, "Kiểm kê thiết bị cuối kỳ", ["tv16", "tv08"], created=3,
                           due=self.ahead(7, 21), event=None, category_tag="Thiết bị")
        progress(inventory, "tv16", 20, days=1)
        recap = assign("tb.truyenthong", self.media, f"Dựng video tổng kết {data.PAST_SHOW}", ["tv06"], created=4.5,
                       due=self.ahead(3, 21), event=self.past_event, category_tag="Quay dựng")
        progress(recap, "tv06", 35, days=1)

    def practice(self):
        """Tạo buổi tập và khóa đào tạo, có xác nhận tham gia và điểm danh."""
        def session(title, starts, *, days, people, note, hours=2, event=None, actor="tb.chuyenmon"):
            with at(self.ago(days)):
                return programs.create_practice_session(
                    actor=self.u(actor), department=self.specialty, title=title, location="Phòng tập 2", starts_at=starts,
                    ends_at=starts + timedelta(hours=hours), repertoire_note=note, club_event=event,
                    lead_coordinator=self.u("nc.chuyenmon"),
                    participants_specs=[(self.u(name), role, None) for name, role in people])

        band = [("nc.chuyenmon", "Guitar chính"), ("thanhvien", "Guitar đệm"), ("tv01", "Giọng chính"),
                ("tv02", "Giọng hai"), ("tv04", "Cajon"), ("tv11", "Hát bè")]
        done = session("Tập hòa tấu mở màn", self.ago(3, 19), days=8, people=band, event=self.show_profile,
                       note="Hòa tấu mở màn, song ca acoustic")
        with at(self.ago(3, 21, 30)):
            for index, row in enumerate(done.participants.select_related("user").order_by("pk")):
                absent = index == 3
                programs.update_practice_participant_status(
                    actor=self.u("tb.chuyenmon"), participant=row,
                    new_status=PracticeResponseStatus.ABSENT if absent else PracticeResponseStatus.ATTENDED,
                    note="Báo trễ" if absent else "")
        rehearsal = session("Tổng duyệt đêm nhạc", self.show_start - timedelta(hours=3), days=4, event=self.show_profile,
                            people=[*band, ("pb.chuyenmon", "Fingerstyle"), ("daban", "MC")],
                            note="Toàn bộ bảy tiết mục theo đúng thứ tự")
        with at(self.ago(2)):
            for row in rehearsal.participants.select_related("user").order_by("pk")[:5]:
                programs.update_practice_participant_status(
                    actor=self.u(row.user.username), participant=row, new_status=PracticeResponseStatus.CONFIRMED)
        session("Tập fingerstyle hằng tuần", self.ahead(5, 19), days=2, note="Bài tập ngón cái độc lập",
                people=[("pb.chuyenmon", "Hướng dẫn"), ("thanhvien", "Học viên"), ("tv14", "Học viên")])

        with at(self.ago(40)):
            course = programs.create_training_course(
                actor=self.u("tb.chuyenmon"), department=self.specialty, title="Nhập môn guitar đệm hát",
                location="Phòng tập 1", starts_at=self.ago(35, 19), ends_at=self.ago(8, 21), instructor=self.u("pb.chuyenmon"),
                capacity=15, description="Tám buổi: tư thế, hợp âm mở, tiết tấu cơ bản.")
            rows = [programs.enroll_in_training(actor=self.u(name), course=course) for name in ("thanhvien", "tv03", "tv14", "tv15")]
        with at(self.ago(8, 21)):
            for index, row in enumerate(rows[:3]):
                programs.update_training_enrollment_status(
                    actor=self.u("tb.chuyenmon"), enrollment=row, new_status=TrainingEnrollmentStatus.COMPLETED,
                    attendance_count=8 - index, completion_note="Đã qua bài kiểm tra cuối khóa")
        with at(self.ago(3)):
            stage = programs.create_training_course(
                actor=self.u("tb.kythuat"), department=self.technical, title="Vận hành âm thanh sân khấu nhỏ",
                location="Kho thiết bị", starts_at=self.ahead(8, 18), ends_at=self.ahead(22, 20), instructor=self.u("nc.kythuat"),
                capacity=10, description="Bốn buổi thực hành trên mixer của CLB.")
            for name in ("tv08", "tv09", "chuyenban"):
                programs.enroll_in_training(actor=self.u(name), course=stage)

    # --- Tuyển thành viên -------------------------------------------------------------------------
    def recruitment_round(self):
        """Tạo đợt tuyển với đơn ở nhiều bước và phiếu chấm casting."""
        with at(self.ago(11)):
            round_ = RecruitmentRound.objects.create(
                name=f"Tuyển thành viên tháng {timezone.localtime(self.now):%m/%Y}", opens_at=self.ago(10),
                closes_at=self.ahead(12, 23, 59), created_by=self.u("phocn.nhansu"),
                description="Nộp hồ sơ, casting theo Ban, kết quả báo trong mục Đơn đăng ký.")
        ban = {code: legacy_department_for(dept) for code, dept in self.departments.items()}

        def apply(username, first, second=None, *, days, strengths, level="BASIC"):
            with at(self.ago(days)):
                return recruitment.submit_application(self.u(username), round_, Application(
                    department=ban[first], second_department=ban.get(second), strengths=strengths, level=level,
                    motivation="Em muốn được sinh hoạt thường xuyên và học hỏi cùng các anh chị trong CLB."))

        def decide(actor, app, status, *, days, **extra):
            with at(self.ago(days)):
                return recruitment.review_application(self.u(actor), app, status, **extra)

        def score(app, *judges, days):
            with at(self.ago(days)):
                rubric = casting.rubric_for(app)
                for username, base in judges:
                    casting.save_score(self.u(username), app,
                                       {row["key"]: min(10, base + index % 2) for index, row in enumerate(rubric)}, "Tự tin, nhịp chắc.")

        interview, reserve = ApplicationStatus.INTERVIEW, ApplicationStatus.RESERVE
        upcoming = apply("ungvien", SPECIALTY, MEDIA, days=8, strengths="Guitar đệm hát hai năm", level="GOOD")
        decide("tb.chuyenmon", upcoming, interview, days=6, interview_at=self.ahead(1, 18, 30), note="Chuẩn bị một bài tự chọn.")
        apply("ungvien02", MEDIA, SPECIALTY, days=2, strengths="Viết nội dung, chụp ảnh")
        incomplete = apply("ungvien03", TECHNICAL, days=5, strengths="Thích âm thanh")
        decide("tb.kythuat", incomplete, ApplicationStatus.NEED_INFO, days=3, note="Hãy ghi rõ thiết bị em đã từng dùng.")
        held = apply("ungvien04", SPECIALTY, days=9, strengths="Hát bè", level="GOOD")
        decide("tb.chuyenmon", held, interview, days=7, interview_at=self.ago(4, 18))
        score(held, ("tb.chuyenmon", 7), ("pb.chuyenmon", 6), days=3.9)
        decide("tb.chuyenmon", held, reserve, days=3, note="Sẽ báo khi có chỗ ở đội hát bè.")
        failed = apply("ungvien05", TECHNICAL, days=9, strengths="Chưa có kinh nghiệm", level="NEW")
        decide("tb.kythuat", failed, ApplicationStatus.REJECTED, days=4, note="Hẹn em ở đợt tuyển sau.")
        withdrawn = apply("ungvien06", MEDIA, days=6, strengths="Thiết kế")
        with at(self.ago(5)):
            recruitment.withdraw_application(self.u("ungvien06"), withdrawn)
        passed = apply("ungvien07", SPECIALTY, days=9, strengths="Piano, cảm âm tốt", level="STAGE")
        decide("tb.chuyenmon", passed, interview, days=7, interview_at=self.ago(4, 19))
        score(passed, ("tb.chuyenmon", 8), ("pb.chuyenmon", 9), days=3.8)
        decide("phocn.nhansu", passed, ApplicationStatus.ACCEPTED, days=2, note="Chào mừng em đến với Ban Chuyên môn.")
        moved = apply("ungvien08", MEDIA, TECHNICAL, days=7, strengths="Quay phim, biết cân đèn")
        decide("tb.truyenthong", moved, SECOND_CHOICE, days=3, note="Phù hợp với Ban Kỹ thuật hơn.")

    # --- Tài chính, đề xuất -----------------------------------------------------------------------
    def finance_ledger(self):
        """Tạo sổ quỹ mẫu: kỳ thu, khoản nộp, miễn nộp, tài trợ, khoản chi và phiếu chờ duyệt."""
        category = {row.code: row for row in FundCategory.objects.all()}

        def entry(kind, code, title, amount, *, days, actor="thuquy", department=None, event=None, outcome=True, reason=""):
            with at(self.ago(days)):
                row = finance.create_financial_transaction(
                    self.u(actor), tx_type=kind, category=category[code], title=title, amount=amount,
                    department=department, club_event=event)
            if outcome is not None:
                with at(self.ago(days - 0.5)):
                    finance.review_financial_transaction(self.u("phocn.nhansu"), row, approve=outcome, rejection_reason=reason)
            return row

        payers = [row[0] for row in data.MEMBERS if row[0].startswith(("tv", "nc", "pb"))]
        with at(self.ago(62)):
            opened = timezone.localdate()
            year = opened.year if opened.month >= 8 else opened.year - 1
            semester = "I" if opened.month >= 8 or opened.month == 1 else "II"
            period = dues.open_period(
                self.u("thuquy"), name=f"Học kỳ {semester} {year}-{year + 1}", standard_amount=100_000,
                due_on=opened + timedelta(days=120))
        # Đủ các tình huống của bảng theo dõi: nộp đủ, nộp một phần, nộp dư, miễn quỹ, chờ duyệt và chưa nộp.
        amounts = {"thanhvien": 60_000, "daban": 200_000}
        payers = ["chunhiem", "tb.truyenthong", "tb.kythuat", *amounts, *payers]
        for index, username in enumerate(payers):
            with at(self.ago(60 - index)):
                contribution = dues.record_payment(
                    self.u("thuquy"), member=self.u(username), period=period, title="Quỹ sinh hoạt học kỳ",
                    amount=amounts.get(username, 100_000))
            if index < len(payers) - 3:
                with at(self.ago(59.5 - index)):
                    finance.review_financial_transaction(
                        self.u("phocn.nhansu"), contribution.ledger_transaction, approve=True)
        with at(self.ago(20)):
            dues.set_exemption(self.u("phocn.nhansu"), period.dues.get(member=self.u("choduyetban")), True, "Vào giữa kỳ, thu từ kỳ sau")
        sold = sum(Ticket.objects.filter(event=self.past_event, status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN])
                   .values_list("price", flat=True))
        entry("INCOME", "THU-TAI-TRO", f"Tài trợ hiện kim cho {data.SHOW}", 3_000_000, days=6, event=self.show_profile)
        entry("INCOME", "THU-VE-CLB", f"Doanh thu vé {data.PAST_SHOW}", sold, days=4, event=self.past_profile)
        entry("EXPENSE", "CHI-SU-KIEN", f"Thuê loa và đèn {data.PAST_SHOW}", 1_450_000, days=5, department=self.technical, event=self.past_profile)
        entry("EXPENSE", "CHI-SU-KIEN", f"In vòng tay, nước uống {data.PAST_SHOW}", 380_000, days=5, department=self.media, event=self.past_profile)
        entry("EXPENSE", "CHI-THIET-BI", "Dây tín hiệu và pin micro", 420_000, days=9, department=self.technical)
        entry("EXPENSE", "CHI-SU-KIEN", f"Đặt cọc âm thanh {data.SHOW}", 1_000_000, days=3, department=self.technical, event=self.show_profile)
        entry("EXPENSE", "CHI-SU-KIEN", "In băng rôn khổ lớn", 900_000, days=3, department=self.media, event=self.show_profile,
              outcome=False, reason="Vượt dự toán. Dùng lại băng rôn cũ.")
        entry("EXPENSE", "CHI-SU-KIEN", f"In poster và vé khách mời {data.SHOW}", 260_000, days=1, department=self.media,
              event=self.show_profile, outcome=None)
        entry("EXPENSE", "CHI-TAP-LUYEN", "Thuê phòng tập buổi tổng duyệt", 350_000, days=0.8, department=self.specialty, outcome=None)

    def proposals(self):
        """Tạo đề xuất mẫu ở các trạng thái khác nhau."""
        def propose(actor, department, title, summary, *, days, scope=ProposalScope.DEPARTMENT, budget=0, kind="OTHER"):
            with at(self.ago(days)):
                return programs.create_proposal(actor=self.u(actor), department=department, title=title, summary=summary, scope=scope,
                                                estimated_budget=budget, proposal_type=kind, submit_immediately=True)

        waiting = propose("nc.kythuat", self.technical, "Mua thêm hai micro không dây", "Hai micro hiện tại hay mất sóng khi hát xa mixer.",
                          days=4, scope=ProposalScope.CLUB, budget=2_400_000, kind="PURCHASE_EQUIPMENT")
        with at(self.ago(3)):
            programs.review_proposal(actor=self.u("tb.kythuat"), proposal=waiting, decision=ProposalReviewDecision.ESCALATE_BCN,
                                     feedback="Cần thiết cho các đêm nhạc tới.")
        propose("thanhvien", self.specialty, "Buổi tập chung mỗi sáng Chủ nhật", "Ghép nhóm mới và nhóm cũ để cùng luyện nhịp.", days=1, kind="TRAINING")
        returned = propose("tv10", self.media, "Bản tin nội bộ hằng tháng", "Tổng hợp hoạt động của ba Ban.", days=9, kind="MEDIA_CAMPAIGN")
        with at(self.ago(8)):
            programs.review_proposal(actor=self.u("tb.truyenthong"), proposal=returned, feedback="Bổ sung người phụ trách từng chuyên mục.",
                                     decision=ProposalReviewDecision.REQUEST_REVISION)

    # --- Cộng đồng, đánh giá, tri thức ------------------------------------------------------------
    def community(self):
        """Tạo bài đăng, bình luận, thông báo, tin nhắn và danh sách nhạc mẫu."""
        with at(self.ago(9)):
            operations.broadcast_announcement(
                actor=self.u("chunhiem"), title=f"Lịch chuẩn bị {data.SHOW}", is_pinned=True,
                content="Tổng duyệt trước giờ diễn ba giờ. Ba Ban có mặt đúng giờ, mặc áo CLB.")
        with at(self.ago(4)):
            operations.broadcast_announcement(
                actor=self.u("tb.kythuat"), title="Lịch trực kho thiết bị", department=self.technical,
                content="Mỗi ca hai người. Ghi sổ khi mượn hoặc trả thiết bị.")
        posts = []
        for username, days, content in data.POSTS:
            with at(self.ago(days, 21)):
                posts.append(social.create_social_post(self.u(username), content=content, visibility=SocialPostVisibility.CLUB))
        with at(self.ago(1.5)):
            for post, fans in zip(posts, (("tv01", "tv05", "tv08", "daban"), ("thanhvien", "tv02"), ("tv14",),
                                          ("nc.chuyenmon", "tv09", "tv16"), ("tv01", "tv03", "tv06", "tv10", "tv13"))):
                for name in fans:
                    social.toggle_social_reaction(self.u(name), post=post, reaction_type=SocialReactionType.LIKE)
            social.add_social_comment(self.u("tv14"), posts[2], content="Mình có một bộ, chiều mai mang lên phòng tập nhé.")
            social.add_social_comment(self.u("thanhvien"), posts[1], content="Vâng, em đã tập lại đoạn kết rồi ạ.")
        with at(self.ago(1.2)):
            room = social.ensure_club_conversation(self.u("chunhiem"))
            social.send_chat_message(self.u("tb.kythuat"), room, plaintext="Tối mai kho mở từ 16:00 để chuyển thiết bị.")
            social.send_chat_message(self.u("tv08"), room, plaintext=f"Em và {self.names['tv09'].split()[-1]} nhận phần loa ạ.")
            direct = social.get_or_create_direct_conversation(self.u("tb.chuyenmon"), self.u("thanhvien"))
            social.send_chat_message(self.u("tb.chuyenmon"), direct, plaintext="Em thu lại bè hai trước buổi tổng duyệt nhé.")

        from aiassist.models import MusicLearningProfile, MusicPracticeLog

        profile = MusicLearningProfile.objects.create(
            user=self.u("thanhvien"), level="BASIC", goal="Đệm hát hoàn chỉnh một bài", daily_minutes=30,
            current_challenges="Chuyển F sang C còn chậm")
        for index, (minutes, topic) in enumerate(((25, "Chuyển C sang G"), (30, "Chuyển F sang C"), (20, "Quạt chả nhịp 4/4"),
                                                  (35, "Đoạn mở màn"), (30, "Chuyển F sang C"))):
            with at(self.ago(5 - index, 21)):
                log = MusicPracticeLog.objects.create(profile=profile, duration_minutes=minutes, focus_topic=topic, self_rating=3 + index % 2)
                # DateField(auto_now_add) lấy ngày của hệ điều hành nên không theo đồng hồ mô phỏng.
                MusicPracticeLog.objects.filter(pk=log.pk).update(practiced_at=timezone.localdate())

    def conduct(self):
        """Một hồ sơ chuyên cần kèm giải trình của thành viên, chờ Ban Chủ nhiệm xem xét."""
        with at(self.ago(3)):
            case = operations.propose_manual_discipline_case(
                actor=self.u("tb.truyenthong"), target_user=self.u("tv07"), department=self.media,
                summary="Vắng hai buổi họp Ban trong tháng, chưa báo lý do",
                evidence_note="Theo danh sách điểm danh hai buổi họp Ban gần nhất.")
        with at(self.ago(2)):
            operations.submit_appeal(
                appellant=self.u("tv07"), target_type=AppealTargetType.DISCIPLINE_CASE, discipline_case=case,
                reason="Hai buổi đó trùng lịch học bù. Em đã nhắn trong nhóm chat nhưng quên gửi đơn xin vắng.")

    def evaluation_cycle(self):
        """Tạo kỳ đánh giá, phiếu đánh giá và vinh danh mẫu."""
        today = timezone.localdate(self.now)
        with at(self.ago(12)):
            cycle = evaluations.create_cycle(
                self.u("chunhiem"), code=f"KY-{today:%Y%m}", name=f"Đánh giá kỳ {today:%m/%Y}", starts_on=today - timedelta(days=120),
                ends_on=today + timedelta(days=10), response_deadline=today + timedelta(days=14))
        rows = [("tb.chuyenmon", "nc.chuyenmon", self.specialty, 5, "EXEMPLARY", True), ("tb.kythuat", "nc.kythuat", self.technical, 4, "STRONG", True),
                ("tb.chuyenmon", "thanhvien", self.specialty, 4, "STRONG", True), ("tb.truyenthong", "tv05", self.media, 3, "MEETS", False)]
        from evaluations.models import EvaluationCriterion

        for actor, member, department, level, overall, confirmed in rows:
            with at(self.ago(3)):
                sheet = evaluations.create_or_update_evaluation_draft(
                    self.u(actor), cycle=cycle, member=self.u(member), department=department, overall_rating=overall,
                    criteria={code: level for code in EvaluationCriterion.values}, strengths="Chủ động, đúng hẹn, hỗ trợ người mới.",
                    growth_areas="Cập nhật tiến độ thường xuyên hơn.", development_plan="Nhận điều phối một buổi tập trong kỳ tới.")
            if confirmed:
                with at(self.ago(2)):
                    evaluations.finalize_evaluation(self.u(actor), sheet)
        with at(self.ago(2)):
            star = evaluations.nominate_recognition(
                self.u("tb.chuyenmon"), recipient=self.u("nc.chuyenmon"), title="Người giữ nhịp của kỳ", department=self.specialty,
                cycle=cycle, is_public=True, citation="Điều phối bảy tiết mục và hướng dẫn hai nhóm mới.")
            evaluations.nominate_recognition(
                self.u("tb.kythuat"), recipient=self.u("tv08"), title="Hậu cần bền bỉ", department=self.technical, cycle=cycle,
                citation="Có mặt ở mọi buổi chuyển thiết bị.")
        with at(self.ago(1)):
            # Lời khen này là dữ liệu mẫu, nên trang công khai của bản dùng tên thật không trưng ra.
            evaluations.verify_recognition(self.u("chunhiem"), star, approve=True, is_public=not self.cast)

    def knowledge(self):
        call_command("seed_ai_knowledge", verbosity=0)
        call_command("seed_music_coach", apply=True, verbosity=0)

    def summary(self) -> dict:
        """Tóm tắt số liệu đã dựng để in ra sau khi chạy."""
        from operations.models import ClubTask
        from organization.models import ClubMembership, ClubMembershipStatus

        return {
            "show": timezone.localtime(self.show_start).strftime("%H:%M %d/%m/%Y"),
            "departments": Department.objects.filter(is_active=True).count(),
            "active_members": ClubMembership.objects.filter(status=ClubMembershipStatus.ACTIVE).count(),
            "events": Event.objects.count(),
            "tickets": Ticket.objects.filter(event=self.show).count(),
            "tasks": ClubTask.objects.count(),
            "present": EventAttendance.objects.exclude(checkin_status=CheckinStatus.NOT_YET).count(),
        }
