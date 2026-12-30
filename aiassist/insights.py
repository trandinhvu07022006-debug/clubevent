"""Câu trả lời từ dữ liệu nghiệp vụ cho từng chủ đề cụ thể.

`TOPICS` là bảng tra: (ý định, chủ đề, mẫu câu, hàm trả lời). Mẫu cụ thể đứng trước mẫu chung.
Mỗi hàm tự kiểm tra quyền bằng cùng dịch vụ mà trang web dùng và chỉ đọc dữ liệu.
"""
from __future__ import annotations

import re
from collections import Counter

from django.db.models import Avg, Count, Q
from django.urls import reverse
from django.utils import timezone

from organization.permissions import PermissionEngine

from .understanding import EVENT_WORDS, Query, find_department, find_event

EVENT = EVENT_WORDS
ME = r"(?:toi|em|minh)"
MAX_ROWS = 8


def reply(text, *links):
    return {"text": text, "links": [{"label": label, "url": reverse(name, args=args)}
                                    for label, name, *args in links]}


def refuse(what):
    return reply(f"Bạn không có quyền xem {what}. Hãy liên hệ người phụ trách nếu cần được phân công.")


def money(value):
    return f"{int(value):,}".replace(",", ".") + "đ"


def when(value):
    return f"{timezone.localtime(value):%H:%M %d/%m}"


def percent(part, whole):
    return f"{round(part * 100 / whole)}%" if whole else "chưa đủ dữ liệu để tính"


def in_period(queryset, field, period):
    if period:
        queryset = queryset.filter(**{f"{field}__gte": period.start, f"{field}__lt": period.end})
    return queryset


def label_of(period, default=""):
    return f" {period.label}" if period else default


# --- Phạm vi ---------------------------------------------------------------
def supervises_club(user):
    return any(PermissionEngine.authorize(user, code) for code in (
        "club.event.approve", "club.dept.supervise_ops", "club.overview.supervise"))


def official_departments():
    from organization.models import Department

    return list(Department.objects.filter(is_active=True, is_demo=False).order_by("display_order", "id"))


def departments_with(user, *codes):
    return [d for d in official_departments()
            if any(PermissionEngine.authorize(user, code, department=d) for code in codes)]


def department_scope(user, query, *codes):
    """(các Ban được xem, câu từ chối). Ban nêu tên trong câu thu hẹp phạm vi, không mở rộng."""
    named = find_department(query.text)
    allowed = official_departments() if supervises_club(user) else departments_with(user, *codes)
    if named:
        allowed = [d for d in allowed if d.pk == named.pk]
    if allowed:
        return allowed, None
    return [], refuse(f"dữ liệu này của {named.name}" if named else "dữ liệu tổng hợp của Ban")


def managed_event(user, query, duty):
    """Sự kiện được hỏi trong phạm vi người dùng phụ trách."""
    from events.access import events_for_duty
    from events.models import EventStatus

    mine = events_for_duty(user, duty).exclude(status__in=(EventStatus.DRAFT, EventStatus.CANCELLED))
    now = timezone.now()
    return (find_event(query.text, user, mine)
            or mine.filter(starts_at__gte=now).order_by("starts_at").first()
            or mine.order_by("-starts_at").first())


# --- Cá nhân ----------------------------------------------------------------
def my_tasks(user, query):
    """Công việc của chính người hỏi, theo khoảng thời gian hoặc chỉ việc quá hạn."""
    from operations.worklist import my_work

    if not (PermissionEngine.authorize(user, "club.event.view_internal") or getattr(user, "is_staff_btc", False)):
        return reply("Chức năng công việc chỉ dành cho thành viên và ban tổ chức.")
    period, items = query.period, my_work(user)
    late = [i for i in items if i.is_overdue]
    link = ("Mở trang việc của tôi", "organizing:my_tasks")
    if query.overdue:
        items, scope = late, " quá hạn"
    elif period:
        # Việc đã trễ vẫn phải làm nên luôn được nhắc cùng khoảng thời gian đang hỏi.
        items = [i for i in items if i.deadline and period.start <= i.deadline < period.end and not i.is_overdue]
        scope = f" đến hạn {period.label}"
        if not items:
            text = f"Bạn không có việc nào{scope}."
            if late and not period.is_past:
                text += f" Bạn còn {len(late)} việc đã quá hạn:\n" + "\n".join(map(_task_line, late[:MAX_ROWS]))
            return reply(text, link)
    else:
        scope = " chưa xong"
    if not items:
        return reply("Bạn không có việc nào quá hạn." if query.overdue else
                     "Bạn không còn việc nào chưa xong.", link)
    lines = [f"Bạn {'có' if period or query.overdue else 'còn'} {len(items)} việc{scope}:"]
    lines += map(_task_line, items[:MAX_ROWS])
    if len(items) > MAX_ROWS:
        lines.append(f"Còn {len(items) - MAX_ROWS} việc khác trong trang Công việc.")
    if late and not query.overdue:
        lines.append(f"\nTrong đó {len(late)} việc đã quá hạn." if not period else
                     f"\nNgoài ra bạn còn {len(late)} việc đã quá hạn.")
    return reply("\n".join(lines), link)


def _task_line(item):
    due = f", hạn {when(item.deadline)}" if item.deadline else ""
    scope = item.event_name or item.department_name or "Việc chung CLB"
    return f"• {item.title}{due}{' (QUÁ HẠN)' if item.is_overdue else ''}. {scope}"


def my_submissions(user, query):
    from operations.models import TaskSubmission

    rows = (TaskSubmission.objects.filter(submitted_by=user).select_related("task", "task__created_by")
            .order_by("-submitted_at")[:5])
    if not rows:
        return reply("Bạn chưa nộp bài cho nhiệm vụ nào.", ("Mở Công việc", "operations:task_list"))
    lines = ["Các bài bạn nộp gần đây:"]
    for row in rows:
        lines.append(f"• {row.task.title}, nộp {when(row.submitted_at)}: {row.task.get_workflow_status_display()}")
    lines.append("Mở nhiệm vụ để xem nhận xét và người nghiệm thu.")
    return reply("\n".join(lines), ("Mở Công việc", "operations:task_list"))


def my_practice(user, query):
    """Lịch tập của người hỏi trong khoảng thời gian được hỏi."""
    from .business_queries import query_my_practice

    period = query.period
    if not period:
        return query_my_practice(user)
    from programs.models import PracticeParticipant, PracticeSession, PracticeSessionStatus

    link = ("Mở lịch tập", "programs:training_practice_hub")
    own = in_period(PracticeParticipant.objects.filter(user=user).exclude(
        session__status=PracticeSessionStatus.CANCELLED), "session__starts_at", period)
    lines = [f"• {p.session.title}: {when(p.session.starts_at)} tại {p.session.location or 'CLB'}. "
             f"{p.get_response_status_display()}" for p in own.select_related("session").order_by("session__starts_at")]
    if lines:
        return reply(f"Lịch tập của bạn {period.label}:\n" + "\n".join(lines), link)
    text = f"Bạn không có buổi tập nào {period.label}."
    if PermissionEngine.authorize(user, "club.event.view_internal"):
        others = in_period(PracticeSession.objects.exclude(status=PracticeSessionStatus.CANCELLED),
                           "starts_at", period).order_by("starts_at")[:5]
        if others:
            text += "\nCác buổi tập khác của CLB:\n" + "\n".join(
                f"• {s.title}: {when(s.starts_at)} tại {s.location or 'CLB'}" for s in others)
    return reply(text, link)


def my_schedule(user, query):
    """Lịch gộp: việc đến hạn, buổi tập, sự kiện có vé hoặc được phân công."""
    from events.models import Event, EventStatus
    from operations.worklist import my_work
    from programs.models import PracticeParticipant, PracticeSessionStatus
    from registrations.models import TicketStatus

    from .understanding import parse_period

    period = query.period or parse_period("tuần này")
    rows = [(i.deadline, f"Hạn việc: {i.title}") for i in my_work(user, start=period.start, end=period.end)]
    practice = in_period(PracticeParticipant.objects.filter(user=user).exclude(
        session__status=PracticeSessionStatus.CANCELLED), "session__starts_at", period)
    rows += [(p.session.starts_at, f"Buổi tập: {p.session.title} tại {p.session.location or 'CLB'}")
             for p in practice.select_related("session")]
    events = in_period(Event.objects.exclude(status__in=(EventStatus.DRAFT, EventStatus.CANCELLED)), "starts_at", period)
    events = events.filter(Q(staff__user=user) | Q(tickets__user=user, tickets__status__in=(
        TicketStatus.PENDING, TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN))).distinct()
    rows += [(e.starts_at, f"Sự kiện: {e.name} tại {e.location}") for e in events]
    if not rows:
        return reply(f"Bạn chưa có lịch nào {period.label}.", ("Mở Lịch", "events:calendar"))
    rows.sort(key=lambda r: r[0])
    return reply(f"Lịch của bạn {period.label}:\n" + "\n".join(f"• {when(t)}: {text}" for t, text in rows[:12]),
                 ("Mở Lịch", "events:calendar"))


def _attendance(user, period):
    from operations.models import CheckinStatus, EventAttendance
    from programs.models import PracticeParticipant, PracticeResponseStatus

    now = timezone.now()
    events = Counter(in_period(EventAttendance.objects.filter(
        user=user, club_event__event__starts_at__lt=now), "club_event__event__starts_at", period)
        .values_list("checkin_status", flat=True))
    practice = Counter(in_period(PracticeParticipant.objects.filter(
        user=user, session__starts_at__lt=now), "session__starts_at", period)
        .values_list("response_status", flat=True))
    return {"events": sum(events.values()), "present": events[CheckinStatus.PRESENT] + events[CheckinStatus.LATE],
            "late": events[CheckinStatus.LATE], "absent": events[CheckinStatus.NO_SHOW],
            "practice": sum(practice.values()), "attended": practice[PracticeResponseStatus.ATTENDED],
            "missed": practice[PracticeResponseStatus.ABSENT]}


def my_attendance(user, query):
    data = _attendance(user, query.period)
    scope = label_of(query.period, " tính đến nay")
    if not data["events"] and not data["practice"]:
        return reply(f"Chưa có dữ liệu điểm danh của bạn{scope}.", ("Xem Đánh giá", "evaluations:hub"))
    return reply(
        f"Chuyên cần của bạn{scope}:\n"
        f"• Sự kiện: có mặt {data['present']}/{data['events']} (đi trễ {data['late']}, vắng {data['absent']})\n"
        f"• Buổi tập: có mặt {data['attended']}/{data['practice']} (vắng {data['missed']})\n"
        "Nếu thấy ghi sai, hãy báo người điểm danh của buổi đó.",
        ("Xem Đánh giá", "evaluations:hub"))


def my_activity(user, query):
    from programs.models import TrainingEnrollment

    data = _attendance(user, query.period)
    courses = in_period(TrainingEnrollment.objects.filter(user=user), "enrolled_at", query.period).count()
    return reply(
        f"Hoạt động của bạn{label_of(query.period, ' tính đến nay')}: có mặt ở {data['present']} sự kiện, "
        f"{data['attended']} buổi tập và ghi danh {courses} khóa đào tạo.", ("Mở Lịch", "events:calendar"))


def my_discipline(user, query):
    from operations.models import DisciplineCase, DisciplineStatus

    cases = DisciplineCase.objects.filter(target_user=user).exclude(
        status=DisciplineStatus.EXEMPTED_DISMISSED).order_by("-created_at")[:3]
    if not cases:
        return reply("Bạn không có cảnh báo hay hồ sơ kỷ luật nào.")
    lines = ["Các cảnh báo của bạn:"]
    lines += [f"• {c.get_trigger_type_display()} ({c.violation_count}/{c.threshold_applied} lần): "
              f"{c.get_status_display()}" for c in cases]
    lines.append("Nếu không đồng ý, bạn có thể gửi khiếu nại kèm lý do trong mục Kỷ luật.")
    return reply("\n".join(lines), ("Mở mục Kỷ luật", "operations:discipline_center"))


def my_permissions(user, query):
    context = PermissionEngine.summarize_actor_context(user)
    lines = []
    for item in context["appointments"]:
        scope = item["department_name"] or "Toàn CLB"
        until = _until(item["ends_at"], "nhiệm kỳ đến")
        lines.append(f"• {item['position_name']}, {scope}{until}")
    grants = PermissionEngine.get_active_grants(user)
    lines += [f"• Được giao: {g.get_bundle_code_display()}, {g.department.name if g.department_id else 'Toàn CLB'}"
              + (f", hết hạn {when(g.expires_at)}" if g.expires_at else ", không đặt ngày hết hạn") for g in grants]
    duties = user.event_duties.select_related("event").filter(event__starts_at__gte=timezone.now())[:5]
    lines += [f"• {d.get_duty_display()} tại {d.event.name}" for d in duties]
    if context["is_server_admin"]:
        lines.insert(0, "• Quản trị kỹ thuật hệ thống")
    if not lines:
        lines = ["• Chưa có chức vụ hay quyền được giao thêm. Bạn dùng quyền của "
                 + ("thành viên" if context["club_status"] == "ACTIVE" else "khách") + "."]
    return reply("Chức vụ và quyền đang có hiệu lực của bạn:\n" + "\n".join(lines))


def _until(value, words):
    from django.utils.dateparse import parse_datetime

    return f", {words} {timezone.localtime(parse_datetime(value)):%d/%m/%Y}" if value else ""


# --- Ban ---------------------------------------------------------------------
def department_tasks(user, query):
    """Tình hình công việc của Ban hoặc toàn CLB, trong phạm vi người hỏi được giám sát."""
    from operations.worklist import department_work

    whole_club = bool(re.search(r"\b(?:toan clb|toan cau lac bo|ca clb|cac ban)\b", query.text))
    if whole_club and not supervises_club(user):
        return refuse("tổng hợp công việc toàn CLB")
    departments, denied = department_scope(user, query, "dept.task.view_all", "dept.task.assign",
                                           *(() if whole_club else ("dept.progress.view_summary",)))
    if denied:
        return denied
    if not find_department(query.text) and not supervises_club(user):
        own = PermissionEngine.get_active_department_ids(user) | {
            a.department_id for a in PermissionEngine.get_active_appointments(user)}
        departments = [d for d in departments if d.pk in own]
        if not departments:
            return refuse("tổng hợp công việc của Ban")
    period = query.period
    lines = []
    for department in departments:
        items = department_work(department, start=period and period.start, end=period and period.end)
        late = [i for i in items if i.is_overdue]
        done = sum(i.is_done for i in items)
        lines.append(f"• {department.name}: {len(items)} việc, xong {done}, đang mở {len(items) - done}, "
                     f"quá hạn {len(late)}")
        detailed = len(departments) == 1 and any(PermissionEngine.authorize(
            user, code, department=department) for code in ("dept.task.view_all", "dept.task.assign"))
        if detailed:
            shown = late if query.overdue else [i for i in items if not i.is_done]
            lines += [f"   - {i.title}{f', hạn {when(i.deadline)}' if i.deadline else ''}"
                      f"{' (QUÁ HẠN)' if i.is_overdue else ''}" for i in shown[:5]]
    return reply(f"Công việc{label_of(period, ' hiện tại')}:\n" + "\n".join(lines),
                 ("Mở Công việc", "operations:task_list"))


def department_workload(user, query):
    """Số việc đang mở của từng thành viên, để biết ai đang nhiều việc và ai còn rảnh."""
    from operations.worklist import CLOSED, club_tasks, legacy_tasks

    departments, denied = department_scope(user, query, "dept.task.view_all", "dept.task.assign")
    if denied:
        return denied
    counts, names = Counter(), {}
    for source, field in ((club_tasks().exclude(workflow_status__in=CLOSED).filter(
            department__in=departments, assignees__is_active=True), "assignees__user"),
            (legacy_tasks().exclude(status="DONE").filter(
                department__canonical__in=departments, assignee__isnull=False), "assignee")):
        for pk, name, total in source.values_list(field, f"{field}__full_name").annotate(n=Count("id", distinct=True)):
            counts[pk] += total
            names[pk] = name
    from organization.models import DepartmentMembership, DeptMembershipStatus
    for pk, name in DepartmentMembership.objects.filter(
            department__in=departments, status=DeptMembershipStatus.ACTIVE).values_list("user_id", "user__full_name"):
        counts.setdefault(pk, 0)
        names.setdefault(pk, name)
    if not counts:
        return reply("Chưa có thành viên hoặc việc đang mở trong phạm vi bạn phụ trách.")
    least = re.search(r"\b(?:it viec|ranh|it nhat)\b", query.text)
    order = sorted(counts.items(), key=lambda r: (r[1] if least else -r[1], names[r[0]]))
    title = "Ít việc đang mở nhất" if least else "Nhiều việc đang mở nhất"
    return reply(f"{title} ({', '.join(d.name for d in departments)}):\n"
                 + "\n".join(f"• {names[pk]}: {total} việc" for pk, total in order[:5])
                 + "\nSố việc không phản ánh hết độ khó. Hãy hỏi lại trước khi giao thêm.",
                 ("Mở Công việc", "operations:task_list"))


def find_skill(user, query):
    """Tìm thành viên có kỹ năng được hỏi trong các Ban người hỏi được xem."""
    from organization.models import DeptMembershipStatus, SkillVerificationStatus, UserSkill

    if not PermissionEngine.authorize(user, "club.event.view_internal"):
        return refuse("kỹ năng của thành viên")
    departments, denied = department_scope(user, query, "dept.roster.view")
    if denied:
        return denied
    from .router import prepare_query

    words = set(query.text.split())
    synonyms = {"dung": "chinh sua", "danh": "choi", "quay": "video"}
    words |= {part for word in words for part in synonyms.get(word, "").split()}
    rows = (UserSkill.objects.exclude(verification_status=SkillVerificationStatus.REJECTED).filter(
        user__department_memberships__department__in=departments,
        user__department_memberships__status=DeptMembershipStatus.ACTIVE)
        .select_related("user", "skill").distinct().order_by("-verification_status", "user__full_name"))
    generic = {"ky", "nang", "ban", "trong", "biet", "choi", "va", "hoac", "lam", "nhac"}
    found = [r for r in rows if (set(prepare_query(r.skill.name).split()) - generic) & words]
    link = ("Mở Câu lạc bộ", "organization:workspace_home")
    if not found:
        return reply("Chưa có thành viên nào khai kỹ năng này trong phạm vi bạn được xem.", link)
    return reply("Thành viên có kỹ năng phù hợp:\n" + "\n".join(
        f"• {r.user.full_name}: {r.skill.name}, {r.get_proficiency_display()} ({r.get_verification_status_display()})"
        for r in found[:MAX_ROWS]), link)


def review_queue(user, query):
    from operations.models import ClubTask, ExtensionStatus, TaskExtensionRequest, TaskWorkflowStatus

    named = find_department(query.text)
    departments = [d for d in departments_with(user, "dept.task.approve") if not named or d.pk == named.pk]
    if not departments:
        return refuse("bài nộp chờ nghiệm thu")
    waiting = ClubTask.objects.filter(department__in=departments, workflow_status__in=(
        TaskWorkflowStatus.SUBMITTED, TaskWorkflowStatus.UNDER_REVIEW)).order_by("deadline")
    extensions = TaskExtensionRequest.objects.filter(
        task__department__in=departments, status=ExtensionStatus.PENDING).count()
    lines = [f"Có {waiting.count()} bài nộp chờ nghiệm thu và {extensions} yêu cầu gia hạn chờ xử lý."]
    lines += [f"• {t.title}" for t in waiting[:MAX_ROWS]]
    return reply("\n".join(lines), ("Mở Công việc", "operations:task_list"))


def department_attendance(user, query):
    """Tỷ lệ chuyên cần của Ban, hoặc danh sách người vắng nhiều."""
    from operations.models import CheckinStatus, EventAttendance

    departments, denied = department_scope(user, query, "dept.task.view_all", "dept.evaluation.propose")
    if denied:
        return denied
    rows = in_period(EventAttendance.objects.filter(
        user__department_memberships__department__in=departments,
        user__department_memberships__status="ACTIVE",
        club_event__event__starts_at__lt=timezone.now()), "club_event__event__starts_at", query.period).distinct()
    present = rows.filter(checkin_status__in=(CheckinStatus.PRESENT, CheckinStatus.LATE)).count()
    absent = rows.filter(checkin_status=CheckinStatus.NO_SHOW)
    total = rows.count()
    names = ", ".join(d.name for d in departments)
    if not total:
        return reply(f"Chưa có lượt điểm danh sự kiện nào của {names}{label_of(query.period)}.")
    text = (f"Chuyên cần sự kiện của {names}{label_of(query.period)}: có mặt {present}/{total} lượt "
            f"({percent(present, total)}), vắng {absent.count()} lượt.")
    if re.search(r"\b(?:ai|nguoi nao|thanh vien nao)\b", query.text):
        often = absent.values_list("user__full_name").annotate(n=Count("id", distinct=True)).order_by("-n")[:5]
        text += "".join(f"\n• {name}: vắng {n} lượt" for name, n in often)
    return reply(text)


# --- Câu lạc bộ --------------------------------------------------------------
def club_overview(user, query):
    from .business_queries import query_club_analytics

    return query_club_analytics(user)


def compare_departments(user, query):
    from operations.worklist import department_work

    if not supervises_club(user):
        return refuse("so sánh giữa các Ban")
    rows = []
    for department in official_departments():
        items = department_work(department, start=query.period and query.period.start,
                                end=query.period and query.period.end)
        done, late = sum(i.is_done for i in items), sum(i.is_overdue for i in items)
        rows.append((late, len(items) and done / len(items), department.name, len(items), done))
    slow = re.search(r"\b(?:cham|qua han|tre|kem)\b", query.text)
    rows.sort(key=lambda r: (-r[0], r[1]) if slow else (-r[1], r[0]))
    return reply(f"Kết quả công việc theo Ban{label_of(query.period, ' tính đến nay')}:\n" + "\n".join(
        f"• {name}: xong {done}/{total} ({percent(done, total)}), quá hạn {late}" for late, _, name, total, done in rows)
        + "\nSố liệu chỉ phản ánh việc đã ghi trên hệ thống.", ("Mở Công việc", "operations:task_list"))


def club_risks(user, query):
    """Các điểm cần xử lý ở cấp CLB: việc trễ, đề xuất, đơn ứng tuyển và phiếu quỹ chờ duyệt."""
    from finance.models import FinancialTransaction, TransactionStatus
    from operations.models import ClubTask
    from operations.worklist import CLOSED, club_tasks, legacy_tasks
    from programs.models import DepartmentProposal, ProposalStatus
    from recruitment.models import Application, ApplicationStatus

    if not supervises_club(user):
        return refuse("các vấn đề cấp CLB")
    now = timezone.now()
    late = (club_tasks().exclude(workflow_status__in=CLOSED).filter(deadline__lt=now).count()
            + legacy_tasks().exclude(status="DONE").filter(deadline__lt=now).count())
    rows = [
        (late, "việc quá hạn"),
        (ClubTask.objects.filter(reassignment_needed=True).exclude(workflow_status__in=CLOSED).count(), "việc cần giao lại người"),
        (DepartmentProposal.objects.filter(status__in=(ProposalStatus.SUBMITTED, ProposalStatus.UNDER_REVIEW)).count(), "đề xuất chờ duyệt"),
        (Application.objects.filter(status=ApplicationStatus.PENDING).count(), "hồ sơ ứng tuyển chờ duyệt"),
    ]
    from finance.services import can_view_club_finance
    if can_view_club_finance(user):
        rows.append((FinancialTransaction.objects.filter(status=TransactionStatus.PENDING_APPROVAL).count(), "phiếu quỹ chờ duyệt"))
    rows = [(n, text) for n, text in rows if n]
    if not rows:
        return reply("Hiện không có việc quá hạn, đề xuất hay hồ sơ nào đang chờ xử lý.")
    return reply("Các điểm cần xử lý:\n" + "\n".join(f"• {n} {text}" for n, text in rows),
                 ("Mở Công việc", "operations:task_list"), ("Mở Đề xuất", "programs:proposal_hub"))


def proposals(user, query):
    from programs.models import DepartmentProposal, ProposalStatus

    if not PermissionEngine.authorize(user, "club.event.view_internal"):
        return refuse("đề xuất nội bộ")
    rows = DepartmentProposal.objects.exclude(status=ProposalStatus.DRAFT).select_related("department")
    if not supervises_club(user) and not PermissionEngine.authorize(user, "club.proposal.review_comment"):
        rows = rows.filter(Q(proposer=user) | Q(department__in=departments_with(user, "dept.proposal.submit_to_bcn")))
    waiting = rows.filter(status__in=(ProposalStatus.SUBMITTED, ProposalStatus.UNDER_REVIEW)).order_by("submitted_at")
    lines = [f"Có {waiting.count()} đề xuất đang chờ duyệt trong phạm vi bạn được xem."]
    lines += [f"• {p.title}, {p.department.name}: {p.get_status_display()}" for p in waiting[:MAX_ROWS]]
    return reply("\n".join(lines), ("Mở Đề xuất", "programs:proposal_hub"))


def compare_events(user, query):
    """So sánh các sự kiện đã diễn ra theo lượng khách, tỷ lệ check-in hoặc điểm đánh giá."""
    from events.access import events_for_duty
    from events.models import EventDuty, EventStatus

    events = events_for_duty(user, EventDuty.MANAGER)
    if PermissionEngine.authorize(user, "club.overview.supervise"):
        events = type(events.model()).objects.all()
    events = in_period(events.exclude(status__in=(EventStatus.DRAFT, EventStatus.CANCELLED)), "starts_at", query.period)
    events = events.filter(starts_at__lt=timezone.now()).annotate(
        sold=Count("tickets", filter=~Q(tickets__status="CANCELLED"), distinct=True),
        came=Count("tickets", filter=Q(tickets__status="CHECKED_IN"), distinct=True),
        rating=Avg("feedbacks__rating"))
    rows = list(events.order_by("-starts_at")[:50])
    if not rows:
        return refuse("so sánh sự kiện") if not events_for_duty(user, EventDuty.MANAGER).exists() \
            and not supervises_club(user) else reply(f"Chưa có sự kiện nào đã diễn ra{label_of(query.period)}.")
    if "danh gia" in query.text:
        key, name = (lambda e: e.rating or 0), "điểm đánh giá"
    elif "check in" in query.text:
        key, name = (lambda e: e.came / e.sold if e.sold else 0), "tỷ lệ check-in"
    else:
        key, name = (lambda e: e.came or e.sold), "lượng khách"
    rows.sort(key=key, reverse=not re.search(r"\b(?:thap|it|kem)\b", query.text))
    return reply(f"Sự kiện{label_of(query.period, ' đã diễn ra')}, xếp theo {name}:\n" + "\n".join(
        f"• {e.name}: {e.sold} vé, check-in {percent(e.came, e.sold)}, "
        + (f"{e.rating:.1f}/5 sao" if e.rating else "chưa có đánh giá") for e in rows[:5]),
        ("Xem Sự kiện", "events:list"))


def terms(user, query):
    """Nhiệm kỳ sắp hết trong 60 ngày, hoặc các vị trí chủ chốt đang trống."""
    from organization.models import Appointment, PositionCode

    if not supervises_club(user):
        return refuse("nhiệm kỳ của cán bộ CLB")
    now = timezone.now()
    active = Appointment.objects.filter(is_active=True, ended_at__isnull=True, started_at__lte=now).filter(
        Q(ends_at__isnull=True) | Q(ends_at__gt=now)).select_related("user", "position", "department")
    if re.search(r"\b(?:trong|thieu)\b", query.text):
        taken = set(active.values_list("position__code", "department_id"))
        empty = [f"• Trưởng ban, {d.name}" for d in official_departments() if (PositionCode.DEPT_HEAD, d.pk) not in taken]
        codes = {code for code, _ in taken}
        empty += [f"• {code.label}" for code in (PositionCode.CHAIRMAN, PositionCode.VICE_CHAIRMAN) if code not in codes]
        return reply("Vị trí đang trống:\n" + "\n".join(empty) if empty else "Không có vị trí chủ chốt nào đang trống.")
    soon = active.filter(ends_at__isnull=False).order_by("ends_at")
    ending = soon.filter(ends_at__lte=now + timezone.timedelta(days=60))
    lines = [f"Có {ending.count()} chức vụ hết nhiệm kỳ trong 60 ngày tới."]
    lines += [f"• {a.position.name}{', ' + a.department.name if a.department_id else ''}: {a.user.full_name}, "
              f"đến {timezone.localtime(a.ends_at):%d/%m/%Y}" for a in (ending or soon)[:MAX_ROWS]]
    return reply("\n".join(lines))


def recruitment_report(user, query):
    """Số liệu đợt tuyển: số đơn theo trạng thái, theo Ban và tỷ lệ đạt."""
    from recruitment.models import Application, ApplicationStatus, RecruitmentRound

    allowed = departments_with(user, "dept.member.screen")
    club_wide = supervises_club(user) or PermissionEngine.authorize(user, "club.member.approve")
    if not allowed and not club_wide:
        return refuse("số liệu tuyển thành viên")
    latest = RecruitmentRound.current() or RecruitmentRound.objects.filter(
        opens_at__lte=timezone.now()).order_by("-opens_at").first()
    if not latest:
        return reply("Chưa có đợt tuyển nào để thống kê.")
    rows = Application.objects.filter(round=latest)
    if not club_wide:
        rows = rows.filter(department__canonical__in=allowed)
    count = Counter(rows.values_list("status", flat=True))
    decided = count[ApplicationStatus.ACCEPTED] + count[ApplicationStatus.REJECTED]
    lines = [f"Đợt '{latest.name}' có {sum(count.values())} hồ sơ: chờ duyệt {count[ApplicationStatus.PENDING]}, "
             f"phỏng vấn {count[ApplicationStatus.INTERVIEW]}, đạt {count[ApplicationStatus.ACCEPTED]}, "
             f"không đạt {count[ApplicationStatus.REJECTED]}. "
             f"Tỷ lệ đạt trên hồ sơ đã có kết quả: {percent(count[ApplicationStatus.ACCEPTED], decided)}."]
    lines += [f"• {name}: {n} hồ sơ" for name, n in
              rows.values_list("department__name").annotate(n=Count("id")).order_by("-n")]
    return reply("\n".join(lines), ("Mở Duyệt hồ sơ", "recruitment:review_list"))


def goals(user, query):
    if not supervises_club(user):
        return refuse("mục tiêu của CLB")
    result = compare_departments(user, query)
    result["text"] = "Hệ thống chưa có mục Mục tiêu riêng, nên mình dùng tiến độ công việc của các Ban.\n" + result["text"]
    return result


def member_attention(user, query):
    return department_attendance(user, query)


# --- Sự kiện phụ trách ---------------------------------------------------------
def event_sales(user, query):
    from events.models import EventDuty

    event = managed_event(user, query, EventDuty.PAYMENT) or managed_event(user, query, EventDuty.MANAGER)
    if not event:
        return refuse("số liệu bán vé")
    types = list(event.ticket_types.all())
    sold, quota = sum(t.sold for t in types), sum(t.quota for t in types)
    from events.services import budget_summary
    lines = [f"{event.name} đã bán {sold}/{quota} vé ({percent(sold, quota)})."]
    lines += [f"• {t.name}: {t.sold}/{t.quota}" for t in types]
    data = budget_summary(event)
    lines.append(f"Tiền vé đã thu: {money(data['ticket_income'])}. Đang chờ thanh toán: {money(data['pending_income'])}.")
    return reply("\n".join(lines), ("Mở sự kiện", "events:detail", event.pk))


def event_pending(user, query):
    from events.access import events_for_duty
    from events.models import EventDuty
    from registrations.models import Ticket, TicketStatus

    events = events_for_duty(user, EventDuty.PAYMENT)
    if not events.exists():
        return refuse("đơn chờ thanh toán")
    rows = Ticket.objects.filter(event__in=events, status=TicketStatus.PENDING)
    named = find_event(query.text, user, events)
    rows = rows.filter(event=named) if named else rows
    claimed = rows.filter(payment_claimed_at__isnull=False).count()
    lines = [f"Có {rows.count()} vé chưa thanh toán xong, trong đó {claimed} vé khách đã báo chuyển khoản và chờ đối soát."]
    lines += [f"• {name}: {n} vé" for name, n in rows.values_list("event__name").annotate(n=Count("id")).order_by("-n")[:5]]
    return reply("\n".join(lines))


def event_checkin(user, query):
    from events.models import EventDuty
    from registrations.models import TicketStatus

    event = managed_event(user, query, EventDuty.CHECKIN)
    if not event:
        return refuse("số liệu check-in")
    came = event.tickets.filter(status=TicketStatus.CHECKED_IN).count()
    total = came + event.tickets.filter(status=TicketStatus.CONFIRMED).count()
    if not total:
        return reply(f"{event.name} chưa có vé nào được xác nhận nên chưa tính được tỷ lệ check-in.")
    return reply(f"{event.name}: {came}/{total} khách đã check-in ({percent(came, total)}). "
                 f"{'Vắng mặt' if event.starts_at < timezone.now() else 'Chưa đến'}: {total - came}.",
                 ("Mở sự kiện", "events:detail", event.pk))


def event_feedback(user, query):
    """Tổng hợp phản hồi của khách về một sự kiện; nội dung được lược thông tin riêng trước khi hiện."""
    from events.models import EventDuty
    from feedback.models import Feedback

    event = managed_event(user, query, EventDuty.MANAGER)
    if not event:
        return refuse("phản hồi của khán giả")
    if not event.feedbacks.exists():
        latest = Feedback.objects.filter(event__in=type(event).objects.filter(pk=event.pk)).first()
        if latest is None:
            from events.access import events_for_duty
            event = events_for_duty(user, EventDuty.MANAGER).filter(
                feedbacks__isnull=False).order_by("-starts_at").first() or event
    stats = event.feedbacks.aggregate(avg=Avg("rating"), n=Count("id"), low=Count("id", filter=Q(rating__lte=2)))
    if not stats["n"]:
        return reply(f"{event.name} chưa có phản hồi nào.")
    from .privacy import redact, sanitize_untrusted_input
    lines = [f"{event.name}: {stats['avg']:.1f}/5 sao từ {stats['n']} phản hồi, {stats['low']} phản hồi từ 2 sao trở xuống."]
    notes = event.feedbacks.exclude(content="").order_by("rating", "-created_at").values_list("rating", "content")[:3]
    lines += [f"• {rating} sao: {sanitize_untrusted_input(redact(' '.join(content.split())[:140]))}" for rating, content in notes]
    return reply("\n".join(lines), ("Mở sự kiện", "events:detail", event.pk))


def event_result(user, query):
    """Thu, chi và lãi lỗ của một sự kiện so với ngân sách."""
    from events.models import EventDuty
    from events.services import budget_summary
    from finance.services import can_view_club_finance

    from .understanding import visible_events

    if can_view_club_finance(user):
        events = visible_events(user)
        event = find_event(query.text, user, events) or events.filter(
            starts_at__lt=timezone.now()).order_by("-starts_at").first()
    else:
        event = managed_event(user, query, EventDuty.MANAGER)
    if not event:
        return refuse("thu chi của sự kiện") if not can_view_club_finance(user) else reply("Chưa có sự kiện nào để tính thu chi.")
    data = budget_summary(event)
    balance = data["income"] - data["spent"]
    state = "đang lãi" if balance > 0 else "đang lỗ" if balance < 0 else "hòa vốn"
    text = (f"{event.name} {state} {money(abs(balance)) if balance else ''}".rstrip()
            + f". Thu {money(data['income'])}, chi {money(data['spent'])}.")
    if event.budget:
        left = event.budget - data["spent"]
        text += f" Ngân sách {money(event.budget)}, " + (f"còn {money(left)}." if left >= 0 else f"vượt {money(-left)}.")
    else:
        text += " Sự kiện chưa đặt ngân sách."
    if data["refund_pending"]:
        text += f" Còn {money(data['refund_pending'])} chờ hoàn cho khách."
    return reply(text, ("Mở sự kiện", "events:detail", event.pk))


# --- Tài chính -------------------------------------------------------------------
def fund_summary(user, query):
    """Số dư và thu chi của quỹ CLB, chỉ dành cho người được xem tài chính."""
    from .business_queries import query_finance_summary

    result = query_finance_summary(user)
    from finance.services import can_view_club_finance
    if not query.period or not can_view_club_finance(user):
        return result
    from django.db.models import Sum

    from finance.models import AdjustmentDirection, FinancialTransaction, TransactionStatus, TransactionType
    credit = Q(tx_type=TransactionType.INCOME) | Q(tx_type=TransactionType.ADJUSTMENT,
                                                   adjustment_direction=AdjustmentDirection.CREDIT)
    start = timezone.localtime(query.period.start).date()
    end = timezone.localtime(query.period.end - timezone.timedelta(seconds=1)).date()
    rows = FinancialTransaction.objects.filter(
        status=TransactionStatus.CONFIRMED, transaction_date__range=(start, end)).aggregate(
        income=Sum("amount", filter=credit, default=0), spent=Sum("amount", filter=~credit, default=0), n=Count("id"))
    result["text"] = (f"Sổ quỹ {query.period.label}: thu {money(rows['income'])}, chi {money(rows['spent'])} "
                      f"trong {rows['n']} phiếu đã duyệt.\n" + result["text"])
    return result


def finance_approvals(user, query):
    """Phiếu quỹ và yêu cầu hoàn tiền đang chờ duyệt."""
    from finance.models import FinancialTransaction, TransactionStatus
    from finance.services import can_view_club_finance
    from registrations.models import RefundStatus
    from registrations.payments import refunds_for

    refunds = refunds_for(user).exclude(status__in=(RefundStatus.DONE, RefundStatus.REJECTED)) \
        if getattr(user, "is_authenticated", False) else None
    open_refunds = refunds.count() if refunds is not None else 0
    if not can_view_club_finance(user) and not open_refunds:
        return refuse("các khoản chờ duyệt")
    lines = []
    if can_view_club_finance(user):
        rows = FinancialTransaction.objects.filter(status=TransactionStatus.PENDING_APPROVAL).order_by("created_at")
        lines.append(f"Có {rows.count()} phiếu quỹ đang chờ duyệt.")
        lines += [f"• {t.tx_code}: {t.title}, {money(t.amount)}"
                  + (" (bạn lập phiếu này nên người khác phải duyệt)" if t.created_by_id == user.pk else "")
                  for t in rows[:MAX_ROWS]]
    lines.append(f"Có {open_refunds} yêu cầu hoàn tiền chưa xong.")
    return reply("\n".join(lines), ("Mở Tài chính", "finance:hub"))


# --- Quản trị kỹ thuật -------------------------------------------------------------
def system_status(user, query):
    """Tình trạng hệ thống dành cho quản trị viên; phần nào web không đọc được thì nói rõ là không biết."""
    if not getattr(user, "is_server_admin", False):
        return refuse("tình trạng kỹ thuật của hệ thống")
    from django.contrib.auth import get_user_model

    from accounts.models import AccountStatus
    from .models import AIInteractionLog, FeedbackRating

    if re.search(r"\botp\b", query.text):
        from accounts.services import otp_ttl_text
        return reply("Kiểm tra lần lượt: cấu hình gửi thư, thư rác của người nhận, địa chỉ nhập sai và thời gian chờ gửi lại. "
                     f"Mã có hiệu lực trong {otp_ttl_text()}. Nhật ký hệ thống ghi lần gửi lỗi, không ghi mã.")
    if re.search(r"\b(?:tra loi sai|kmg ai|chatbot)\b", query.text):
        bad = AIInteractionLog.objects.filter(feedback=FeedbackRating.DOWN)
        unknown = AIInteractionLog.objects.filter(intent="unknown").count()
        return reply(f"Có {bad.count()} câu trả lời bị đánh giá chưa đúng và {unknown} câu KMG AI chưa hiểu.",
                     ("Mở AI Studio", "aiassist:studio"))
    if re.search(r"\b(?:sao luu|backup|scheduler|lich chay|tac vu dinh ky)\b", query.text):
        return reply("Trang web không đọc trực tiếp trạng thái sao lưu và tác vụ định kỳ. "
                     "Hãy chạy CHECK_KMG_HEALTH trên máy chủ để xem lần chạy gần nhất.")
    users = get_user_model().objects
    locked = users.filter(Q(account_status=AccountStatus.LOCKED) | Q(is_locked=True)).count()
    if "tai khoan" in query.text:
        return reply(f"Có {locked} tài khoản đang bị khóa trên tổng số {users.count()} tài khoản.")
    return reply(f"Máy chủ web và cơ sở dữ liệu đang trả lời. Có {users.count()} tài khoản, {locked} đang bị khóa. "
                 "Để kiểm tra Redis, đường truyền và sao lưu, hãy chạy CHECK_KMG_HEALTH trên máy chủ.")


# --- Hướng dẫn thao tác --------------------------------------------------------------
GUIDES = {
    "transfer": ("Để đổi Ban, mở trang Câu lạc bộ, chọn Đề nghị chuyển Ban, ghi Ban muốn đến và lý do. "
                 "Ban chính của bạn chỉ thay đổi sau khi được duyệt. Bạn cũng có thể sinh hoạt thêm ở một Ban khác "
                 "mà vẫn giữ Ban chính.", ("Mở Câu lạc bộ", "organization:workspace_home")),
    "extension": ("Mở nhiệm vụ trong Công việc rồi chọn Xin gia hạn, ghi hạn mới và lý do. Hạn cũ vẫn áp dụng cho "
                  "đến khi người giao việc đồng ý.", ("Mở Công việc", "operations:task_list")),
    "absence": ("Với buổi tập, mở lịch tập và báo vắng kèm lý do. Với sự kiện CLB, mở sự kiện rồi chọn không tham gia "
                "và ghi lý do để được xét miễn. Hãy báo sớm để nhóm sắp xếp người thay.",
                ("Mở lịch tập", "programs:training_practice_hub"), ("Sự kiện CLB", "operations:event_hub")),
    "appeal": ("Với phiếu đánh giá, mở phiếu của bạn và gửi phản hồi trước hạn. Với kết quả nghiệm thu hoặc kỷ luật, "
               "gửi khiếu nại kèm lý do và minh chứng. Người ra quyết định ban đầu không tự xét khiếu nại đó.",
               ("Mở Đánh giá", "evaluations:hub"), ("Mở Kỷ luật", "operations:discipline_center")),
    "skill": ("Khai kỹ năng và mức độ trong hồ sơ của bạn, thêm liên kết minh chứng nếu có. Trưởng ban hoặc người được "
              "giao xác minh sẽ kiểm tra. Bạn không thể tự xác minh kỹ năng của mình.", ("Mở Hồ sơ", "accounts:profile")),
    "application": ("Đơn đã nộp không sửa trực tiếp được. Khi đơn còn chờ duyệt, bạn có thể rút đơn trong Đơn của tôi "
                    "hoặc nhắn Ban tuyển để bổ sung thông tin.", ("Đơn của tôi", "recruitment:my_application")),
    "finance": ("Phiếu quỹ do một người lập và một người khác duyệt. Người lập không tự duyệt phiếu của mình. Phiếu đã "
                "xác nhận không sửa hay xóa được, hãy lập phiếu điều chỉnh trỏ về phiếu gốc và chờ duyệt.",
                ("Mở Tài chính", "finance:hub")),
    "checkin_error": ("Nếu vé báo đã check-in, đừng cho vào lần thứ hai. Hãy xem giờ check-in trước đó, hỏi người đi cùng "
                      "và báo người phụ trách sự kiện. Nếu mã không quét được, nhập tay mã 12 ký tự trên vé.",),
    "suggestion": ("Bạn có thể gửi góp ý trong mục Đề xuất, hoặc nhắn người phụ trách sự kiện. Cố vấn ghi nhận xét "
                   "trực tiếp trên đề xuất.", ("Mở Đề xuất", "programs:proposal_hub")),
    "document": ("Mỗi tài liệu có danh sách được xem riêng theo Ban, chức vụ hoặc từng người. Nếu cần, hãy nhắn Trưởng ban "
                 "sở hữu tài liệu và nêu lý do. KMG AI không mở tài liệu thay bạn.", ("Mở Tài nguyên", "programs:document_vault")),
    "ai_stale": ("Hãy bấm Chưa đúng dưới câu trả lời và ghi ngắn điều cần sửa. Người quản lý AI cập nhật mục tương ứng "
                 "trong Kho tri thức, câu trả lời mới có hiệu lực ngay sau khi được duyệt.",),
}


def guide_reply(name, user):
    text, *links = GUIDES[name]
    signed = bool(user and getattr(user, "is_authenticated", False))
    return reply(text, *(links if signed else [("Đăng nhập", "accounts:login")] if links else []))


GUIDE_PATTERNS = (
    ("transfer", r"(?:doi|chuyen|(?<!vua )roi)(?: sang| qua)? (?:sang )?(?:mot )?ban(?: khac| truyen thong| ky thuat| chuyen mon)?\b(?! be)|"
                 r"chuyen ban|(?:them|hai|nhieu) (?:mot )?ban (?:nua|khac)|kiem nhiem"),
    ("extension", r"gia han|(?:lui|doi|keo dai|them) (?:han|deadline|thoi gian)|(?:lui|doi) .{0,12}(?:han|deadline)|"
                  r"them (?:\d+|mot|hai|ba) ngay .{0,20}(?:nop|bai|han)|khong kip (?:han|nop|deadline)"),
    ("absence", r"xin (?:phep )?(?:nghi|vang)|khong (?:den|tham gia|di|toi) (?:duoc )?(?:buoi|tap|tong duyet|sinh hoat)|"
                r"xin phep .{0,20}(?:vang|nghi)|doi ca (?:tap|tong duyet)"),
    ("appeal", r"khieu nai|khong dong y .{0,25}(?:danh gia|diem|ket qua|ky luat|nghiem thu)|phan hoi lai .{0,20}danh gia"),
    ("skill", r"(?:xac minh|xac nhan|cong nhan|them|khai|bo sung) .{0,20}ky nang|duoc cong nhan .{0,12}(?:biet|choi)"),
    ("application", r"rut don|(?:sua|doi|nham) .{0,30}(?:portfolio|nguyen vong|don ung tuyen|trong don)|"
                    r"(?:nop|gui) don .{0,15}(?:sua|doi) duoc|portfolio .{0,15}(?:sua|nham)"),
    ("finance", r"(?:phieu (?:thu|chi)|giao dich|khoan chi|chung tu) .{0,40}(?:sai|sua|tu duyet|o dau)|"
                r"(?:sua|dieu chinh|xoa) (?:phieu|giao dich)|(?:lap|tao) phieu .{0,30}(?:tu duyet|o dau|the nao)|"
                r"tu duyet .{0,20}phieu|ai (?:duoc|co quyen) duyet .{0,10}(?:chi|phieu)"),
    ("checkin_error", r"(?:quet|may bao|bao (?!nhieu)|ma qr).{0,30}(?:da (?:dung|check in)|khong (?:quet )?(?:duoc|hop le))|"
                      r"ve .{0,15}(?:khong hop le|da (?:dung|check in) roi)"),
    ("suggestion", r"gop y .{0,20}(?:ke hoach|su kien|clb|chuong trinh)|muon gop y"),
    ("document", r"khong (?:mo|xem|truy cap|tai) duoc .{0,20}tai lieu"),
    ("ai_stale", r"(?:kmg )?ai (?:tra loi|noi) .{0,15}(?:cu|sai|khong dung)"),
)


def find_guide(text):
    for name, pattern in GUIDE_PATTERNS:
        if re.search(rf"\b(?:{pattern})", text):
            return name
    return None


# --- Bảng tra chủ đề -----------------------------------------------------------------
TASK = r"(?:viec|cong viec|nhiem vu|dau viec|task|deadline)"
PERSON = r"(?:ai|nguoi nao|thanh vien nao)"
WAIT = r"(?:cho|chua|can)"

TOPICS = (
    # Quản trị kỹ thuật
    ("club_analytics", "system", r"tai khoan .{0,20}bi khoa|(?:sao luu|backup) .{0,40}(?:gan nhat|khi nao|cuoi|thanh cong)|"
     r"scheduler|(?:he thong|may chu|server) .{0,25}(?:on|binh thuong|hoat dong|chay|hien tai|loi)|tinh trang may chu|"
     r"(?:nguoi dung|khach) .{0,12}khong nhan (?:duoc )?otp|(?:kmg ai|chatbot) .{0,30}(?:sai|kem)|"
     r"cau nao .{0,12}(?:kmg )?ai .{0,20}sai|quyen cua thanh vien .{0,15}(?:tu dau|o dau)", system_status),
    # Bản thân
    ("my_departments", "permissions", rf"{ME} .{{0,25}}(?:quyen gi|duoc phep lam gi|quyen nao|uy quyen|phu trach mang)|chuc vu .{{0,15}}cua {ME}|"
     rf"quyen .{{0,20}}cua {ME} .{{0,15}}(?:het han|la gi)|nhiem ky cua {ME}|{ME} duoc phan cong (?:phu trach )?mang|"
     r"pho ban .{0,10}duoc (?:phep )?lam gi", my_permissions),
    ("my_evaluations", "discipline", rf"(?:canh bao|ky luat|nhac nho|vi pham).{{0,25}}|{ME} .{{0,20}}(?:bi canh bao|bi ky luat|vi pham)", my_discipline),
    ("my_tasks", "submission", rf"(?:bai|san pham|file|tep) .{{0,15}}(?:{ME} )?.{{0,12}}(?:nop|gui) .{{0,35}}(?:duyet|nghiem thu|ket qua)|"
     rf"(?:duyet|nghiem thu) (?:bai|san pham) .{{0,12}}{ME}|{ME} nop bai .{{0,20}}duyet|"
     rf"bai .{{0,12}}cua {ME} .{{0,25}}(?:duyet|sua lai|nghiem thu)|ket qua duyet .{{0,12}}{ME}|bai {ME} (?:dang|da) .{{0,15}}duyet", my_submissions),
    # Phần Ban
    ("department_ops", "review_queue", rf"(?:bai nop|bai|{TASK}|gia han) .{{0,25}}(?:cho|chua|can) .{{0,12}}(?:duyet|nghiem thu|xu ly)|"
     rf"{ME} can (?:nghiem thu|duyet)|xin gia han ma", review_queue),
    ("department_ops", "workload", rf"{PERSON} .{{0,30}}(?:nhieu|it) .{{0,12}}{TASK}|{PERSON} .{{0,20}}(?:ranh|qua tai|ganh)|"
     r"phan bo cong viec|khoi luong cong viec cua (?:ban|tung)", department_workload),
    ("department_ops", "skills", rf"(?:{PERSON}|tim nguoi) .{{0,20}}(?:biet|gioi|co ky nang|danh duoc|choi duoc|lam duoc|thao)|co ai .{{0,12}}biet", find_skill),
    # Câu lạc bộ
    ("club_analytics", "compare_departments", r"so sanh .{0,25}\bban\b|xep hang .{0,25}\bban\b|"
     rf"ban nao .{{0,30}}(?:tot nhat|cham|qua han|tre|hieu qua|kem|tien do|thieu nhan su)", compare_departments),
    ("club_analytics", "proposals", r"de xuat .{0,40}(?:duyet|xu ly|toi dau|bcn|moi|cho|phe duyet)|(?:gui|danh sach) de xuat", proposals),
    ("club_analytics", "terms", r"(?:het|man|con lai|con) .{0,10}nhiem (?:ky)?\b|nhiem ky .{0,30}(?:con|het|bao lau|toi khi nao)|man nhiem|"
     r"(?:chuc vu|vi tri) .{0,20}(?:trong|het|sap)|bo nhiem lai", terms),
    ("club_analytics", "risks", r"(?:bcn|ban chu nhiem|clb) .{0,30}(?:gap|khan cap)|(?:gap|khan cap) .{0,20}(?:clb|bcn|xu ly)|rui ro|diem nghen|"
     r"can (?:bcn|ban chu nhiem) xu ly|can (?:toi|minh|em) quyet dinh|chu y dieu gi", club_risks),
    ("club_analytics", "goals", r"muc tieu .{0,20}(?:clb|chua|hoan thanh|tien do|nao)", goals),
    ("club_analytics", "recruitment", r"(?:bao nhieu|may|thong ke|ty le|danh sach) .{0,25}(?:ho so|ung vien|don ung tuyen|do)\b.{0,20}|"
     r"ban nao .{0,20}ung tuyen nhieu|ung vien .{0,15}cho", recruitment_report),
    # Tiền của sự kiện và quỹ
    ("finance_summary", "event_result", rf"{EVENT} .{{0,30}}(?:lai|lo|loi nhuan|vuot ngan sach|ngan sach|kinh phi|thu ve|chi phi|chi het)\b|"
     rf"(?:kinh phi|chi phi|ngan sach|loi nhuan) .{{0,15}}{EVENT}|\b(?:lai|loi) (?:hay |hoac )?lo\b", event_result),
    ("finance_summary", "approvals", r"(?:phieu|(?<!chuyen )khoan|giao dich|duyet chi|hoan tien) .{0,35}(?:cho|chua|can) .{0,15}(?:duyet|phe duyet|xu ly|xac nhan)|"
     r"(?:phieu|khoan) .{0,25}chua duyet|cho duyet chi", finance_approvals),
    ("finance_summary", "fund", r"\bquy (?:clb|cau lac bo|con|hien tai|co)\b|\bquy (?:da )?(?:thu|chi)\b|bao nhieu tien quy|tien quy (?:clb|con)|so du quy|(?:clb|cau lac bo|(?:thang|tuan|nam|hoc ky) (?:nay|truoc)) .{0,12}(?:thu chi|(?:thu|chi)(?: het)? bao nhieu)|"
     r"tong thu|tong chi|bao cao tai chinh|thu chi (?:thang|tuan|cua clb|hoc ky)", fund_summary),
    # Sự kiện phụ trách
    ("club_analytics", "compare_events", rf"{EVENT} nao .{{0,40}}(?:nhat|hieu qua)|so sanh .{{0,12}}{EVENT}", compare_events),
    ("club_analytics", "event_feedback", rf"(?:khan gia|nguoi xem|khach) .{{0,25}}(?:phan nan|danh gia|gop y|che|khen|phan hoi)|"
     rf"phan hoi (?:sau|cua|ve) .{{0,12}}{EVENT}|danh gia trung binh", event_feedback),
    ("club_analytics", "event_checkin", r"ty le check in|(?:bao nhieu|may|so) (?:nguoi|khach) .{0,25}(?:check in|vao cua|khong den)", event_checkin),
    ("club_analytics", "event_pending", r"(?:bao nhieu|may|ai|con ai|nhung ai) .{0,20}(?:chua (?:thanh toan|tra tien|dong tien)|cho (?:thanh toan|doi soat))|"
     r"don .{0,40}chua xac nhan", event_pending),
    ("club_analytics", "event_sales", r"(?:ban|tieu thu) (?:duoc |het )?(?:bao nhieu|may) ve|(?:tinh hinh|tien do) ban ve|doanh thu ve|thu (?:duoc|ve) .{0,12}tien ve|doanh thu .{0,15}"
     + EVENT, event_sales),
    ("department_ops", "attendance", rf"chuyen can .{{0,15}}(?:ban|clb|toan)|chuyen can ra sao|(?:ban|clb) .{{0,25}}(?:chuyen can|di du|hay vang)|"
     rf"ai hay vang|tinh hinh (?:chuyen can|tham gia)", department_attendance),
    ("club_analytics", "overview", r"(?:bao nhieu|so) (?:thanh vien|nguoi trong clb)|(?:clb|cau lac bo) .{0,20}hoat dong (?:the nao|ra sao)|"
     r"(?:tong quan|tinh hinh) .{0,15}(?:clb|cau lac bo)|so lieu .{0,12}(?:clb|van hanh)", club_overview),
    # Công việc theo Ban
    ("department_ops", "tasks", rf"(?:ban (?:minh|toi|em|ky thuat|truyen thong|chuyen mon)|\bban\b|toan clb|clb) .{{0,45}}{TASK}|"
     rf"{TASK} .{{0,20}}(?:cua |trong )?(?:ban|toan clb)\b|tien do .{{0,12}}\bban\b|ban .{{0,20}}(?:tien do|hoan thanh bao nhieu)", department_tasks),
    # Cá nhân theo thời gian
    ("my_evaluations", "attendance", rf"{ME} .{{0,25}}(?:vang|di tre|di muon|diem danh|chuyen can)|(?:chuyen can|ty le tham gia) .{{0,10}}cua {ME}", my_attendance),
    ("my_practice", "activity", rf"{ME} .{{0,20}}(?:tham gia|du|di) (?:duoc )?.{{0,14}}(?:bao nhieu|may|nhung) .{{0,14}}(?:hoat dong|su kien|buoi)", my_activity),
    ("my_practice", "schedule", rf"{ME} (?:dang )?co lich (?:gi|nao)|lich (?:ca nhan|cua {ME})", my_schedule),
    ("my_practice", "practice", rf"(?:hom nay|toi nay|chieu nay|ngay mai|mai|cuoi tuan|tuan nay|tuan sau|bao gio|khi nao) .{{0,25}}(?:tap\b|tong duyet)|"
     r"(?:lich|buoi) (?:tap|tong duyet|rehearsal)|tap (?:luc|o dau|may gio|luc nao)", my_practice),
    ("my_tasks", "tasks", rf"{ME} .{{0,30}}(?:{TASK}|phai lam|can lam)|{TASK} .{{0,25}}{ME}\b|{TASK} nao .{{0,15}}gap|{ME} (?:phai|can) lam gi", my_tasks),
)
_COMPILED = tuple((intent, topic, re.compile(rf"\b(?:{pattern})\b" if not pattern.endswith("$") else rf"\b(?:{pattern})"), handler)
                  for intent, topic, pattern, handler in TOPICS)
# Từ báo câu thuộc chủ đề khác dù khớp mẫu.
_EXCLUDE = {
    ("department_ops", "review_queue"): re.compile(rf"\b(?:bai|pham|file|tep) {ME}\b|\bcua {ME}\b|\b{ME} (?:da )?nop\b|\bphieu\b"),
    ("department_ops", "tasks"): re.compile(rf"\bgiup clb\b|\b{TASK} .{{0,14}}(?:cua|cho) {ME}\b|\bvao ban nao\b|\bhop ban\b|\blam (?:nhung )?(?:viec )?gi\b(?! (?:tuan|hom|thang|cho))|\bphu trach .{{0,12}}gi$"),
    ("my_tasks", "submission"): re.compile(rf"\b(?:bai nop nao|cho {ME} duyet|cua ban)\b"),
    ("my_evaluations", "attendance"): re.compile(r"\b(?:toi noi|kieu gi|diem danh the nao)\b"),
    ("my_tasks", "tasks"): re.compile(r"\bgiup clb\b"),
    ("club_analytics", "recruitment"): re.compile(rf"\bcua {ME}\b"),
    ("club_analytics", "risks"): re.compile(rf"\bcua {ME}\b"),
}
HANDLERS = {(intent, topic): handler for intent, topic, _, handler in TOPICS}


def find_topic(query: Query):
    for intent, topic, pattern, _ in _COMPILED:
        exclude = _EXCLUDE.get((intent, topic))
        if pattern.search(query.text) and not (exclude and exclude.search(query.text)):
            return intent, topic
    return None
