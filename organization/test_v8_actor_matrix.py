"""Ma trận quyền thật: 21 vai trò mở thẳng từng địa chỉ và thử từng thao tác ghi trên bộ dữ liệu trình diễn.

Kết quả mong đợi nằm trong `datasets/actor_routes.csv` và `datasets/actor_actions.csv`, đã đối chiếu từng ô với quy tắc
phân quyền. Với thao tác ghi, bài này so cơ sở dữ liệu trước và sau, nên màn hình báo thành công sai cũng bị phát hiện.

Ký hiệu: OK mở được · LÀM ĐƯỢC dữ liệu đã đổi · LOGIN phải đăng nhập · 403 không có quyền · 404 không tồn tại với người này
· CHUYỂN đưa sang trang khác · BÁO LỖI ở lại trang và nêu lý do.

Ghi bảng thực tế ra tệp:  KMG_ACTOR_MATRIX=thu_muc python manage.py test organization.test_v8_actor_matrix
"""
import csv
import io
import os
import tempfile
from datetime import timedelta
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import transaction
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from accounts.models import AccountStatus, Role, User
from accounts.services import set_account_lock_state
from aiassist.models import ClubKnowledge
from core.showcase import data
from core.showcase.clock import at
from evaluations.models import MemberEvaluation, MemberRecognition
from events.models import Event, EventStaff, TicketType
from feedback.models import Feedback
from finance.models import FinancialTransaction, FundCategory, FundDue, FundPeriod
from operations.models import Appeal, ClubAnnouncement, ClubEventProfile, ClubTask, DisciplineCase, TaskSubmission
from operations.services import open_event_file, propose_event
from organization.models import (
    Appointment,
    ClubMembership,
    Department,
    DepartmentTransferRequest,
    PermissionGrant,
    UserSkill,
)
from organization.services import close_expired_appointments, suspend_club_member
from programs.models import ConfidentialDocument, DepartmentProposal, PracticeSession, TrainingCourse, TrainingEnrollment
from recruitment.models import Application, RecruitmentRound
from registrations import payments
from registrations import services as tickets
from registrations.models import PaymentRecord, RefundRequest, Ticket, TicketStatus
from social.models import ChatMessage, Conversation, SocialPost

DATASETS = Path(__file__).parent / "datasets"
# Tên cột là vai trò nghiệp vụ, giá trị là tài khoản trong bộ trình diễn.
ACTORS = {
    "Khách chưa đăng nhập": None, "Khách chưa xác minh": "chuaxacminh", "Khách": "khach", "Ứng viên": "ungvien",
    "Thành viên": "thanhvien", "Kiêm nhiệm ba Ban": "daban", "Nòng cốt": "nc.kythuat", "Phó ban": "pb.kythuat",
    "Trưởng ban": "tb.kythuat", "Trưởng BTC đêm nhạc": "tb.truyenthong", "Phó CN nhân sự": "phocn.nhansu",
    "Phó CN sự kiện": "phocn.sukien", "Chủ nhiệm": "chunhiem", "Cố vấn": "covan", "Thủ quỹ": "thuquy",
    "Nhân sự check-in": "btc.checkin", "Nhân sự thanh toán": "btc.thanhtoan", "Quản trị viên": "quantri",
    "Đang bị đình chỉ": "tv16", "Phó ban hết nhiệm kỳ": "pb.chuyenmon", "Tài khoản bị khoá": "tv15",
}


def when(days, hour=18):
    return (timezone.localtime() + timedelta(days=days)).replace(hour=hour, minute=0).strftime("%Y-%m-%dT%H:%M")


@override_settings(AI_PROVIDER="mock", AI_API_KEY="")
class ActorMatrixTests(TestCase):
    maxDiff = None

    @classmethod
    def setUpTestData(cls):
        with tempfile.TemporaryDirectory() as folder:
            call_command("seed_showcase", accounts_file=str(Path(folder) / "accounts.txt"), stdout=io.StringIO())

        def user(name):
            return User.objects.get(username=name)

        User.objects.create_user(username="chuaxacminh", password="x", email="chuaxacminh@x.vn", role=Role.GUEST,
                                 account_status=AccountStatus.UNVERIFIED)
        suspend_club_member(user("chunhiem"), user("tv16"), "Kiểm thử đình chỉ")
        set_account_lock_state(actor=user("quantri"), target=user("tv15"), locked=True, reason="Kiểm thử")
        Appointment.objects.filter(user__username="pb.chuyenmon", is_active=True).update(
            started_at=timezone.now() - timedelta(days=400), ends_at=timezone.now() - timedelta(days=1))
        close_expired_appointments()

        show = Event.objects.get(name=data.SHOW)
        paid = Ticket.objects.filter(event=show, status=TicketStatus.CONFIRMED)
        with at(timezone.now() - timedelta(days=2)):  # Chỉ hủy được vé trước giờ diễn 24 giờ
            returned = tickets.cancel_ticket(user("khach02"), paid.filter(user__username="khach02").first().pk)
            checked = RefundRequest.objects.get(ticket=returned)
            payments.advance_refund(user("btc.thanhtoan"), checked.pk, "check")
        technical = Department.objects.get(code=data.TECHNICAL)
        files = []
        for name in ("Đêm guitar", "Buổi thử âm"):
            start = timezone.now() + timedelta(days=20)
            event = Event.objects.create(name=name, location="Phòng A", capacity=20, starts_at=start,
                                         register_deadline=start - timedelta(days=1), created_by=user("tb.kythuat"))
            TicketType.objects.create(event=event, name="Vé mời", price=0, quota=20)
            files.append(open_event_file(user("tb.kythuat"), event, technical))
        propose_event(user("tb.kythuat"), files[1].event)
        vice = Appointment.objects.get(user__username="phocn.sukien", is_active=True)
        cls.ids = {
            "draft": files[0].event_id, "draft_file": files[0].pk, "plan_file": files[1].pk,
            "show": show.pk, "past": Event.objects.get(name=data.PAST_SHOW).pk, "technical": technical.pk,
            "specialty": Department.objects.get(code=data.SPECIALTY).pk,
            "standard": TicketType.objects.get(event=show, name="Vé phổ thông").pk,
            "voucher": FinancialTransaction.objects.filter(status="PENDING_APPROVAL").last().pk,
            "period": FundPeriod.objects.get().pk, "due": FundDue.objects.get(member__username="chuyenban").pk,
            "category": FundCategory.objects.get(code="CHI-SU-KIEN").pk,
            "task": ClubTask.objects.filter(department=technical, workflow_status="ASSIGNED").first().pk,
            "submitted": ClubTask.objects.get(department=technical, workflow_status="SUBMITTED").pk,
            "application": Application.objects.get(user__username="ungvien").pk,
            "technical_application": Application.objects.get(user__username="ungvien08").pk,
            "member": user("tv08").pk, "other": user("tv09").pk, "vice": vice.pk,
            "secret": ConfidentialDocument.objects.exclude(classification="PUBLIC").order_by("-pk").first().pk,
            "ticket": paid.filter(user__username="khach03").first().pk,
            "door": paid.filter(user__username="khach04").first().code,
            "booking": Ticket.objects.filter(event=show, user__username="tv13", status=TicketStatus.PENDING).first().booking_ref,
            "refund": RefundRequest.objects.get(status="REQUESTED").pk, "checked_refund": checked.pk,
            "transfer": DepartmentTransferRequest.objects.get(status="RELEASED").pk,
            "skill": UserSkill.objects.get(user__username="tv08").pk,
            "medal": MemberRecognition.objects.get(status="PROPOSED").pk,
            "case": DisciplineCase.objects.get().pk, "appeal": Appeal.objects.get().pk,
            "post": SocialPost.objects.filter(author__username="tv03").first().pk,
            "course": TrainingCourse.objects.get(title__startswith="Vận hành âm thanh").pk,
            "room": Conversation.objects.get(department=technical).pk,
        }

    def call(self, user, method, path, payload=None):
        client = Client()
        if user:
            client.force_login(user)
        if payload and isinstance(payload.get("file"), bytes):
            payload = {**payload, "file": SimpleUploadedFile("so-do.pdf", payload["file"], "application/pdf")}
        response = client.get(path) if method == "GET" else client.post(path, payload or {})
        if response.status_code in (301, 302):
            return "LOGIN" if "/dangnhap/" in response.url else "CHUYỂN"
        return "OK" if response.status_code == 200 else str(response.status_code)

    def users(self):
        return {name: User.objects.get(username=username) if username else None for name, username in ACTORS.items()}

    def fill(self, value):
        return value.format(**self.ids) if isinstance(value, str) else value

    def compare(self, name, header, table):
        if folder := os.environ.get("KMG_ACTOR_MATRIX"):
            with (Path(folder) / name).open("w", encoding="utf-8-sig", newline="") as file:
                csv.writer(file, lineterminator="\n").writerows([header, *table])
        with (DATASETS / name).open(encoding="utf-8-sig", newline="") as file:
            expected = list(csv.reader(file))
        self.assertEqual(expected[0], header)
        self.assertEqual([row[1] for row in expected[1:]], [row[1] for row in table])
        wrong = [f"{want[1]} · {header[i]}: cần {want[i]}, nhận {got[i]}"
                 for want, got in zip(expected[1:], table, strict=True) for i in range(len(header)) if want[i] != got[i]]
        self.assertFalse(wrong, "\n".join(wrong[:60]))

    def test_every_actor_opens_only_the_allowed_pages(self):
        table = []
        for area, title, path in ROUTES:
            row = [area, title, path]
            for user in self.users().values():
                with transaction.atomic():
                    row.append(self.call(user, "GET", self.fill(path)))
                    transaction.set_rollback(True)
            table.append(row)
        self.compare("actor_routes.csv", ["Nhóm", "Chức năng", "Địa chỉ", *ACTORS], table)

    def test_every_actor_changes_only_the_allowed_data(self):
        table = []
        for area, title, path, payload, state in ACTIONS:
            row = [area, title, path]
            for user in self.users().values():
                body = {key: self.fill(value) for key, value in payload.items()}
                with transaction.atomic():
                    before = state(self.ids)
                    answer = self.call(user, "POST", self.fill(path), body)
                    changed = state(self.ids) != before
                    transaction.set_rollback(True)
                row.append("LÀM ĐƯỢC" if changed else "BÁO LỖI" if answer in ("OK", "CHUYỂN") else answer)
            table.append(row)
        self.compare("actor_actions.csv", ["Nhóm", "Thao tác", "Địa chỉ", *ACTORS], table)


def count(model):
    return lambda ids: model.objects.count()


def value(model, key, field):
    return lambda ids: model.objects.filter(pk=ids[key]).values_list(field, flat=True).first()


PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
ACTIONS = [
    ("Vé và tiền", "Đặt một vé có phí", "/ve/dangky/{show}/", {"ticket_type": "{standard}", "quantity": "1"}, count(Ticket)),
    ("Vé và tiền", "Hủy vé của người khác", "/ve/{ticket}/huy/", {}, value(Ticket, "ticket", "status")),
    ("Vé và tiền", "Xác nhận thanh toán đơn đêm nhạc", "/ve/thanhtoan/nhom/{booking}/xacnhan/", {},
     lambda ids: Ticket.objects.filter(booking_ref=ids["booking"], status=TicketStatus.CONFIRMED).count()),
    ("Vé và tiền", "Nhập khoản tiền từ sao kê", "/ve/thanhtoan/ghinhan/",
     {"external_id": "SAOKE-01", "paid_at": "2026-01-02T10:00", "amount": "50000", "content": "Khong ro noi dung"}, count(PaymentRecord)),
    ("Vé và tiền", "Kiểm tra yêu cầu hoàn tiền", "/ve/hoantien/{refund}/", {"action": "check"}, value(RefundRequest, "refund", "status")),
    ("Vé và tiền", "Duyệt yêu cầu hoàn tiền", "/ve/hoantien/{checked_refund}/", {"action": "approve"},
     value(RefundRequest, "checked_refund", "status")),
    ("Vé và tiền", "Lập phiếu chi của CLB", "/workspace/tai-chinh/",
     {"action": "create_transaction", "tx_type": "EXPENSE", "category_id": "{category}", "title": "Mua dây đàn", "amount": "50000"},
     count(FinancialTransaction)),
    ("Vé và tiền", "Đề xuất chi cho Ban Kỹ thuật", "/workspace/tai-chinh/",
     {"action": "create_transaction", "tx_type": "EXPENSE", "category_id": "{category}", "title": "Mua dây đàn", "amount": "50000",
      "department_id": "{technical}"}, count(FinancialTransaction)),
    ("Vé và tiền", "Duyệt phiếu chi", "/workspace/tai-chinh/phieu/{voucher}/", {"action": "approve"},
     value(FinancialTransaction, "voucher", "status")),
    ("Vé và tiền", "Mở kỳ quỹ thành viên", "/workspace/tai-chinh/ky-quy/", {"name": "Kỳ thử", "standard_amount": "50000"},
     count(FundPeriod)),
    ("Vé và tiền", "Ghi nhận tiền nộp quỹ", "/workspace/tai-chinh/ky-quy/thanh-vien/{due}/", {"action": "pay", "amount": "50000"},
     count(FinancialTransaction)),
    ("Vé và tiền", "Miễn quỹ cho thành viên", "/workspace/tai-chinh/ky-quy/thanh-vien/{due}/",
     {"action": "exempt", "reason": "Thu vào quý sau"}, value(FundDue, "due", "is_exempt")),
    ("Sự kiện", "Tạo sự kiện", "/sukien/tao/",
     {"name": "Đêm thử", "category": "MUSIC", "description": "Thử", "location": "Phòng A", "starts_at": when(20), "ends_at": when(20, 20),
      "register_deadline": when(19), "capacity": "20", "budget": "0", "max_tickets_per_user": "4"}, count(Event)),
    ("Sự kiện", "Gửi duyệt sự kiện Ban Kỹ thuật tự lập", "/sukien/{draft}/gui-duyet/", {},
     value(ClubEventProfile, "draft_file", "approval_status")),
    ("Sự kiện", "Mở đăng ký sự kiện chưa được duyệt", "/sukien/{draft}/trangthai/", {"status": "OPEN"}, value(Event, "draft", "status")),
    ("Sự kiện", "Duyệt sự kiện Ban gửi lên", "/workspace/su-kien/{plan_file}/", {"action": "review_event", "decision": "approve"},
     value(ClubEventProfile, "plan_file", "approval_status")),
    ("Sự kiện", "Hủy đêm nhạc", "/sukien/{show}/trangthai/", {"status": "CANCELLED"}, value(Event, "show", "status")),
    ("Sự kiện", "Sửa số lượng vé", "/loaive/{standard}/sua/", {"name": "Vé phổ thông", "price": "50000", "quota": "79"},
     value(TicketType, "standard", "quota")),
    ("Sự kiện", "Phân công nhân sự soát vé", "/sukien/{show}/phancong/", {"user": "{other}", "duty": "CHECKIN"}, count(EventStaff)),
    ("Sự kiện", "Soát một vé tại cửa", "/ve/checkin/{show}/", {"code": "{door}"},
     lambda ids: Ticket.objects.get(code=ids["door"]).status),
    ("Sự kiện", "Gửi đánh giá đêm nhạc đã qua", "/phanhoi/gui/{past}/", {"rating": "5", "content": "Rất vui"}, count(Feedback)),
    ("Công việc", "Giao việc trong Ban Kỹ thuật", "/workspace/cong-viec/",
     {"action": "create_task", "department_id": "{technical}", "title": "Kiểm tra loa", "deadline": when(3), "assignee_ids": "{member}"},
     count(ClubTask)),
    ("Công việc", "Nộp bài cho việc của người khác", "/workspace/cong-viec/{task}/",
     {"action": "submit_deliverable", "submission_note": "Đã xong"}, count(TaskSubmission)),
    ("Công việc", "Nghiệm thu bài nộp Ban Kỹ thuật", "/workspace/cong-viec/{submitted}/",
     {"action": "finalize_review", "decision": "APPROVED", "quality_score": "5", "feedback": "Đạt"},
     value(ClubTask, "submitted", "workflow_status")),
    ("Công việc", "Gửi đề xuất tới Ban Kỹ thuật", "/workspace/de-xuat/",
     {"action": "create_proposal", "department_id": "{technical}", "title": "Thay dây tín hiệu", "summary": "Dây cũ hay chập chờn",
      "proposal_type": "OTHER", "submit_immediately": "1"}, count(DepartmentProposal)),
    ("Nhân sự", "Xếp lịch casting cho đơn Ban Kỹ thuật", "/tuyen-thanh-vien/duyet/{technical_application}/",
     {"status": "INTERVIEW", "interview_at": when(2), "note": "Mang theo bài"}, value(Application, "technical_application", "status")),
    ("Nhân sự", "Tạo đợt tuyển", "/tuyen-thanh-vien/dot/tao/",
     {"name": "Đợt thử", "opens_at": when(30), "closes_at": when(40)}, count(RecruitmentRound)),
    ("Nhân sự", "Bổ nhiệm Phó ban Kỹ thuật", "/workspace/ban/ky-thuat/bo-nhiem-pho-ban/", {"user_id": "{member}"}, count(Appointment)),
    ("Nhân sự", "Duyệt chuyển Ban", "/workspace/chuyen-ban/",
     {"transfer_id": "{transfer}", "expected": "RELEASED", "decision": "approve"}, value(DepartmentTransferRequest, "transfer", "status")),
    ("Nhân sự", "Đình chỉ một thành viên", "/workspace/quan-tri/",
     {"action": "change_standing", "user_id": "{member}", "kind": "DISCIPLINE", "reason": "Thử", "until": when(30)[:10]},
     lambda ids: ClubMembership.objects.get(user=ids["member"]).status),
    ("Nhân sự", "Giao gói quyền cho Phó chủ nhiệm", "/workspace/quan-tri/",
     {"action": "grant_portfolio", "appointment_id": "{vice}", "bundle_code": "FINANCE_EXPORT", "reason": "Thử"}, count(PermissionGrant)),
    ("Nhân sự", "Xác minh kỹ năng trong Ban Kỹ thuật", "/workspace/ban/ky-thuat/xac-minh-skill/{skill}/", {"decision": "approve"},
     value(UserSkill, "skill", "verification_status")),
    ("Nhân sự", "Soạn phiếu đánh giá trong Ban Kỹ thuật", "/workspace/danh-gia/soan-moi/", {"target": "{member}:{technical}"},
     count(MemberEvaluation)),
    ("Nhân sự", "Duyệt đề cử vinh danh Ban Kỹ thuật", "/workspace/danh-gia/",
     {"action": "verify_recognition", "recognition_id": "{medal}", "decision": "approve"}, value(MemberRecognition, "medal", "status")),
    ("Nhân sự", "Kết luận hồ sơ kỷ luật", "/workspace/ky-luat/",
     {"action": "resolve_case", "case_id": "{case}", "new_status": "WARNING_ISSUED", "resolution_note": "Nhắc nhở"},
     value(DisciplineCase, "case", "status")),
    ("Nhân sự", "Phân xử giải trình", "/workspace/ky-luat/",
     {"action": "adjudicate_appeal", "appeal_id": "{appeal}", "decision_status": "OVERTURNED", "decision_note": "Có lý do chính đáng"},
     value(Appeal, "appeal", "status")),
    ("Nội dung", "Đăng thông báo toàn CLB", "/workspace/quan-tri/",
     {"action": "broadcast_announcement", "title": "Nhắc lịch", "content": "Có mặt đúng giờ"}, count(ClubAnnouncement)),
    ("Nội dung", "Đăng bài lên bảng tin", "/workspace/mang-xa-hoi/", {"action": "create_post", "content": "Chào cả nhà", "visibility": "CLUB"},
     count(SocialPost)),
    ("Nội dung", "Ẩn bài của người khác", "/workspace/mang-xa-hoi/",
     {"action": "moderate_post", "post_id": "{post}", "mod_action": "HIDE", "note": "Thử"}, value(SocialPost, "post", "moderation_status")),
    ("Nội dung", "Nhắn vào kênh Ban Kỹ thuật", "/workspace/tin-nhan/{room}/", {"action": "send_message", "plaintext": "Chào mọi người"},
     count(ChatMessage)),
    ("Nội dung", "Đưa tài liệu lên kho Ban Kỹ thuật", "/workspace/tai-lieu/",
     {"action": "create_document", "department_id": "{technical}", "title": "Sơ đồ dây", "classification": "DEPT_INTERNAL", "file": PDF},
     count(ConfidentialDocument)),
    ("Nội dung", "Mở buổi tập Ban Chuyên môn", "/workspace/dao-tao/",
     {"action": "create_practice", "department_id": "{specialty}", "title": "Tập thử", "location": "Phòng tập 1",
      "starts_at": when(5), "ends_at": when(5, 20)}, count(PracticeSession)),
    ("Nội dung", "Ghi danh khóa học Ban Kỹ thuật", "/workspace/dao-tao/", {"action": "enroll_course", "course_id": "{course}"},
     count(TrainingEnrollment)),
    ("Quản trị", "Đổi vai trò hệ thống", "/taikhoan/quanly/{member}/role/", {"role": "LEAD"}, value(User, "member", "role")),
    ("Quản trị", "Khoá tài khoản", "/taikhoan/quanly/{member}/khoa/", {"reason": "Thử"}, value(User, "member", "is_locked")),
    ("Quản trị", "Thành lập Ban mới", "/congviec/ban/tao/", {"name": "Ban Thử", "icon": "bi-people"}, count(Department)),
    ("Quản trị", "Đổi tên Ban Kỹ thuật", "/congviec/ban/ky-thuat/sua/", {"name": "Ban Kỹ thuật sân khấu", "icon": "bi-sliders"},
     value(Department, "technical", "name")),
    ("Quản trị", "Thêm tri thức cho AI", "/troly/huan-luyen/",
     {"action": "add_kb", "title": "Thử", "content": "Nội dung thử", "category": "GENERAL", "visibility": "INTERNAL"}, count(ClubKnowledge)),
]
ROUTES = [
    ("Công khai", "Trang chủ", "/"),
    ("Công khai", "Danh sách sự kiện", "/sukien/"),
    ("Công khai", "Chi tiết đêm nhạc", "/sukien/{show}/"),
    ("Công khai", "Tuyển thành viên", "/tuyen-thanh-vien/"),
    ("Công khai", "KMG AI", "/troly/"),
    ("Công khai", "Phòng luyện đàn", "/troly/luyen-dan/"),
    ("Cá nhân", "Tổng quan", "/tong-quan/"),
    ("Cá nhân", "Vé của tôi", "/ve/cua-toi/"),
    ("Cá nhân", "Hồ sơ", "/taikhoan/hoso/"),
    ("Cá nhân", "Thiết bị đăng nhập", "/taikhoan/thietbi/"),
    ("Cá nhân", "Thông báo", "/thongbao/"),
    ("Cá nhân", "Đơn ứng tuyển của tôi", "/tuyen-thanh-vien/don-cua-toi/"),
    ("Nội bộ CLB", "Câu lạc bộ của tôi", "/workspace/"),
    ("Nội bộ CLB", "Trang Ban Kỹ thuật", "/workspace/ban/ky-thuat/"),
    ("Nội bộ CLB", "Việc của tôi", "/congviec/viec-cua-toi/"),
    ("Nội bộ CLB", "Việc của Ban", "/workspace/cong-viec/"),
    ("Nội bộ CLB", "Một việc của Ban Kỹ thuật", "/workspace/cong-viec/{task}/"),
    ("Nội bộ CLB", "Lịch tập và đào tạo", "/workspace/dao-tao/"),
    ("Nội bộ CLB", "Kho tài liệu", "/workspace/tai-lieu/"),
    ("Nội bộ CLB", "Tài liệu hạn chế", "/workspace/tai-lieu/{secret}/"),
    ("Nội bộ CLB", "Bảng tin", "/workspace/mang-xa-hoi/"),
    ("Nội bộ CLB", "Tin nhắn", "/workspace/tin-nhan/"),
    ("Nội bộ CLB", "Đánh giá và vinh danh", "/workspace/danh-gia/"),
    ("Nội bộ CLB", "Kỷ luật và giải trình", "/workspace/ky-luat/"),
    ("Nội bộ CLB", "Đề nghị chuyển Ban", "/workspace/chuyen-ban/"),
    ("Nội bộ CLB", "Đề xuất", "/workspace/de-xuat/"),
    ("Sự kiện", "Tạo sự kiện", "/sukien/tao/"),
    ("Sự kiện", "Sửa đêm nhạc", "/sukien/{show}/sua/"),
    ("Sự kiện", "Check-in đêm nhạc", "/ve/checkin/{show}/"),
    ("Sự kiện", "Danh sách khách mua vé", "/ve/thamgia/{show}/"),
    ("Sự kiện", "Ngân sách đêm nhạc", "/congviec/sukien/{show}/ngansach/"),
    ("Sự kiện", "Thống kê sự kiện", "/thongke/"),
    ("Vé và tiền", "Đối soát thanh toán", "/ve/thanhtoan/"),
    ("Vé và tiền", "Hoàn tiền", "/ve/hoantien/"),
    ("Vé và tiền", "In vé của người khác", "/ve/{ticket}/in/"),
    ("Vé và tiền", "Quỹ CLB", "/workspace/tai-chinh/"),
    ("Vé và tiền", "Một phiếu chờ duyệt", "/workspace/tai-chinh/phieu/{voucher}/"),
    ("Vé và tiền", "Xuất sổ cái", "/workspace/tai-chinh/so-cai.csv"),
    ("Vé và tiền", "Danh sách kỳ quỹ", "/workspace/tai-chinh/ky-quy/"),
    ("Vé và tiền", "Bảng theo dõi thu quỹ", "/workspace/tai-chinh/ky-quy/{period}/"),
    ("Vé và tiền", "Quỹ của một thành viên khác", "/workspace/tai-chinh/ky-quy/thanh-vien/{due}/"),
    ("Vé và tiền", "Xuất bảng theo dõi thu quỹ", "/workspace/tai-chinh/ky-quy/{period}/theo-doi.csv"),
    ("Điều hành", "Trung tâm phê duyệt", "/workspace/cho-duyet/"),
    ("Điều hành", "Danh sách đơn ứng tuyển", "/tuyen-thanh-vien/duyet/"),
    ("Điều hành", "Một đơn ứng tuyển", "/tuyen-thanh-vien/duyet/{application}/"),
    ("Điều hành", "Tạo đợt tuyển", "/tuyen-thanh-vien/dot/tao/"),
    ("Điều hành", "Lịch sử của một thành viên", "/workspace/thanh-vien/{member}/lich-su/"),
    ("Điều hành", "Quản trị tổ chức", "/workspace/quan-tri/"),
    ("Điều hành", "Giám sát CLB", "/workspace/giam-sat/"),
    ("Điều hành", "Phân tích vận hành", "/workspace/phan-tich/"),
    ("Quản trị", "Tài khoản và vai trò", "/taikhoan/quanly/"),
    ("Quản trị", "Nhật ký thao tác", "/taikhoan/nhatky/"),
    ("Quản trị", "AI Studio", "/troly/huan-luyen/"),
    ("Quản trị", "Nghiên cứu Music Coach", "/troly/huan-luyen/music-coach/demo/"),
    ("Quản trị", "Django Admin", "/admin/"),
]
