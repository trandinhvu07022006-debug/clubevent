"""
Trang công khai (giới thiệu CLB, điều hướng theo đối tượng) và trang Tổng quan
cá nhân hoá theo vai trò.

Điều hướng 2 tầng, học từ các sản phẩm lớn (Notion, Slack, Eventbrite, Luma):
  - KHÁCH vào "/" thấy trang giới thiệu, rồi chọn lối đi của mình:
    "Dành cho thành viên" (cá nhân) hay "Dành cho Ban tổ chức" (tổ chức).
  - ĐÃ ĐĂNG NHẬP vào "/" được đưa thẳng tới /tong-quan/ - nơi mỗi người thấy
    đúng việc của mình: Không gian cá nhân và (nếu là BTC) Không gian tổ chức.
"""
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone

from core.context_processors import user_badges
from core.icons import KMG_SOFT_ICONS, grouped_soft_icons
from core.nhip_icons import NHIP_ICONS
from evaluations.services import public_recognitions
from events.templatetags.kmg_navigation import access_for
from organization.permissions import PermissionEngine, position_label
from organizing.services import departments_with_stats
from programs.services import _is_pure_advisor
from recruitment.models import RecruitmentRound

from .club_content import ACHIEVEMENTS, CLUB_PROFILE, HIGHLIGHTS
from .search import search
from .services import club_numbers, current_officers, has_duties, org_space, personal_space, public_events


def _club_context():
    """Nội dung giới thiệu KMG dùng chung cho trang chủ và trang Giới thiệu."""
    return {
        "profile": CLUB_PROFILE,
        "highlights": HIGHLIGHTS,
        "achievements": ACHIEVEMENTS,
        "officers": current_officers(),
        "recruit_round": RecruitmentRound.current(),
    }


def home(request):
    """Trang chủ. Người đã đăng nhập đi thẳng vào Tổng quan (như Notion/Slack)."""
    if request.user.is_authenticated and "xem" not in request.GET:
        return redirect("pages:dashboard")
    return render(request, "pages/home.html", {
        **_club_context(),
        "events": public_events(3),
        "numbers": club_numbers(),
        "departments": departments_with_stats()[:6],
    })


def for_members(request):
    """Lối đi CÁ NHÂN: hành trình của một người tham gia sự kiện (Khách hay Thành viên)."""
    return render(request, "pages/for_members.html", {"events": public_events(3)})


def for_organizers(request):
    """Lối đi TỔ CHỨC: Ban chủ nhiệm / BTC / các Ban vận hành sự kiện ra sao."""
    return render(request, "pages/for_organizers.html", {
        "departments": departments_with_stats(),
    })


def about(request):
    return render(request, "pages/about.html", {
        **_club_context(),
        "numbers": club_numbers(),
        "departments": departments_with_stats(),
        "honors": public_recognitions(limit=6),
    })


@login_required
def dashboard(request):
    """
    Một Tổng quan với hai phần, chuyển bằng ?space=:
      - me  : Của tôi - vé, việc, lịch, thông báo, đánh giá, tình trạng hồ sơ.
      - org : Phụ trách - việc chờ duyệt, sự kiện được phân công, Ban, số liệu điều hành.
    Người không phụ trách gì gõ thẳng ?space=org vẫn chỉ thấy "me" - quyền kiểm ở server.
    Cố vấn chỉ đọc đi thẳng tới trang giám sát, trừ khi chủ động mở phần Của tôi.
    """
    nguoi_dung = request.user
    khong_gian = request.GET.get("space")
    da_nap_san = PermissionEngine.preload_actor_permissions(nguoi_dung)
    if khong_gian not in ("me", "org") and _is_pure_advisor(nguoi_dung, _preloaded=da_nap_san):
        return redirect("organization:advisor_overview")
    ds_nhiem_vu = has_duties(nguoi_dung, da_nap_san)
    if not ds_nhiem_vu or khong_gian not in ("me", "org"):
        khong_gian = "org" if nguoi_dung.is_staff_btc else "me"

    boi_canh = {"space": khong_gian, "has_duties": ds_nhiem_vu, "today": timezone.localdate(),
                "actor_permission_inputs": da_nap_san, "position_label": position_label(nguoi_dung, da_nap_san["appointments"])}
    if khong_gian == "org":
        boi_canh.update(org_space(nguoi_dung, da_nap_san))
    else:
        boi_canh.update(personal_space(nguoi_dung, club_access=nguoi_dung.has_active_club_access))
    return render(request, "pages/dashboard.html", boi_canh)


@login_required
def search_view(request):
    """Tìm sự kiện, công việc, thành viên, tài liệu và chức năng trong phạm vi được xem."""
    tu_tim = request.GET.get("q", "").strip()[:80]
    ds_huy_hieu = user_badges(request)
    quyen_truy_cap = access_for(request.user, club_access=request.user.has_active_club_access,
                                assigns=ds_huy_hieu.get("can_assign", False),
                                reviews=ds_huy_hieu.get("can_review_applications", False), payments=ds_huy_hieu.get("handles_payments", False))
    return render(request, "pages/search.html", {"q": tu_tim, "groups": search(request.user, tu_tim, quyen_truy_cap)})


def design_system_showcase(request):
    """Trang nội bộ đối chiếu Design System & KMG Soft Icons 1.0 (cổng phê duyệt)."""
    nguoi_dung = request.user
    co_duoc_phep = settings.DEBUG or (
        nguoi_dung.is_authenticated and (getattr(nguoi_dung, "is_admin_role", False) or nguoi_dung.is_superuser)
    )
    if not co_duoc_phep:
        raise Http404
    return render(request, "pages/design_system.html", {
        "icon_groups": grouped_soft_icons(),
        "icon_count": len(KMG_SOFT_ICONS),
    })


def nhip_showcase(request):
    """Trang trưng bày bộ biểu tượng NHỊP để kiểm tra giao diện."""
    if not settings.DEBUG or not getattr(request.user, "is_server_admin", False):
        raise Http404
    bieu_tuong_giai_doan = {
        "add": "Thêm",
        "advisor": "Giám sát",
        "audit": "Nhật ký thao tác",
        "bell": "Thông báo",
        "board": "Không gian làm việc",
        "calendar": "Lịch sự kiện",
        "chart": "Thống kê",
        "finance": "Tài chính",
        "info": "Giới thiệu",
        "key": "Quản trị tổ chức",
        "lab": "Nghiên cứu",
        "member": "Trạng thái thành viên",
        "mic": "Tuyển thành viên",
        "music": "Góc âm nhạc",
        "payment": "Thanh toán",
        "playlist": "Danh sách phát",
        "proposal": "Đề xuất",
        "rating": "Đánh giá",
        "save": "Lưu",
        "security": "Phân quyền",
        "spark": "Trợ lý KMG",
        "stage": "Sự kiện nội bộ",
        "studio": "AI Studio",
        "users": "Các Ban",
    }
    return render(request, "pages/nhip_showcase.html", {
        "icons": NHIP_ICONS, "themes": ("dark",), "stage_icons": bieu_tuong_giai_doan,
    })
