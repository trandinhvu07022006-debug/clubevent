"""Một cách đọc chung cho hai nguồn công việc.

`operations.ClubTask` là nhiệm vụ Ban có nộp bài và nghiệm thu; `organizing.Task` là việc
chuẩn bị sự kiện trên bảng Kanban. Trang Công việc, Tổng quan, tiến độ sự kiện, báo cáo và
KMG AI đều đếm qua đây để không nơi nào bỏ sót một nguồn. Việc cũ đã được chuyển sang
`ClubTask` chỉ tính ở bản mới.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from django.db.models import Q
from django.utils import timezone

from .models import ClubTask, TaskWorkflowStatus

CLOSED = (TaskWorkflowStatus.APPROVED, TaskWorkflowStatus.REJECTED, TaskWorkflowStatus.CANCELLED)
HIDDEN = (TaskWorkflowStatus.DRAFT, TaskWorkflowStatus.CANCELLED)
WAITING = (TaskWorkflowStatus.SUBMITTED, TaskWorkflowStatus.UNDER_REVIEW)
MIGRATED_PREFIX = "legacy_task:"
# Sáu trạng thái hiển thị chung cho hai nguồn. Trạng thái chi tiết vẫn có ở trang của từng việc.
STATUS_LABELS = {
    "TODO": "Chưa bắt đầu", "DOING": "Đang thực hiện", "DONE": "Hoàn thành",
    TaskWorkflowStatus.ASSIGNED: "Chưa bắt đầu",
    TaskWorkflowStatus.ACCEPTED: "Đang thực hiện",
    TaskWorkflowStatus.IN_PROGRESS: "Đang thực hiện",
    TaskWorkflowStatus.SUBMITTED: "Chờ nghiệm thu",
    TaskWorkflowStatus.UNDER_REVIEW: "Chờ nghiệm thu",
    TaskWorkflowStatus.REVISION_REQUESTED: "Yêu cầu chỉnh sửa",
    TaskWorkflowStatus.APPROVED: "Hoàn thành",
    TaskWorkflowStatus.REJECTED: "Đã kết thúc",
    TaskWorkflowStatus.CANCELLED: "Đã kết thúc",
}
_RANK = {"URGENT": 0, "HIGH": 1}


@dataclass(frozen=True)
class WorkItem:
    obj: object
    is_club_task: bool
    title: str
    state: str  # TODO, DOING, DONE
    status_label: str
    deadline: datetime | None
    priority: str
    event_name: str
    department_name: str
    url: str

    @property
    def is_done(self) -> bool:
        return self.state == "DONE"

    @property
    def is_overdue(self) -> bool:
        return not self.is_done and self.deadline is not None and self.deadline < timezone.now()

    @property
    def sort_key(self):
        far = datetime.max.replace(tzinfo=timezone.get_current_timezone())
        return (self.is_done, _RANK.get(self.priority, 2), self.deadline or far, self.title)


def legacy_tasks():
    """Việc trên bảng sự kiện còn hiệu lực, trừ việc đã chuyển sang `ClubTask`."""
    from events.models import EventStatus
    from organizing.models import Task

    moved = [tag.removeprefix(MIGRATED_PREFIX) for tag in ClubTask.objects.filter(
        category_tag__startswith=MIGRATED_PREFIX).values_list("category_tag", flat=True)]
    qs = Task.objects.filter(Q(event__isnull=True) | ~Q(event__status=EventStatus.CANCELLED))
    moved = [int(pk) for pk in moved if pk.isdigit()]
    return qs.exclude(pk__in=moved) if moved else qs


def club_tasks():
    from events.models import EventStatus

    return ClubTask.objects.exclude(workflow_status__in=HIDDEN).filter(
        Q(event__isnull=True) | ~Q(event__status=EventStatus.CANCELLED))


def _club_item(task) -> WorkItem:
    from django.urls import reverse

    if task.workflow_status in CLOSED:
        state = "DONE"
    else:
        state = "TODO" if task.workflow_status == TaskWorkflowStatus.ASSIGNED else "DOING"
    return WorkItem(task, True, task.title, state, STATUS_LABELS[task.workflow_status],
                    task.deadline, task.priority, task.event.name if task.event else "",
                    task.department.name, reverse("operations:task_detail", args=[task.pk]))


def _legacy_item(task) -> WorkItem:
    from django.urls import reverse

    return WorkItem(task, False, task.title, task.status, STATUS_LABELS[task.status],
                    task.deadline, task.priority, task.event.name if task.event else "",
                    task.department.name if task.department else "",
                    f"{reverse('organizing:my_tasks')}#viec-{task.pk}")


def _between(qs, start, end):
    if start:
        qs = qs.filter(deadline__gte=start)
    return qs.filter(deadline__lt=end) if end else qs


def _items(club, legacy, *, start=None, end=None, include_done=True) -> list[WorkItem]:
    if not include_done:
        club, legacy = club.exclude(workflow_status__in=CLOSED), legacy.exclude(status="DONE")
    club = _between(club, start, end).select_related("department", "event").distinct()
    legacy = _between(legacy, start, end).select_related("department", "event", "assignee", "created_by")
    return sorted([_club_item(t) for t in club] + [_legacy_item(t) for t in legacy], key=lambda i: i.sort_key)


def my_work(user, *, include_done=False, start=None, end=None) -> list[WorkItem]:
    """Việc được giao cho người dùng ở cả hai nguồn, việc gấp và sắp đến hạn lên trước."""
    return _items(club_tasks().filter(assignees__user=user, assignees__is_active=True),
                  legacy_tasks().filter(assignee=user), start=start, end=end, include_done=include_done)


def assigned_work(user) -> list[WorkItem]:
    """Việc người này đã giao cho người khác."""
    return _items(club_tasks().filter(created_by=user), legacy_tasks().filter(created_by=user))


def review_work(user, departments) -> list[WorkItem]:
    """Bài đã nộp đang chờ: của chính người này, hoặc của các Ban người này nghiệm thu."""
    return _items(club_tasks().filter(workflow_status__in=WAITING).filter(
        Q(assignees__user=user, assignees__is_active=True) | Q(department__in=departments)), legacy_tasks().none())


def events_work(events) -> list[WorkItem]:
    return _items(club_tasks().filter(event__in=events), legacy_tasks().filter(event__in=events), include_done=False)


def work_counts(items) -> dict:
    now = timezone.now()
    soon = now + timezone.timedelta(days=3)
    live = [i for i in items if not i.is_done]
    return {
        "open": len(live),
        "overdue": sum(1 for i in live if i.is_overdue),
        "due_soon": sum(1 for i in live if i.deadline and now <= i.deadline <= soon),
        "doing": sum(1 for i in live if i.state == "DOING"),
    }


def _new_progress() -> dict:
    return {"total": 0, "done": 0, "overdue": 0, "timed": 0, "on_time": 0, "percent": 0}


def _tally(row, done, deadline, finished_at, now):
    row["total"] += 1
    row["done"] += done
    row["overdue"] += bool(not done and deadline and deadline < now)
    if done and deadline and finished_at:
        row["timed"] += 1
        row["on_time"] += finished_at <= deadline


def _progress(legacy, club, key) -> dict:
    now = timezone.now()
    rows = defaultdict(_new_progress)
    for owner, status, deadline, done_at in legacy.values_list(key, "status", "deadline", "done_at"):
        _tally(rows[owner], status == "DONE", deadline, done_at, now)
    for owner, status, deadline, done_at in club.values_list(
            key, "workflow_status", "deadline", "completed_at"):
        _tally(rows[owner], status in CLOSED, deadline, done_at, now)
    for row in rows.values():
        row["percent"] = round(row["done"] * 100 / row["total"]) if row["total"] else 0
    return rows


def department_counts(departments) -> dict:
    """{id Ban của module cũ: (tổng, xong, chờ nhận, quá hạn)} gộp cả hai nguồn."""
    now = timezone.now()
    rows = {d.pk: [0, 0, 0, 0] for d in departments}
    owner = {d.canonical_id: d.pk for d in departments if d.canonical_id}

    def add(pk, done, free, deadline):
        row = rows[pk]
        row[0] += 1
        row[1] += done
        row[2] += not done and free
        row[3] += bool(not done and deadline and deadline < now)

    for pk, status, assignee, deadline in legacy_tasks().filter(department__in=rows).values_list(
            "department_id", "status", "assignee_id", "deadline"):
        add(pk, status == "DONE", assignee is None, deadline)
    for pk, status, deadline in club_tasks().filter(department__in=owner).values_list(
            "department_id", "workflow_status", "deadline"):
        add(owner[pk], status in CLOSED, False, deadline)
    return {pk: tuple(row) for pk, row in rows.items()}


def event_progress(event_ids) -> dict:
    """{id sự kiện: số liệu công việc}. Sự kiện chưa có việc nào trả về số 0."""
    ids = list(event_ids)
    return _progress(legacy_tasks().filter(event_id__in=ids),
                     club_tasks().filter(event_id__in=ids), "event_id")


def event_work(event) -> list[WorkItem]:
    return _items(club_tasks().filter(event=event), legacy_tasks().filter(event=event))


def department_work(department, *, start=None, end=None) -> list[WorkItem]:
    """Mọi việc của một Ban chính thức, gồm cả việc trên bảng sự kiện của Ban cũ tương ứng."""
    return _items(club_tasks().filter(department=department),
                  legacy_tasks().filter(department__canonical=department), start=start, end=end)
