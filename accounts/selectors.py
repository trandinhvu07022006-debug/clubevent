"""Điều kiện truy vấn tương ứng với `User.is_club_member`, `is_staff_btc` và `is_lead`.

Dùng chung để danh sách người nhận việc, danh sách BTC và số liệu thành viên không lệch
với kết quả kiểm tra quyền trên từng tài khoản.
"""
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models import (
    CLOSED_CLUB_STATUSES,
    LEAD_POSITION_CODES,
    Role,
    User,
)


def _in_office(codes=None):
    from organization.models import Appointment

    now = timezone.now()
    qs = Appointment.objects.filter(
        user=OuterRef("pk"), is_active=True, ended_at__isnull=True, started_at__lte=now
    ).filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
    return Exists(qs.filter(position__code__in=codes) if codes else qs)


def _people(roles, codes, extra=Q()):
    from organization.models import ClubMembership

    closed = Exists(ClubMembership.objects.filter(
        user=OuterRef("pk"), status__in=CLOSED_CLUB_STATUSES))
    admin = Q(role=Role.ADMIN) | Q(is_superuser=True)
    return User.objects.filter(is_locked=False).filter(
        admin | (~closed & (Q(role__in=roles) | extra | Q(_in_office(codes))))
    )


def club_members():
    """Thành viên chính thức trở lên, không tính tài khoản bị khoá hoặc đã rời CLB."""
    from organization.models import ClubMembership

    active = Q(Exists(ClubMembership.objects.filter(user=OuterRef("pk"), status="ACTIVE")))
    return _people([Role.MEMBER, Role.STAFF, Role.LEAD], None, active)


def btc_members():
    return _people([Role.STAFF, Role.LEAD], LEAD_POSITION_CODES)
