"""Menu, nút Tạo nhanh và thanh dưới trên điện thoại, khai báo tại một nơi.

Một mục chỉ xuất hiện khi trang đích mở được với chính người đó; `pages/test_v8_navigation.py`
mở từng mục theo từng vai trò để giữ đúng điều này. Ẩn mục trong menu không thay cho kiểm tra
quyền ở view.
"""
from dataclasses import dataclass, field

from django.urls import reverse

from accounts.models import Role
from evaluations.analytics import can_view_club_analytics
from organization.permissions import PermissionEngine


@dataclass(frozen=True)
class Link:
    label: str
    route: str
    keywords: str = ""
    suffix: str = ""
    current: bool = False

    @property
    def url(self) -> str:
        return reverse(self.route) + self.suffix


@dataclass(frozen=True)
class Section:
    key: str
    label: str
    icon: str
    links: list[Link] = field(default_factory=list)
    open: bool = False


class Access:
    """Các câu hỏi về quyền mà menu cần, dùng chung dữ liệu quyền đã nạp trong request."""

    def __init__(self, user, *, club_access, assigns=False, reviews=False, payments=False, studio=False, research=False, preloaded=None):
        self.user, self.club, self.assigns, self.reviews, self.payments = user, club_access, assigns, reviews, payments
        self.studio, self.research = studio, research
        self.preloaded = preloaded or PermissionEngine.preload_actor_permissions(user)
        self.actor = PermissionEngine.summarize_actor_context(user, _preloaded=self.preloaded)
        self.departments = list({d.pk: d for d in (
            [m.department for m in self.preloaded["department_memberships"]]
            + [a.department for a in self.preloaded["appointments"] if a.department_id]
            + [g.department for g in self.preloaded["grants"] if g.department_id])}.values())

    def can(self, code) -> bool:
        return PermissionEngine.authorize(self.user, code, _preloaded=self.preloaded)

    def in_department(self, *codes) -> bool:
        return any(PermissionEngine.authorize(self.user, code, department=d, _preloaded=self.preloaded)
                   for code in codes for d in self.departments)

    @property
    def creates_events(self) -> bool:
        """Cùng điều kiện với `events.access.can_create_events`, đọc trên quyền đã nạp sẵn."""
        return (self.user.is_admin_role or self.can("club.event.approve")
                or (self.user.role == Role.LEAD and self.user.is_lead)
                or self.in_department("dept.event.manage_internal"))

    @property
    def only_advises(self) -> bool:
        return (self.actor["is_advisor"] and not self.actor["departments"]
                and not self.actor["can_access_club_governance"])


def sections(access: Access, view_name: str = "") -> list[Section]:
    user, club = access.user, access.club
    btc = user.is_staff_btc
    works = user.is_club_member and not access.only_advises
    groups = [
        ("overview", "Tổng quan", "home", [(True, "Tổng quan", "pages:dashboard", "trang chủ, dashboard")]),
        ("calendar", "Lịch", "calendar", [(True, "Lịch", "events:calendar", "lịch tập, ca trực, casting, hạn việc")]),
        ("work", "Công việc", "clipboard-list", [
            (works, "Việc của tôi", "organizing:my_tasks", "task, nhiệm vụ, nhận việc, deadline"),
            (club and works, "Việc của Ban", "operations:task_list", "task, nhiệm vụ, nộp bài, nghiệm thu"),
            (works and access.assigns, "Giao việc sự kiện", "organizing:assign", "giao việc, phân công"),
        ]),
        ("events", "Sự kiện", "ticket", [
            (True, "Sự kiện và vé", "events:list", "vé, đặt vé, mua vé, show, concert"),
            (True, "Vé của tôi", "registrations:my_tickets", "ticket, đơn vé, mã QR"),
            (club and access.can("club.event.view_internal"), "Sự kiện nội bộ", "operations:event_hub",
             "xác nhận tham gia, xin vắng"),
            (access.creates_events, "Tạo sự kiện", "events:create", "show mới"),
            (user.is_lead, "Thống kê sự kiện", "events:dashboard", "doanh thu, bán vé, check-in"),
            (access.payments, "Thanh toán vé", "registrations:payment_list", "đối soát, xác nhận thanh toán, đơn vé"),
            (access.payments, "Hoàn tiền vé", "registrations:refund_list", "hoàn vé, trả tiền"),
        ]),
        ("club", "Câu lạc bộ", "users", [
            (club and not access.only_advises, "Câu lạc bộ của tôi", "organization:workspace_home",
             "không gian CLB, Ban, kỹ năng, chuyển Ban, thẻ thành viên"),
            (user.is_club_member and (not club or user.manages_departments), "Danh sách Ban", "organizing:department_list", "ban, đội nhóm, thành lập, hợp nhất"),
            (club, "Đánh giá và vinh danh", "evaluations:hub", "nhận xét, khen thưởng"),
            (club, "Chuyên cần và giải trình", "operations:discipline_center", "kỷ luật, khiếu nại, cảnh báo"),
            (True, "Tuyển thành viên" if user.is_club_member else "Ứng tuyển thành viên", "recruitment:home", "ứng tuyển, casting, gia nhập"),
            (not user.is_club_member, "Trạng thái hồ sơ", "accounts:membership_status", "đơn ứng tuyển"),
            (True, "Giới thiệu KMG", "pages:about", "về CLB, liên hệ"),
        ]),
        ("music", "Âm nhạc", "music", [
            (True, "Phòng luyện đàn", "aiassist:practice_room",
             "music coach, guitar, hợp âm, lên dây, tuner, metronome, đếm nhịp"),
            (club, "Lịch tập và đào tạo", "programs:training_practice_hub", "khóa học, band, tập nhạc"),
            (club, "Góc âm nhạc", "social:music_hub", "playlist, bài hát, tặng nhạc"),
        ]),
        ("community", "Cộng đồng", "message", [
            (club, "Bảng tin", "social:feed", "bài viết, bình luận"),
            (club, "Tin nhắn", "social:messaging_inbox", "chat, inbox, nhóm chat"),
        ]),
        ("resources", "Tài nguyên", "file-text", [
            (club, "Kho tài liệu", "programs:document_vault", "văn bản, biểu mẫu, file"),
            (club, "Đề xuất", "programs:proposal_hub", "sáng kiến, kế hoạch"),
        ]),
        ("finance", "Tài chính", "wallet", [
            (club, "Tài chính", "finance:hub", "thu chi, quỹ, đóng góp, phiếu thu, phiếu chi")]),
        ("governance", "Điều hành", "shield", [
            ((club or btc) and not access.only_advises and reviews_anything(access), "Chờ duyệt", "operations:approvals",
             "phê duyệt, nghiệm thu, gia hạn, chuyển Ban, đơn ứng tuyển"),
            (btc and access.reviews, "Đơn ứng tuyển", "recruitment:review_list", "duyệt đơn, casting, chấm điểm"),
            (club and access.actor["can_access_club_governance"], "Quản trị tổ chức", "organization:governance_center",
             "bổ nhiệm, nhiệm kỳ, ủy quyền"),
            (club and access.can("club.overview.supervise"), "Giám sát CLB", "organization:advisor_overview", "cố vấn"),
            (club and can_view_club_analytics(user, _preloaded=access.preloaded),
             "Phân tích vận hành", "evaluations:analytics", "báo cáo, số liệu"),
            (access.studio, "AI Studio", "aiassist:studio", "kho tri thức, kiểm thử AI"),
            (access.research, "Phòng nghiên cứu", "aiassist:research_demo", "nghiên cứu"),
            (user.is_admin_role, "Tài khoản và phân quyền", "accounts:user_list", "người dùng, khóa tài khoản"),
            (user.is_admin_role, "Nhật ký thao tác", "accounts:audit_log", "audit"),
        ]),
    ]
    routes = [route for *_, rows in groups for shown, _, route, _ in rows if shown]
    if view_name and view_name not in routes:
        # Trang con không có mục riêng: sáng mục của cả nhóm nếu nhóm đó chỉ có một mục trên thanh.
        family = [route for route in routes if route.split(":")[0] == view_name.split(":")[0]]
        view_name = family[0] if len(family) == 1 else view_name
    result = []
    for key, label, icon, rows in groups:
        links = [Link(text, route, keywords, current=route == view_name)
                 for shown, text, route, keywords in rows if shown]
        if links:
            result.append(Section(key, label, icon, links, any(link.current for link in links)))
    return result


def reviews_anything(access: Access) -> bool:
    club_codes = ("club.member.approve", "club.member.transfer_dept", "club.event.approve", "club.dept.supervise_ops",
                  "club.finance.approve_transaction", "club.member.suspend_temporary", "club.evaluation.finalize")
    return (access.user.is_staff_btc or any(access.can(code) for code in club_codes)
            or access.in_department("dept.task.approve", "dept.member.manage", "dept.skill.verify",
                                    "dept.proposal.submit_to_bcn", "dept.event.manage_internal",
                                    "dept.evaluation.finalize"))


def quick_create(access: Access) -> list[Link]:
    """Mẫu tạo mới mà người này dùng được, dẫn thẳng tới biểu mẫu có sẵn."""
    user, club = access.user, access.club and not access.only_advises
    supervises = access.can("club.dept.supervise_ops")
    rows = [
        (access.creates_events, "Sự kiện", "events:create", ""),
        (club and (access.can("club.event.approve") or access.in_department("dept.event.manage_internal")),
         "Sự kiện nội bộ", "operations:event_hub", "#club-event-form"),
        (club and (supervises or access.in_department("dept.task.assign")),
         "Việc của Ban", "operations:task_list", "#giao-viec"),
        (user.is_staff_btc and access.assigns, "Việc sự kiện", "organizing:assign", ""),
        (club and (supervises or access.in_department("dept.proposal.create_member")),
         "Đề xuất", "programs:proposal_hub", "#tao-de-xuat"),
        (club, "Bài viết", "social:feed", "#feed-content"),
        (True, "Buổi tập đàn", "aiassist:practice_room", "#log-title"),
    ]
    return [Link(label, route, suffix=suffix) for shown, label, route, suffix in rows if shown]


def dock(access: Access, view_name: str = "") -> list[tuple[Link, str]]:
    """Năm mục dùng nhiều nhất trên điện thoại."""
    works = access.user.is_club_member and not access.only_advises
    rows = [
        ("Tổng quan", "pages:dashboard", "home"),
        ("Lịch", "events:calendar", "calendar"),
        ("Công việc", "organizing:my_tasks", "clipboard-list") if works else ("Sự kiện", "events:list", "music"),
        ("Vé", "registrations:my_tickets", "qr"),
        ("Thông báo", "notifications:list", "bell"),
    ]
    return [(Link(label, route, current=route == view_name), icon) for label, route, icon in rows]
