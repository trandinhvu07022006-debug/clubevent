from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone

from events.access import events_for_duty, has_club_wide_duty
from events.models import EventDuty
from operations.worklist import my_work
from organizing.models import Department, Task, TaskStatus
from recruitment.models import Application, ApplicationStatus, RecruitmentRound
from registrations.models import Ticket, TicketStatus


def site_info(request):
    """
    Thông tin CLB (settings.CLUB_INFO) + có đang mở đợt tuyển thành viên không
    (để menu hiện nhãn "Đang mở"). Cache 60s: trang công khai tải nhiều nhất.
    """
    dang_tuyen = cache.get("recruit_open")
    if dang_tuyen is None:
        bay_gio = timezone.now()
        dang_tuyen = RecruitmentRound.objects.filter(
            opens_at__lte=bay_gio, closes_at__gte=bay_gio).exists()
        cache.set("recruit_open", dang_tuyen, 60)
    return {
        "club": settings.CLUB_INFO,
        "recruit_open": dang_tuyen,
        "nhip_lab_available": settings.DEBUG and getattr(request.user, "is_server_admin", False),
    }


def user_badges(request):
    """
    Context processor trả về các con số (badge) cho sidebar và chuông:
    - unread_count: thông báo chưa đọc (F7.3) - mọi user đã đăng nhập.
      KHÔNG cache: vừa bấm "đọc hết" mà chuông vẫn hiện số thì rất khó chịu.
      Truy vấn chạy trên index (user, is_read) nên rẻ.
    - recent_notifications: 5 thông báo mới nhất cho dropdown chuông. Truyền
      dạng hàm để template chỉ truy vấn khi thật sự dùng tới (lazy).
    - Xác nhận TT / Việc của tôi / Việc Ban chờ nhận / quyền giao việc / đơn
      ứng tuyển chờ duyệt: chỉ cho BTC, cache 60s.
    Khách (chưa đăng nhập): trả {} và không truy vấn gì.
    """
    if not request.user.is_authenticated:
        return {}

    nguoi_dung = request.user
    du_lieu = {
        "unread_count": nguoi_dung.notifications.filter(is_read=False).count(),
        "recent_notifications": lambda: list(nguoi_dung.notifications.all()[:5]),
    }

    # Người được phân công đối soát ở một sự kiện chưa chắc là BTC, và ngược lại.
    if nguoi_dung.is_club_member:
        khoa = f"handles_payments_{nguoi_dung.id}"
        du_lieu["handles_payments"] = cache.get(khoa)
        if du_lieu["handles_payments"] is None:
            du_lieu["handles_payments"] = (has_club_wide_duty(nguoi_dung, EventDuty.PAYMENT)
                                           or events_for_duty(nguoi_dung, EventDuty.PAYMENT).exists())
            cache.set(khoa, du_lieu["handles_payments"], 60)

    # Chỉ tính badge cho Ban tổ chức vì các mục này dành riêng cho BTC
    if not nguoi_dung.is_staff_btc:
        return du_lieu

    cache_key = f"user_badges_{nguoi_dung.id}"
    ds_huy_hieu = cache.get(cache_key)

    if ds_huy_hieu is None:
        ban_cua_toi = Department.objects.filter(Q(members=nguoi_dung) | Q(lead=nguoi_dung))
        ban_dang_phu_trach = Department.objects.filter(lead=nguoi_dung)
        la_lanh_dao_ban = ban_dang_phu_trach.exists()
        cac_don = Application.objects.filter(status=ApplicationStatus.PENDING)
        ds_nguoi_moi, toa_do = nguoi_dung.manages_recruitment, nguoi_dung.manages_club_work
        if not ds_nguoi_moi:
            cac_don = cac_don.filter(department__in=ban_dang_phu_trach)
        ds_huy_hieu = {
            'my_tasks_count': len(my_work(nguoi_dung)),
            'pending_tickets_count': Ticket.objects.filter(
                status=TicketStatus.PENDING,
                event__in=events_for_duty(nguoi_dung, EventDuty.PAYMENT),
            ).values("booking_ref").distinct().count(),
            # Việc giao cho Ban mình mà chưa ai nhận
            'claimable_count': Task.objects.filter(
                department__in=ban_cua_toi, assignee__isnull=True,
                status__in=[TaskStatus.TODO, TaskStatus.DOING]
            ).count(),
            # Trưởng ban (không phải Trưởng BTC) cũng giao việc + duyệt đơn Ban mình
            'can_assign': toa_do or la_lanh_dao_ban,
            'can_review_applications': ds_nguoi_moi or la_lanh_dao_ban,
            'pending_applications_count': cac_don.count() if (ds_nguoi_moi or la_lanh_dao_ban) else 0,
        }
        cache.set(cache_key, ds_huy_hieu, 60)

    return {**du_lieu, **ds_huy_hieu}
