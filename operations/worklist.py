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
    """Một công việc trong danh sách chung, gom từ hai nguồn: việc của CLB và việc của sự kiện."""
    obj: object
    is_club_task: bool
    title: str
    state: str  # Các trạng thái cần làm, đang làm, đã xong (TODO, DOING, DONE)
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
        con_xa = datetime.max.replace(tzinfo=timezone.get_current_timezone())
        return (self.is_done, _RANK.get(self.priority, 2), self.deadline or con_xa, self.title)


def legacy_tasks():
    """Việc trên bảng sự kiện còn hiệu lực, trừ việc đã chuyển sang `ClubTask`."""
    from events.models import EventStatus
    from organizing.models import Task

    da_chuyen = [nhan_ngan.removeprefix(MIGRATED_PREFIX) for nhan_ngan in ClubTask.objects.filter(
        category_tag__startswith=MIGRATED_PREFIX).values_list("category_tag", flat=True)]
    qs = Task.objects.filter(Q(event__isnull=True) | ~Q(event__status=EventStatus.CANCELLED))
    da_chuyen = [int(pk) for pk in da_chuyen if pk.isdigit()]
    return qs.exclude(pk__in=da_chuyen) if da_chuyen else qs


def club_tasks():
    from events.models import EventStatus

    return ClubTask.objects.exclude(workflow_status__in=HIDDEN).filter(
        Q(event__isnull=True) | ~Q(event__status=EventStatus.CANCELLED))


def _club_item(task) -> WorkItem:
    from django.urls import reverse

    if task.workflow_status in CLOSED:
        tinh_trang = "DONE"
    else:
        tinh_trang = "TODO" if task.workflow_status == TaskWorkflowStatus.ASSIGNED else "DOING"
    return WorkItem(task, True, task.title, tinh_trang, STATUS_LABELS[task.workflow_status],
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
    bay_gio = timezone.now()
    sap_toi = bay_gio + timezone.timedelta(days=3)
    dang_mo = [i for i in items if not i.is_done]
    return {
        "open": len(dang_mo),
        "overdue": sum(1 for i in dang_mo if i.is_overdue),
        "due_soon": sum(1 for i in dang_mo if i.deadline and bay_gio <= i.deadline <= sap_toi),
        "doing": sum(1 for i in dang_mo if i.state == "DOING"),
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
    bay_gio = timezone.now()
    ds_dong_du_lieu = defaultdict(_new_progress)
    for ma_nhom, trang_thai, han_chot, luc_xong in legacy.values_list(key, "status", "deadline", "done_at"):
        _tally(ds_dong_du_lieu[ma_nhom], trang_thai == "DONE", han_chot, luc_xong, bay_gio)
    for ma_nhom, trang_thai, han_chot, luc_xong in club.values_list(
            key, "workflow_status", "deadline", "completed_at"):
        _tally(ds_dong_du_lieu[ma_nhom], trang_thai in CLOSED, han_chot, luc_xong, bay_gio)
    for dong_du_lieu in ds_dong_du_lieu.values():
        dong_du_lieu["percent"] = round(dong_du_lieu["done"] * 100 / dong_du_lieu["total"]) if dong_du_lieu["total"] else 0
    return ds_dong_du_lieu


def department_counts(departments) -> dict:
    """{id Ban của module cũ: (tổng, xong, chờ nhận, quá hạn)} gộp cả hai nguồn."""
    bay_gio = timezone.now()
    ds_dong_du_lieu = {d.pk: [0, 0, 0, 0] for d in departments}
    ban_theo_chinh_thuc = {d.canonical_id: d.pk for d in departments if d.canonical_id}

    def add(pk, done, free, deadline):
        dong_du_lieu = ds_dong_du_lieu[pk]
        dong_du_lieu[0] += 1
        dong_du_lieu[1] += done
        dong_du_lieu[2] += not done and free
        dong_du_lieu[3] += bool(not done and deadline and deadline < bay_gio)

    for pk, trang_thai, nguoi_nhan_viec, han_chot in legacy_tasks().filter(department__in=ds_dong_du_lieu).values_list(
            "department_id", "status", "assignee_id", "deadline"):
        add(pk, trang_thai == "DONE", nguoi_nhan_viec is None, han_chot)
    for pk, trang_thai, han_chot in club_tasks().filter(department__in=ban_theo_chinh_thuc).values_list(
            "department_id", "workflow_status", "deadline"):
        add(ban_theo_chinh_thuc[pk], trang_thai in CLOSED, False, han_chot)
    return {pk: tuple(dong_du_lieu) for pk, dong_du_lieu in ds_dong_du_lieu.items()}


def event_progress(event_ids) -> dict:
    """{id sự kiện: số liệu công việc}. Sự kiện chưa có việc nào trả về số 0."""
    ds_id = list(event_ids)
    return _progress(legacy_tasks().filter(event_id__in=ds_id),
                     club_tasks().filter(event_id__in=ds_id), "event_id")


def event_work(event) -> list[WorkItem]:
    return _items(club_tasks().filter(event=event), legacy_tasks().filter(event=event))


def department_work(department, *, start=None, end=None) -> list[WorkItem]:
    """Mọi việc của một Ban chính thức, gồm cả việc trên bảng sự kiện của Ban cũ tương ứng."""
    return _items(club_tasks().filter(department=department),
                  legacy_tasks().filter(department__canonical=department), start=start, end=end)
