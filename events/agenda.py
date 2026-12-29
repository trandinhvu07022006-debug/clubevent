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
    from operations.models import EventAttendance, RsvpStatus

    rows = Event.objects.filter(starts_at__gte=start, starts_at__lt=end)
    if not (can_view_internal_events(user) if internal is None else internal):
        rows = rows.filter(visibility=EventVisibility.PUBLIC)
    if not user.is_staff_btc:
        rows = rows.exclude(status=EventStatus.DRAFT)
    attending = Ticket.objects.filter(user=user, status__in=(
        TicketStatus.CONFIRMED, TicketStatus.PENDING, TicketStatus.CHECKED_IN)).values("event_id")
    joined = EventAttendance.objects.filter(user=user, rsvp_status__in=(
        RsvpStatus.CONFIRMED_ATTENDING, RsvpStatus.AUTO_COMMITTED)).values("club_event__event_id")
    mine = rows.filter(Q(pk__in=attending) | Q(pk__in=joined))
    rows = list(mine if only_mine else rows)
    going = {e.pk for e in rows} if only_mine else set(mine.values_list("pk", flat=True))
    for e in rows:
        cancelled = e.status == EventStatus.CANCELLED
        yield Entry("event", e.name, e.starts_at, e.effective_ends_at, reverse("events:detail", args=[e.pk]),
                    e.location, e.pk in going and not cancelled, e.get_status_display(), cancelled)


def _rehearsals(user, start, end):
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
    from recruitment.models import Application, ApplicationStatus
    from recruitment.services import applications_for_reviewer

    when = {"status": ApplicationStatus.INTERVIEW, "interview_at__gte": start, "interview_at__lt": end}
    mine = Application.objects.none() if user.is_club_member else Application.objects.filter(user=user, **when)
    for a in mine.select_related("department"):
        yield Entry("casting", f"Casting {a.department.name if a.department else 'KMG'}", a.interview_at,
                    a.interview_at + CASTING_LENGTH, reverse("recruitment:my_application"), mine=True)
    if user.is_staff_btc:
        for a in applications_for_reviewer(user).filter(**when):
            yield Entry("casting", f"Casting: {a.user.public_name}", a.interview_at, a.interview_at + CASTING_LENGTH,
                        reverse("recruitment:review_detail", args=[a.pk]))


def _duties(user, start, end):
    for d in user.event_duties.filter(event__starts_at__gte=start, event__starts_at__lt=end).exclude(
            event__status=EventStatus.CANCELLED).select_related("event"):
        yield Entry("duty", f"{d.get_duty_display()}: {d.event.name}", d.event.starts_at, d.event.effective_ends_at,
                    reverse("events:detail", args=[d.event_id]), d.event.location, True)


def _deadlines(user, start, end, work):
    from operations.worklist import my_work

    for item in my_work(user, start=start, end=end) if work is None else work:
        if item.deadline is None or not start <= item.deadline < end:
            continue
        yield Entry("task", item.title, item.deadline, None, item.url, status=item.status_label)


def _mark_clashes(entries):
    """Hai lịch bắt buộc chồng giờ nhau. Vé và ca trực của cùng một sự kiện không tính là trùng."""
    busy = sorted((e for e in entries if e.mine and e.end), key=lambda e: e.start)
    for i, first in enumerate(busy):
        for second in busy[i + 1:]:
            if second.start >= first.end:
                break
            if first.url == second.url and first.kind in ("event", "duty") and second.kind in ("event", "duty"):
                continue
            first.clash, second.clash = first.clash or second.title, second.clash or first.title


def agenda(user, start, end, *, kind="", only_mine=False, work=None, internal=None) -> list[Entry]:
    """`work` (kết quả `my_work`) và `internal` (được xem sự kiện nội bộ) truyền vào khi đã có sẵn."""
    entries = list(_events(user, start, end, only_mine, internal))
    if user.is_club_member:
        entries += [*_rehearsals(user, start, end), *_duties(user, start, end), *_deadlines(user, start, end, work)]
    entries += _castings(user, start, end)
    _mark_clashes(entries)
    if kind in KINDS:
        entries = [e for e in entries if e.kind == kind]
    return sorted(entries, key=lambda e: (e.start, e.title))
