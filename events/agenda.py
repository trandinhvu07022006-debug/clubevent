"""Lịch thống nhất: sự kiện, lịch tập, đào tạo, casting, ca trực và hạn công việc của một người."""
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from registrations.models import Ticket, TicketStatus

from .models import Event, EventStatus, EventVisibility, can_view_internal_events

KINDS = {
    "event": "Sự kiện",
    "practice": "Lịch tập",
    "training": "Đào tạo",
    "casting": "Casting",
    "duty": "Ca trực",
    "task": "Hạn công việc",
}
CASTING_LENGTH = timedelta(hours=1)


@dataclass
class Entry:
    """Một dòng trong lịch chung: sự kiện, buổi tập, lớp đào tạo hoặc lịch casting đều đưa về cùng dạng này."""
    kind: str
    title: str
    start: datetime
    end: datetime | None
    url: str
    place: str = ""
    mine: bool = False  # Người này phải có mặt
    status: str = ""
    cancelled: bool = False
    clash: str = ""

    @property
    def kind_label(self) -> str:
        return KINDS[self.kind]

    @property
    def day(self):
        return timezone.localtime(self.start).date()


def _events(user, start, end, only_mine, internal):
    """Sự kiện trong khoảng ngày; ẩn sự kiện nội bộ và bản nháp với người không được xem.
    Mục được đánh dấu là của mình khi người dùng có vé hoặc đã xác nhận tham gia.
    """
    from operations.models import EventAttendance, RsvpStatus

    ds_dong_du_lieu = Event.objects.filter(starts_at__gte=start, starts_at__lt=end)
    if not (can_view_internal_events(user) if internal is None else internal):
        ds_dong_du_lieu = ds_dong_du_lieu.filter(visibility=EventVisibility.PUBLIC)
    if not user.is_staff_btc:
        ds_dong_du_lieu = ds_dong_du_lieu.exclude(status=EventStatus.DRAFT)
    se_tham_du = Ticket.objects.filter(user=user, status__in=(
        TicketStatus.CONFIRMED, TicketStatus.PENDING, TicketStatus.CHECKED_IN)).values("event_id")
    da_tham_gia = EventAttendance.objects.filter(user=user, rsvp_status__in=(
        RsvpStatus.CONFIRMED_ATTENDING, RsvpStatus.AUTO_COMMITTED)).values("club_event__event_id")
    cua_toi = ds_dong_du_lieu.filter(Q(pk__in=se_tham_du) | Q(pk__in=da_tham_gia))
    ds_dong_du_lieu = list(cua_toi if only_mine else ds_dong_du_lieu)
    dang_tham_gia = {e.pk for e in ds_dong_du_lieu} if only_mine else set(cua_toi.values_list("pk", flat=True))
    for e in ds_dong_du_lieu:
        da_huy = e.status == EventStatus.CANCELLED
        yield Entry("event", e.name, e.starts_at, e.effective_ends_at, reverse("events:detail", args=[e.pk]),
                    e.location, e.pk in dang_tham_gia and not da_huy, e.get_status_display(), da_huy)


def _rehearsals(user, start, end):
    """Buổi tập và lớp đào tạo mà người dùng có tên tham gia trong khoảng ngày."""
    from programs.models import (PracticeParticipant, PracticeResponseStatus, PracticeSessionStatus,
                                 TrainingEnrollment, TrainingEnrollmentStatus)

    url = reverse("programs:training_practice_hub")
    for p in PracticeParticipant.objects.filter(
            user=user, session__starts_at__gte=start, session__starts_at__lt=end).exclude(
            session__status=PracticeSessionStatus.CANCELLED).select_related("session"):
        yield Entry("practice", p.session.title, p.session.starts_at, p.session.ends_at, url, p.session.location,
                    p.response_status != PracticeResponseStatus.EXCUSED, p.get_response_status_display())
    for e in TrainingEnrollment.objects.filter(
            user=user, status__in=(TrainingEnrollmentStatus.ENROLLED, TrainingEnrollmentStatus.WAITLIST),
            course__starts_at__gte=start, course__starts_at__lt=end).select_related("course"):
        yield Entry("training", e.course.title, e.course.starts_at, e.course.ends_at, url, e.course.location,
                    e.status == TrainingEnrollmentStatus.ENROLLED, e.get_status_display())


def _castings(user, start, end):
    """Lịch casting: của chính người nộp đơn, cộng với các buổi mà người dùng phải chấm."""
    from recruitment.models import Application, ApplicationStatus
    from recruitment.services import applications_for_reviewer

    khi_nao = {"status": ApplicationStatus.INTERVIEW, "interview_at__gte": start, "interview_at__lt": end}
    cua_toi = Application.objects.none() if user.is_club_member else Application.objects.filter(user=user, **khi_nao)
    for a in cua_toi.select_related("department"):
        yield Entry("casting", f"Casting {a.department.name if a.department else 'KMG'}", a.interview_at,
                    a.interview_at + CASTING_LENGTH, reverse("recruitment:my_application"), mine=True)
    if user.is_staff_btc:
        for a in applications_for_reviewer(user).filter(**khi_nao):
            yield Entry("casting", f"Casting: {a.user.public_name}", a.interview_at, a.interview_at + CASTING_LENGTH,
                        reverse("recruitment:review_detail", args=[a.pk]))


def _duties(user, start, end):
    for d in user.event_duties.filter(event__starts_at__gte=start, event__starts_at__lt=end).exclude(
            event__status=EventStatus.CANCELLED).select_related("event"):
        yield Entry("duty", f"{d.get_duty_display()}: {d.event.name}", d.event.starts_at, d.event.effective_ends_at,
                    reverse("events:detail", args=[d.event_id]), d.event.location, True)


def _deadlines(user, start, end, work):
    from operations.worklist import my_work

    for muc in my_work(user, start=start, end=end) if work is None else work:
        if muc.deadline is None or not start <= muc.deadline < end:
            continue
        yield Entry("task", muc.title, muc.deadline, None, muc.url, status=muc.status_label)


def _mark_clashes(entries):
    """Hai lịch bắt buộc chồng giờ nhau. Vé và ca trực của cùng một sự kiện không tính là trùng."""
    dang_ban = sorted((e for e in entries if e.mine and e.end), key=lambda e: e.start)
    for i, dau_tien in enumerate(dang_ban):
        for thu_hai in dang_ban[i + 1:]:
            if thu_hai.start >= dau_tien.end:
                break
            if dau_tien.url == thu_hai.url and dau_tien.kind in ("event", "duty") and thu_hai.kind in ("event", "duty"):
                continue
            dau_tien.clash, thu_hai.clash = dau_tien.clash or thu_hai.title, thu_hai.clash or dau_tien.title


def agenda(user, start, end, *, kind="", only_mine=False, work=None, internal=None) -> list[Entry]:
    """`work` (kết quả `my_work`) và `internal` (được xem sự kiện nội bộ) truyền vào khi đã có sẵn."""
    cac_muc_ghi = list(_events(user, start, end, only_mine, internal))
    if user.is_club_member:
        cac_muc_ghi += [*_rehearsals(user, start, end), *_duties(user, start, end), *_deadlines(user, start, end, work)]
    cac_muc_ghi += _castings(user, start, end)
    _mark_clashes(cac_muc_ghi)
    if kind in KINDS:
        cac_muc_ghi = [e for e in cac_muc_ghi if e.kind == kind]
    return sorted(cac_muc_ghi, key=lambda e: (e.start, e.title))
