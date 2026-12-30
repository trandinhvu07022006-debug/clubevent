"""
Số liệu cho trang chủ công khai và trang Tổng quan theo vai trò.

Tách khỏi view để test được riêng và để view chỉ lo "ai được xem gì".
Mọi hàm ở đây CHỈ ĐỌC, không ghi gì vào CSDL.
"""
from django.conf import settings
from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, Role, User
from events.access import can_create_events, events_for_duty
from events.agenda import agenda
from events.models import (Event, EventDuty, EventStatus, EventVisibility,
                           can_view_internal_events)
from events.services import upcoming_for_user
from feedback.models import Feedback
from operations.approvals import queues
from operations.worklist import my_work, work_counts
from organization.models import Appointment, PositionCode
from organization.permissions import position_title
from organizing.models import Department, Task, TaskStatus
from organizing.services import departments_with_stats
from recruitment.models import Application, RecruitmentRound
from registrations.models import Ticket, TicketStatus
from registrations.services import user_stats

from .models import ClubOfficer


# ---------------------------------------------------------------------------
# TRANG CHỦ CÔNG KHAI
# ---------------------------------------------------------------------------
def public_events(limit=3):
    """Sự kiện CÔNG KHAI sắp tới đang mở đăng ký (ưu tiên) rồi tới sắp diễn ra."""
    bay_gio = timezone.now()
    return list(Event.objects.filter(
        visibility=EventVisibility.PUBLIC,
        starts_at__gt=bay_gio,
        status__in=[EventStatus.OPEN, EventStatus.CLOSED],
    ).prefetch_related("ticket_types").order_by("starts_at")[:limit])


def _term(nhan: str) -> str:
    """"2026 - 2027" và "2026-2027" là cùng một nhiệm kỳ."""
    return "".join((nhan or "").split())


def hidden_officer_terms() -> set[tuple[int, str]]:
    """Người giữ chức được chọn không đưa lên trang công khai, kèm nhiệm kỳ áp dụng."""
    return {(ma, _term(nhan)) for ma, nhan in ClubOfficer.objects.filter(
        is_current=False, user__isnull=False).values_list("user_id", "term")}


def public_departments():
    """Các Ban trên trang công khai; Trưởng ban đã chọn không hiện thì bỏ trống tên."""
    ds_ban, da_an = departments_with_stats(), {ma for ma, _ in hidden_officer_terms()}
    if any(ban.lead_id in da_an for ban in ds_ban):
        da_an -= {can_bo.user_id for can_bo in current_officers()}  # bị ẩn ở nhiệm kỳ cũ, nhiệm kỳ này vẫn hiện
    for ban in ds_ban:
        if ban.lead_id in da_an:
            ban.lead = None  # chỉ đổi trên đối tượng đang hiển thị, không lưu
    return ds_ban


def current_officers() -> list[ClubOfficer]:
    """Ban Quản trị trên trang công khai, theo chức vụ đang hiệu lực.

    Bảng `ClubOfficer` nhập tay bổ sung ảnh và những người chưa có tài khoản. Ai đã thôi chức thì không còn hiện,
    kể cả khi chưa có người sửa bảng đó. Bỏ dấu "Đương nhiệm" ở dòng của đúng nhiệm kỳ này thì người đó không hiện.
    """
    bay_gio = timezone.now()
    ds_nhiem_ky = Appointment.objects.filter(position__code__in=(
        PositionCode.CHAIRMAN, PositionCode.VICE_CHAIRMAN, PositionCode.ADVISOR, PositionCode.DEPT_HEAD))
    da_nhap = list(ClubOfficer.objects.filter(is_current=True).select_related("user"))
    da_an = hidden_officer_terms()
    ds_dong_du_lieu, ds_can_bo = {dong_du_lieu.user_id: dong_du_lieu for dong_du_lieu in da_nhap if dong_du_lieu.user_id}, {}
    for nhiem_ky in ds_nhiem_ky.filter(is_active=True, ended_at__isnull=True, started_at__lte=bay_gio).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gt=bay_gio)).select_related("user", "position", "department").order_by(
            "position__rank_order", "department__display_order", "pk"):
        if (nhiem_ky.user_id, _term(nhiem_ky.term_label)) in da_an:
            continue
        tieu_de = position_title(nhiem_ky)
        if nhiem_ky.user_id in ds_can_bo:
            ds_can_bo[nhiem_ky.user_id].position += f", {tieu_de}"
            continue
        can_bo = ds_can_bo[nhiem_ky.user_id] = ds_dong_du_lieu.get(nhiem_ky.user_id) or ClubOfficer(user=nhiem_ky.user)
        can_bo.name, can_bo.position, can_bo.term = nhiem_ky.user.public_name, tieu_de, nhiem_ky.term_label
    chuc_da_giu = set(ds_nhiem_ky.filter(user_id__in=ds_dong_du_lieu).values_list("user_id", flat=True))
    return [*ds_can_bo.values(), *(dong_du_lieu for dong_du_lieu in da_nhap if dong_du_lieu.user_id not in chuc_da_giu)]


def club_numbers():
    """
    Con số THẬT của CLB cho dải "Con số nói lên tất cả".
    Không bịa số: CSDL trống thì trả 0 và template tự ẩn dải này.
    Chỉ đếm thành viên chính thức (không đếm tài khoản Khách) và check-in
    của sự kiện CÔNG KHAI (không làm lộ số liệu sự kiện nội bộ).
    """
    from accounts.selectors import club_members

    return {
        "events_done": Event.objects.filter(
            visibility=EventVisibility.PUBLIC, status=EventStatus.DONE).count(),
        "events_total": Event.objects.filter(visibility=EventVisibility.PUBLIC).exclude(
            status__in=[EventStatus.DRAFT, EventStatus.CANCELLED]).count(),
        "members": (
            club_members()
            .exclude(Q(role=Role.ADMIN) | Q(is_superuser=True))
            .count()
        ),
        "checkins": Ticket.objects.filter(
            status=TicketStatus.CHECKED_IN,
            event__visibility=EventVisibility.PUBLIC,
        ).count(),
        "departments": Department.objects.active().count(),
    }


def can_apply(user) -> bool:
    """Được ứng tuyển thành viên không (theo RECRUIT_KMA_ONLY)."""
    return not settings.RECRUIT_KMA_ONLY or user.is_kma_student


# ---------------------------------------------------------------------------
# TỔNG QUAN - KHÔNG GIAN CÁ NHÂN (mọi người dùng)
# ---------------------------------------------------------------------------
def onboarding_steps(user, has_ticket):
    """
    Danh sách "Bắt đầu" kiểu Notion/Linear: vài bước để dùng hệ thống trọn vẹn.
    Trả về (steps, done_count). Xong hết thì template ẩn khối này.
    """
    ds_buoc = [
        {"label": ("Hoàn thiện hồ sơ (họ tên, MSSV)" if user.is_kma_student
                   else "Hoàn thiện hồ sơ (họ tên, số điện thoại)"),
         "done": bool(user.full_name and (user.mssv if user.is_kma_student else user.phone)),
         "url": reverse("accounts:profile"), "icon": "bi-person-vcard"},
        {"label": "Thêm ảnh đại diện để BTC nhận ra bạn khi check-in",
         "done": bool(user.avatar), "url": reverse("accounts:profile"),
         "icon": "bi-camera"},
        {"label": "Thêm email để nhận vé và nhắc lịch",
         "done": bool(user.email), "url": reverse("accounts:profile"),
         "icon": "bi-envelope"},
        {"label": "Đăng ký sự kiện đầu tiên",
         "done": has_ticket, "url": reverse("events:list") + "?when=upcoming",
         "icon": "bi-ticket-perforated"},
    ]
    if not user.is_club_member and can_apply(user) and RecruitmentRound.current():
        ds_buoc.append({
            "label": "Ứng tuyển thành viên CLB (đợt tuyển đang mở)",
            "done": Application.objects.filter(user=user).exists(),
            "url": reverse("recruitment:home"), "icon": "bi-person-plus"})
    if user.is_staff_btc:
        ds_buoc.append({
            "label": "Tham gia một Ban để nhận việc chung",
            "done": Department.objects.filter(
                Q(members=user) | Q(lead=user)).exists(),
            "url": reverse("organizing:department_list"), "icon": "bi-diagram-3"})
    return ds_buoc, sum(1 for s in ds_buoc if s["done"])


def has_duties(user, preloaded) -> bool:
    """Có phần Phụ trách: BTC, người giữ chức vụ hoặc được ủy quyền, và người trực một sự kiện."""
    if user.is_staff_btc:
        return True
    if not user.is_club_member:
        return False
    return (bool(preloaded["grants"]) or any(a.position.code != PositionCode.ADVISOR for a in preloaded["appointments"])
            or user.event_duties.exists())


def member_space(user):
    """Phần chỉ có với thành viên: việc, lịch 7 ngày, xác nhận tham gia, thông báo chính thức."""
    from operations.models import (ClubAnnouncement, ClubEventApprovalStatus, DisciplineCase, DisciplineStatus,
                                   EventAttendance, RsvpStatus)

    bay_gio = timezone.now()
    cong_viec_dang_mo = my_work(user)
    sap_dien_ra = [e for e in agenda(user, bay_gio, bay_gio + timezone.timedelta(days=7), only_mine=True,
                                         work=cong_viec_dang_mo, internal=True)
                   if e.mine or e.kind in ("casting", "duty")]
    return {
        "my_tasks": cong_viec_dang_mo[:5],
        "task_counts_me": work_counts(cong_viec_dang_mo),
        "coming": sap_dien_ra[:6],
        "pending_rsvps": list(EventAttendance.objects.select_related("club_event__event").filter(
            user=user, rsvp_status=RsvpStatus.PENDING_RESPONSE,
            club_event__approval_status=ClubEventApprovalStatus.PUBLISHED,
            club_event__event__starts_at__gt=bay_gio).order_by("club_event__event__starts_at")[:5]),
        "announcements": list(ClubAnnouncement.objects.select_related("department").filter(
            Q(department__isnull=True) | Q(department__memberships__user=user, department__memberships__status="ACTIVE"))
            .distinct().order_by("-is_pinned", "-created_at")[:3]),
        "open_cases": DisciplineCase.objects.filter(target_user=user, status__in=(
            DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW)).count(),
    }


def personal_space(user, *, club_access=None):
    """Vé sắp tới, vé chờ thanh toán, việc cần làm, gợi ý sự kiện."""
    bay_gio = timezone.now()
    if club_access is None:
        club_access = user.has_active_club_access
    dang_cho = (Ticket.objects.filter(user=user, status=TicketStatus.PENDING)
                .select_related("event").order_by("created_at"))
    tham_chieu_cho = {}
    for t in dang_cho:
        g = tham_chieu_cho.setdefault(t.booking_ref or t.code, {
            "event": t.event, "count": 0, "amount": 0, "ref": t.booking_ref or t.code})
        g["count"] += 1
        g["amount"] += t.price

    # Sự kiện vừa dự (đã check-in) trong thời hạn đánh giá mà chưa đánh giá
    khung_thoi_gian = bay_gio - timezone.timedelta(days=settings.FEEDBACK_WINDOW_DAYS)
    da_cham = Feedback.objects.filter(user=user).values_list("event_id", flat=True)
    phan_hoi_den_han = list(Event.objects.filter(
        tickets__user=user, tickets__status=TicketStatus.CHECKED_IN,
        starts_at__gte=khung_thoi_gian, starts_at__lte=bay_gio,
    ).exclude(pk__in=da_cham).distinct()[:3])

    # Gợi ý: sự kiện đang mở mà mình CHƯA có vé, gần nhất trước (ẩn sự kiện nội bộ với Khách)
    cua_toi = Ticket.objects.filter(user=user).exclude(
        status=TicketStatus.CANCELLED).values_list("event_id", flat=True)
    truy_van_goi_y = Event.objects.filter(
        status=EventStatus.OPEN, starts_at__gt=bay_gio, register_deadline__gte=bay_gio,
    ).exclude(pk__in=cua_toi)
    noi_bo = club_access or can_view_internal_events(user)
    if not noi_bo:
        truy_van_goi_y = truy_van_goi_y.filter(visibility=EventVisibility.PUBLIC)
    ds_goi_y = list(truy_van_goi_y.prefetch_related("ticket_types")
                    .order_by("starts_at")[:3])

    thong_ke = user_stats(user)
    ds_buoc, buoc_da_xong = onboarding_steps(user, bool(thong_ke["ever"]))
    # Khách: tình trạng đơn ứng tuyển / đợt tuyển. Thành viên: Ban của mình.
    thanh_vien = user.is_club_member
    don_moi_nhat = None if thanh_vien else (Application.objects.filter(user=user)
                                            .select_related("round", "department").first())
    cac_phong_ban_cua_toi = (list(Department.objects.filter(Q(members=user) | Q(lead=user))
                                  .distinct().select_related("lead"))
                             if user.is_club_member else [])
    return {
        **(member_space(user) if club_access else {}),
        "latest_app": don_moi_nhat,
        "can_apply": can_apply(user),
        "recruit_round": None if thanh_vien else RecruitmentRound.current(),
        "my_departments_simple": cac_phong_ban_cua_toi,
        "upcoming": upcoming_for_user(user, limit=4, internal=noi_bo),
        "pending_groups": list(tham_chieu_cho.values()),
        "feedback_due": phan_hoi_den_han,
        "suggestions": ds_goi_y,
        "stats": thong_ke,
        "steps": ds_buoc,
        "steps_done": buoc_da_xong,
        "steps_total": len(ds_buoc),
    }


# ---------------------------------------------------------------------------
# TỔNG QUAN - KHÔNG GIAN TỔ CHỨC (BTC, Trưởng BTC, Admin)
# ---------------------------------------------------------------------------
def _today_start():
    return timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)


def my_event_duties(user):
    """Sự kiện sắp tới mà người này được phân công, kèm lối vào đúng màn hình cần dùng."""
    ds_tuyen = {EventDuty.CHECKIN: ("Mở check-in", "registrations:checkin"),
                EventDuty.MANAGER: ("Quản lý", "events:detail")}
    ds_dong_du_lieu = {}
    for nhiem_vu in (user.event_duties.select_related("event").exclude(
            event__status__in=[EventStatus.CANCELLED, EventStatus.DONE]).order_by("event__starts_at")[:12]):
        dong_du_lieu = ds_dong_du_lieu.setdefault(nhiem_vu.event_id, {"event": nhiem_vu.event, "actions": []})
        if nhiem_vu.duty == EventDuty.PAYMENT:
            dong_du_lieu["actions"].append(("Đối soát thanh toán", reverse("registrations:payment_list")))
        else:
            nhan, tuyen = ds_tuyen[nhiem_vu.duty]
            dong_du_lieu["actions"].append((nhan, reverse(tuyen, args=[nhiem_vu.event_id])))
    return list(ds_dong_du_lieu.values())


def org_space(user, preloaded=None):
    """Số liệu cho người làm tổ chức, mở rộng dần theo vai trò."""
    bay_gio = timezone.now()
    dang_mo = Q(event__isnull=True) | ~Q(event__status=EventStatus.CANCELLED)

    muc_mo_cua_toi = my_work(user)
    hang_cho_duyet = queues(user, preloaded=preloaded)
    truy_van_ban_cua_toi = Department.objects.filter(Q(members=user) | Q(lead=user)).distinct()
    co_the_nhan = (Task.objects.filter(dang_mo, department__in=truy_van_ban_cua_toi,
                                       assignee__isnull=True)
                   .exclude(status=TaskStatus.DONE).count())
    du_lieu = {
        "my_tasks": muc_mo_cua_toi[:5],
        "task_counts": work_counts(muc_mo_cua_toi),
        "waiting": [q for q in hang_cho_duyet if q.count],
        "waiting_total": sum(q.count for q in hang_cho_duyet),
        "duties": my_event_duties(user),
        "my_departments": departments_with_stats(truy_van_ban_cua_toi),
        "claimable_count": co_the_nhan,
        "pending_payments": Ticket.objects.filter(
            status=TicketStatus.PENDING, event__in=events_for_duty(user, EventDuty.PAYMENT))
                                  .values("booking_ref").distinct().count(),
        # Lọc theo KHOẢNG giờ của hôm nay, không dùng starts_at__date: trên MySQL
        # lookup theo ngày cần bảng múi giờ (xem events_for_calendar).
        "checkin_today": list(events_for_duty(user, EventDuty.CHECKIN).filter(
            status__in=[EventStatus.OPEN, EventStatus.CLOSED],
            starts_at__gte=_today_start(), starts_at__lt=_today_start()
            + timezone.timedelta(days=1)).order_by("starts_at")[:3]),
    }

    if user.is_club_executive:
        dang_hoat_dong = list(Event.objects.filter(
            status__in=[EventStatus.DRAFT, EventStatus.OPEN, EventStatus.CLOSED],
        ).prefetch_related("ticket_types").order_by("starts_at")[:6])
        du_lieu["active_events"] = Event.load_progress(dang_hoat_dong)
        du_lieu["managed_event_ids"] = set(events_for_duty(user, EventDuty.MANAGER).filter(
            pk__in=[e.pk for e in dang_hoat_dong]).values_list("pk", flat=True))
        du_lieu["all_departments"] = departments_with_stats()
        du_lieu["can_create_events"] = can_create_events(user)
        du_lieu["assigned_open"] = (Task.objects.filter(dang_mo, created_by=user)
                                    .exclude(status=TaskStatus.DONE).count())

    if user.is_admin_role:
        mot_tuan_truoc = bay_gio - timezone.timedelta(days=7)
        du_lieu["role_counts"] = dict(User.objects.values_list("role")
                                      .annotate(n=Count("id")))
        du_lieu["role_rows"] = [(nhan, du_lieu["role_counts"].get(gia_tri, 0))
                                for gia_tri, nhan in Role.choices]
        du_lieu["new_users_week"] = User.objects.filter(created_at__gte=mot_tuan_truoc).count()
        du_lieu["locked_users"] = User.objects.filter(is_locked=True).count()
        du_lieu["recent_logs"] = list(AuditLog.objects.select_related("user")[:6])
    return du_lieu
