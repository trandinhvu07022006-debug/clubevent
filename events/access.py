"""Quyền thao tác trên từng sự kiện.

BTC cấp CLB: Admin, người được Admin gán vai trò Trưởng BTC / TV BTC, Chủ nhiệm và Phó chủ
nhiệm phụ trách mảng Sự kiện. Những người khác chỉ có quyền ở sự kiện mình tạo, sự kiện Ban
mình chủ trì, hoặc sự kiện được phân công qua `EventStaff`.
"""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404

from accounts.models import CLOSED_CLUB_STATUSES, Role

from .models import Event, EventDuty, EventStatus


def _usable(user) -> bool:
    if not getattr(user, "is_authenticated", False) or user.is_locked:
        return False
    return user.is_admin_role or user.club_status not in CLOSED_CLUB_STATUSES


def has_club_wide_duty(user, duty: str) -> bool:
    from organization.permissions import PermissionEngine

    if not _usable(user):
        return False
    if user.is_admin_role or user.role == Role.LEAD:
        return True
    if duty != EventDuty.MANAGER and user.role == Role.STAFF:
        return True
    if PermissionEngine.authorize(user, "club.event.approve"):
        return True
    return duty == EventDuty.PAYMENT and PermissionEngine.authorize(user, "club.finance.reconcile")


def planning_departments(user) -> list:
    """Các Ban mà người này được lập kế hoạch sự kiện."""
    from organization.models import Department
    from organization.permissions import PermissionEngine

    if not _usable(user):
        return []
    da_nap_san = PermissionEngine.preload_actor_permissions(user)
    return [d for d in Department.objects.filter(is_active=True)
            if PermissionEngine.authorize(user, "dept.event.manage_internal", department=d, _preloaded=da_nap_san)]


def can_create_events(user) -> bool:
    return has_club_wide_duty(user, EventDuty.MANAGER) or bool(planning_departments(user))


def needs_approval(user, event) -> bool:
    """Sự kiện do Ban tự lập phải qua Ban Chủ nhiệm trước khi mở đăng ký.

    Sự kiện do người có quyền duyệt tạo ra, hoặc đang được người đó thao tác, không cần duyệt lại.
    Sự kiện đã có hồ sơ duyệt thì theo trạng thái của hồ sơ.
    """
    if event.status != EventStatus.DRAFT or getattr(event, "club_profile", None) is not None:
        return False
    return not any(mot_nguoi is not None and has_club_wide_duty(mot_nguoi, EventDuty.MANAGER)
                   for mot_nguoi in (user, event.created_by))


def events_for_duty(user, duty: str):
    """Các sự kiện mà người dùng được làm nhiệm vụ này."""
    from operations.models import EventDeptRoleType
    from organization.models import PositionCode
    from organization.permissions import PermissionEngine

    if has_club_wide_duty(user, duty):
        return Event.objects.all()
    if not _usable(user):
        return Event.objects.none()
    pham_vi = Q(pk__in=Event.objects.filter(
        staff__user=user, staff__duty__in=[duty, EventDuty.MANAGER]).values("pk"))
    if user.is_lead:
        pham_vi |= Q(created_by=user)
    ban_dang_dan_dau = [a.department_id for a in PermissionEngine.get_active_appointments(user)
                        if a.position.code == PositionCode.DEPT_HEAD]
    if ban_dang_dan_dau:
        pham_vi |= Q(pk__in=Event.objects.filter(
            Q(club_profile__lead_department__in=ban_dang_dan_dau)
            | Q(club_profile__department_roles__department__in=ban_dang_dan_dau,
                club_profile__department_roles__role_type__in=[
                    EventDeptRoleType.LEAD, EventDeptRoleType.CO_ORGANIZER])).values("pk"))
    return Event.objects.filter(pham_vi)


def can_do(user, event, duty: str) -> bool:
    return has_club_wide_duty(user, duty) or events_for_duty(user, duty).filter(pk=event.pk).exists()


def require_duty(user, event, duty: str) -> None:
    if not can_do(user, event, duty):
        raise PermissionDenied("Bạn không được phân công nhiệm vụ này ở sự kiện.")


def event_duty_required(duty: str, param: str = "pk"):
    """Chặn ở máy chủ khi người dùng không phụ trách sự kiện trong URL."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            require_duty(request.user, get_object_or_404(Event, pk=kwargs[param]), duty)
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
