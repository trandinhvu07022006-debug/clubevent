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
        return any(PermissionEngine.authorize(self.user, ma, department=d, _preloaded=self.preloaded)
                   for ma in codes for d in self.departments)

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
    """Toàn bộ mục điều hướng nhóm theo khu vực; mỗi mục chỉ hiện khi người dùng thật sự vào được trang đó."""
    nguoi_dung, clb = access.user, access.club
    ban_to_chuc = nguoi_dung.is_staff_btc
    ds_cong_viec = nguoi_dung.is_club_member and not access.only_advises
    ds_nhom = [
        ("overview", "Tổng quan", "home", [(True, "Tổng quan", "pages:dashboard", "trang chủ, dashboard")]),
        ("calendar", "Lịch", "calendar", [(True, "Lịch", "events:calendar", "lịch tập, ca trực, casting, hạn việc")]),
        ("work", "Công việc", "clipboard-list", [
            (ds_cong_viec, "Việc của tôi", "organizing:my_tasks", "task, nhiệm vụ, nhận việc, deadline"),
            (clb and ds_cong_viec, "Việc của Ban", "operations:task_list", "task, nhiệm vụ, nộp bài, nghiệm thu"),
            (ds_cong_viec and access.assigns, "Giao việc sự kiện", "organizing:assign", "giao việc, phân công"),
        ]),
        ("events", "Sự kiện", "ticket", [
            (True, "Sự kiện và vé", "events:list", "vé, đặt vé, mua vé, show, concert"),
            (True, "Vé của tôi", "registrations:my_tickets", "ticket, đơn vé, mã QR"),
            (clb and access.can("club.event.view_internal"), "Sự kiện nội bộ", "operations:event_hub",
             "xác nhận tham gia, xin vắng"),
            (access.creates_events, "Tạo sự kiện", "events:create", "show mới"),
            (nguoi_dung.is_lead, "Thống kê sự kiện", "events:dashboard", "doanh thu, bán vé, check-in"),
            (access.payments, "Thanh toán vé", "registrations:payment_list", "đối soát, xác nhận thanh toán, đơn vé"),
            (access.payments, "Hoàn tiền vé", "registrations:refund_list", "hoàn vé, trả tiền"),
        ]),
        ("club", "Câu lạc bộ", "users", [
            (clb and not access.only_advises, "Câu lạc bộ của tôi", "organization:workspace_home",
             "không gian CLB, Ban, kỹ năng, chuyển Ban, thẻ thành viên"),
            (nguoi_dung.is_club_member and (not clb or nguoi_dung.manages_departments), "Danh sách Ban", "organizing:department_list", "ban, đội nhóm, thành lập, hợp nhất"),
            (clb, "Đánh giá và vinh danh", "evaluations:hub", "nhận xét, khen thưởng"),
            (clb, "Chuyên cần và giải trình", "operations:discipline_center", "kỷ luật, khiếu nại, cảnh báo"),
            (True, "Tuyển thành viên" if nguoi_dung.is_club_member else "Ứng tuyển thành viên", "recruitment:home", "ứng tuyển, casting, gia nhập"),
            (not nguoi_dung.is_club_member, "Trạng thái hồ sơ", "accounts:membership_status", "đơn ứng tuyển"),
            (True, "Giới thiệu KMG", "pages:about", "về CLB, liên hệ"),
        ]),
        ("music", "Âm nhạc", "music", [
            (True, "Phòng luyện đàn", "aiassist:practice_room",
             "music coach, guitar, hợp âm, lên dây, tuner, metronome, đếm nhịp"),
            (clb, "Lịch tập và đào tạo", "programs:training_practice_hub", "khóa học, band, tập nhạc"),
            (clb, "Góc âm nhạc", "social:music_hub", "playlist, bài hát, tặng nhạc"),
        ]),
        ("community", "Cộng đồng", "message", [
            (clb, "Bảng tin", "social:feed", "bài viết, bình luận"),
            (clb, "Tin nhắn", "social:messaging_inbox", "chat, inbox, nhóm chat"),
        ]),
        ("resources", "Tài nguyên", "file-text", [
            (clb, "Kho tài liệu", "programs:document_vault", "văn bản, biểu mẫu, file"),
            (clb, "Đề xuất", "programs:proposal_hub", "sáng kiến, kế hoạch"),
        ]),
        ("finance", "Tài chính", "wallet", [
            (clb, "Tài chính", "finance:hub", "thu chi, quỹ, đóng góp, phiếu thu, phiếu chi")]),
        ("governance", "Điều hành", "shield", [
            ((clb or ban_to_chuc) and not access.only_advises and reviews_anything(access), "Chờ duyệt", "operations:approvals",
             "phê duyệt, nghiệm thu, gia hạn, chuyển Ban, đơn ứng tuyển"),
            (ban_to_chuc and access.reviews, "Đơn ứng tuyển", "recruitment:review_list", "duyệt đơn, casting, chấm điểm"),
            (clb and access.actor["can_access_club_governance"], "Quản trị tổ chức", "organization:governance_center",
             "bổ nhiệm, nhiệm kỳ, ủy quyền"),
            (clb and access.can("club.overview.supervise"), "Giám sát CLB", "organization:advisor_overview", "cố vấn"),
            (clb and can_view_club_analytics(nguoi_dung, _preloaded=access.preloaded),
             "Phân tích vận hành", "evaluations:analytics", "báo cáo, số liệu"),
            (access.studio, "AI Studio", "aiassist:studio", "kho tri thức, kiểm thử AI"),
            (access.research, "Phòng nghiên cứu", "aiassist:research_demo", "nghiên cứu"),
            (nguoi_dung.is_admin_role, "Tài khoản và phân quyền", "accounts:user_list", "người dùng, khóa tài khoản"),
            (nguoi_dung.is_admin_role, "Nhật ký thao tác", "accounts:audit_log", "audit"),
        ]),
    ]
    ds_tuyen = [tuyen for *_, ds_dong_du_lieu in ds_nhom for duoc_hien, _, tuyen, _ in ds_dong_du_lieu if duoc_hien]
    if view_name and view_name not in ds_tuyen:
        # Trang con không có mục riêng: sáng mục của cả nhóm nếu nhóm đó chỉ có một mục trên thanh.
        nhom_ho = [tuyen for tuyen in ds_tuyen if tuyen.split(":")[0] == view_name.split(":")[0]]
        view_name = nhom_ho[0] if len(nhom_ho) == 1 else view_name
    ket_qua = []
    for khoa, nhan, bieu_tuong, ds_dong_du_lieu in ds_nhom:
        ds_lien_ket = [Link(van_ban_thuan, tuyen, ds_tu_khoa, current=tuyen == view_name)
                       for duoc_hien, van_ban_thuan, tuyen, ds_tu_khoa in ds_dong_du_lieu if duoc_hien]
        if ds_lien_ket:
            ket_qua.append(Section(khoa, nhan, bieu_tuong, ds_lien_ket, any(lien_ket.current for lien_ket in ds_lien_ket)))
    return ket_qua


def reviews_anything(access: Access) -> bool:
    ma_chuc_vu_clb = ("club.member.approve", "club.member.transfer_dept", "club.event.approve", "club.dept.supervise_ops",
                      "club.finance.approve_transaction", "club.member.suspend_temporary", "club.evaluation.finalize")
    return (access.user.is_staff_btc or any(access.can(ma) for ma in ma_chuc_vu_clb)
            or access.in_department("dept.task.approve", "dept.member.manage", "dept.skill.verify",
                                    "dept.proposal.submit_to_bcn", "dept.event.manage_internal",
                                    "dept.evaluation.finalize"))


def quick_create(access: Access) -> list[Link]:
    """Mẫu tạo mới mà người này dùng được, dẫn thẳng tới biểu mẫu có sẵn."""
    nguoi_dung, clb = access.user, access.club and not access.only_advises
    co_giam_sat = access.can("club.dept.supervise_ops")
    ds_dong_du_lieu = [
        (access.creates_events, "Sự kiện", "events:create", ""),
        (clb and (access.can("club.event.approve") or access.in_department("dept.event.manage_internal")),
         "Sự kiện nội bộ", "operations:event_hub", "#club-event-form"),
        (clb and (co_giam_sat or access.in_department("dept.task.assign")),
         "Việc của Ban", "operations:task_list", "#giao-viec"),
        (nguoi_dung.is_staff_btc and access.assigns, "Việc sự kiện", "organizing:assign", ""),
        (clb and (co_giam_sat or access.in_department("dept.proposal.create_member")),
         "Đề xuất", "programs:proposal_hub", "#tao-de-xuat"),
        (clb, "Bài viết", "social:feed", "#feed-content"),
        (True, "Buổi tập đàn", "aiassist:practice_room", "#log-title"),
    ]
    return [Link(nhan, tuyen, suffix=hau_to) for duoc_hien, nhan, tuyen, hau_to in ds_dong_du_lieu if duoc_hien]


def dock(access: Access, view_name: str = "") -> list[tuple[Link, str]]:
    """Năm mục dùng nhiều nhất trên điện thoại."""
    ds_cong_viec = access.user.is_club_member and not access.only_advises
    ds_dong_du_lieu = [
        ("Tổng quan", "pages:dashboard", "home"),
        ("Lịch", "events:calendar", "calendar"),
        ("Công việc", "organizing:my_tasks", "clipboard-list") if ds_cong_viec else ("Sự kiện", "events:list", "music"),
        ("Vé", "registrations:my_tickets", "qr"),
        ("Thông báo", "notifications:list", "bell"),
    ]
    return [(Link(nhan, tuyen, current=tuyen == view_name), bieu_tuong) for nhan, tuyen, bieu_tuong in ds_dong_du_lieu]
