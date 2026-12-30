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
    now = timezone.now()
    return list(Event.objects.filter(
        visibility=EventVisibility.PUBLIC,
        starts_at__gt=now,
        status__in=[EventStatus.OPEN, EventStatus.CLOSED],
    ).prefetch_related("ticket_types").order_by("starts_at")[:limit])


def current_officers() -> list[ClubOfficer]:
    """Ban Quản trị trên trang công khai, theo chức vụ đang hiệu lực.

    Bảng `ClubOfficer` nhập tay bổ sung ảnh và những người chưa có tài khoản. Ai đã thôi chức thì không còn hiện,
    kể cả khi chưa có người sửa bảng đó.
    """
    now = timezone.now()
    terms = Appointment.objects.filter(position__code__in=(
        PositionCode.CHAIRMAN, PositionCode.VICE_CHAIRMAN, PositionCode.ADVISOR, PositionCode.DEPT_HEAD))
    entered = list(ClubOfficer.objects.filter(is_current=True).select_related("user"))
    rows, officers = {row.user_id: row for row in entered if row.user_id}, {}
    for term in terms.filter(is_active=True, ended_at__isnull=True, started_at__lte=now).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gt=now)).select_related("user", "position", "department").order_by(
            "position__rank_order", "department__display_order", "pk"):
        title = position_title(term)
        if term.user_id in officers:
            officers[term.user_id].position += f", {title}"
            continue
        officer = officers[term.user_id] = rows.get(term.user_id) or ClubOfficer(user=term.user)
        officer.name, officer.position, officer.term = term.user.public_name, title, term.term_label
    held_office = set(terms.filter(user_id__in=rows).values_list("user_id", flat=True))
    return [*officers.values(), *(row for row in entered if row.user_id not in held_office)]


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
    steps = [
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
        steps.append({
            "label": "Ứng tuyển thành viên CLB (đợt tuyển đang mở)",
            "done": Application.objects.filter(user=user).exists(),
            "url": reverse("recruitment:home"), "icon": "bi-person-plus"})
    if user.is_staff_btc:
        steps.append({
            "label": "Tham gia một Ban để nhận việc chung",
            "done": Department.objects.filter(
                Q(members=user) | Q(lead=user)).exists(),
            "url": reverse("organizing:department_list"), "icon": "bi-diagram-3"})
    return steps, sum(1 for s in steps if s["done"])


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

    now = timezone.now()
    open_work = my_work(user)
    coming = [e for e in agenda(user, now, now + timezone.timedelta(days=7), only_mine=True,
                                    work=open_work, internal=True)
              if e.mine or e.kind in ("casting", "duty")]
    return {
        "my_tasks": open_work[:5],
        "task_counts_me": work_counts(open_work),
        "coming": coming[:6],
        "pending_rsvps": list(EventAttendance.objects.select_related("club_event__event").filter(
            user=user, rsvp_status=RsvpStatus.PENDING_RESPONSE,
            club_event__approval_status=ClubEventApprovalStatus.PUBLISHED,
            club_event__event__starts_at__gt=now).order_by("club_event__event__starts_at")[:5]),
        "announcements": list(ClubAnnouncement.objects.select_related("department").filter(
            Q(department__isnull=True) | Q(department__memberships__user=user, department__memberships__status="ACTIVE"))
            .distinct().order_by("-is_pinned", "-created_at")[:3]),
        "open_cases": DisciplineCase.objects.filter(target_user=user, status__in=(
            DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW)).count(),
    }


def personal_space(user, *, club_access=None):
    """Vé sắp tới, vé chờ thanh toán, việc cần làm, gợi ý sự kiện."""
    now = timezone.now()
    if club_access is None:
        club_access = user.has_active_club_access
    pending = (Ticket.objects.filter(user=user, status=TicketStatus.PENDING)
               .select_related("event").order_by("created_at"))
    pending_refs = {}
    for t in pending:
        g = pending_refs.setdefault(t.booking_ref or t.code, {
            "event": t.event, "count": 0, "amount": 0, "ref": t.booking_ref or t.code})
        g["count"] += 1
        g["amount"] += t.price

    # Sự kiện vừa dự (đã check-in) trong thời hạn đánh giá mà chưa đánh giá
    window = now - timezone.timedelta(days=settings.FEEDBACK_WINDOW_DAYS)
    rated = Feedback.objects.filter(user=user).values_list("event_id", flat=True)
    feedback_due = list(Event.objects.filter(
        tickets__user=user, tickets__status=TicketStatus.CHECKED_IN,
        starts_at__gte=window, starts_at__lte=now,
    ).exclude(pk__in=rated).distinct()[:3])

    # Gợi ý: sự kiện đang mở mà mình CHƯA có vé, gần nhất trước (ẩn sự kiện nội bộ với Khách)
    mine = Ticket.objects.filter(user=user).exclude(
        status=TicketStatus.CANCELLED).values_list("event_id", flat=True)
    suggestions_qs = Event.objects.filter(
        status=EventStatus.OPEN, starts_at__gt=now, register_deadline__gte=now,
    ).exclude(pk__in=mine)
    internal = club_access or can_view_internal_events(user)
    if not internal:
        suggestions_qs = suggestions_qs.filter(visibility=EventVisibility.PUBLIC)
    suggestions = list(suggestions_qs.prefetch_related("ticket_types")
                       .order_by("starts_at")[:3])

    stats = user_stats(user)
    steps, steps_done = onboarding_steps(user, bool(stats["ever"]))
    # Khách: tình trạng đơn ứng tuyển / đợt tuyển. Thành viên: Ban của mình.
    member = user.is_club_member
    latest_app = None if member else (Application.objects.filter(user=user)
                                      .select_related("round", "department").first())
    my_departments = (list(Department.objects.filter(Q(members=user) | Q(lead=user))
                           .distinct().select_related("lead"))
                      if user.is_club_member else [])
    return {
        **(member_space(user) if club_access else {}),
        "latest_app": latest_app,
        "can_apply": can_apply(user),
        "recruit_round": None if member else RecruitmentRound.current(),
        "my_departments_simple": my_departments,
        "upcoming": upcoming_for_user(user, limit=4, internal=internal),
        "pending_groups": list(pending_refs.values()),
        "feedback_due": feedback_due,
        "suggestions": suggestions,
        "stats": stats,
        "steps": steps,
        "steps_done": steps_done,
        "steps_total": len(steps),
    }


# ---------------------------------------------------------------------------
# TỔNG QUAN - KHÔNG GIAN TỔ CHỨC (BTC, Trưởng BTC, Admin)
# ---------------------------------------------------------------------------
def _today_start():
    return timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)


def my_event_duties(user):
    """Sự kiện sắp tới mà người này được phân công, kèm lối vào đúng màn hình cần dùng."""
    routes = {EventDuty.CHECKIN: ("Mở check-in", "registrations:checkin"),
              EventDuty.MANAGER: ("Quản lý", "events:detail")}
    rows = {}
    for duty in (user.event_duties.select_related("event").exclude(
            event__status__in=[EventStatus.CANCELLED, EventStatus.DONE]).order_by("event__starts_at")[:12]):
        row = rows.setdefault(duty.event_id, {"event": duty.event, "actions": []})
        if duty.duty == EventDuty.PAYMENT:
            row["actions"].append(("Đối soát thanh toán", reverse("registrations:payment_list")))
        else:
            label, route = routes[duty.duty]
            row["actions"].append((label, reverse(route, args=[duty.event_id])))
    return list(rows.values())


def org_space(user, preloaded=None):
    """Số liệu cho người làm tổ chức, mở rộng dần theo vai trò."""
    now = timezone.now()
    live = Q(event__isnull=True) | ~Q(event__status=EventStatus.CANCELLED)

    my_open = my_work(user)
    waiting = queues(user, preloaded=preloaded)
    my_depts_qs = Department.objects.filter(Q(members=user) | Q(lead=user)).distinct()
    claimable = (Task.objects.filter(live, department__in=my_depts_qs,
                                     assignee__isnull=True)
                 .exclude(status=TaskStatus.DONE).count())
    data = {
        "my_tasks": my_open[:5],
        "task_counts": work_counts(my_open),
        "waiting": [q for q in waiting if q.count],
        "waiting_total": sum(q.count for q in waiting),
        "duties": my_event_duties(user),
        "my_departments": departments_with_stats(my_depts_qs),
        "claimable_count": claimable,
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
        active = list(Event.objects.filter(
            status__in=[EventStatus.DRAFT, EventStatus.OPEN, EventStatus.CLOSED],
        ).prefetch_related("ticket_types").order_by("starts_at")[:6])
        data["active_events"] = Event.load_progress(active)
        data["managed_event_ids"] = set(events_for_duty(user, EventDuty.MANAGER).filter(
            pk__in=[e.pk for e in active]).values_list("pk", flat=True))
        data["all_departments"] = departments_with_stats()
        data["can_create_events"] = can_create_events(user)
        data["assigned_open"] = (Task.objects.filter(live, created_by=user)
                                 .exclude(status=TaskStatus.DONE).count())

    if user.is_admin_role:
        week_ago = now - timezone.timedelta(days=7)
        data["role_counts"] = dict(User.objects.values_list("role")
                                   .annotate(n=Count("id")))
        data["role_rows"] = [(label, data["role_counts"].get(value, 0))
                             for value, label in Role.choices]
        data["new_users_week"] = User.objects.filter(created_at__gte=week_ago).count()
        data["locked_users"] = User.objects.filter(is_locked=True).count()
        data["recent_logs"] = list(AuditLog.objects.select_related("user")[:6])
    return data
