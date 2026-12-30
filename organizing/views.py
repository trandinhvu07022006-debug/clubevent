"""View cho M3 - Phân công công việc BTC, kèm nút AI gợi ý."""
import csv
import mimetypes

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from accounts.selectors import btc_members, club_members
from accounts.permissions import department_manager_required, member_required, staff_required
from aiassist.services import generate_event_postmortem, suggest_tasks
from core import once
from core.images import shrink_image
from core.security import safe_csv_row
from core.pagination import paginate
from events.access import event_duty_required, events_for_duty, require_duty
from events.models import Event, EventDuty, EventStatus
from events.services import budget_summary

from operations.worklist import (CLOSED, assigned_work, club_tasks, department_work, event_progress,
                                 event_work, events_work, legacy_tasks, my_work, review_work)
from organization import departments as structure
from organization.models import Department as OfficialDepartment
from organization.permissions import PermissionEngine
from organization.services import GovernanceError
from organization.sync import canonical_department_for

from programs.services import _is_pure_advisor

from .models import (Department, EventPostMortem, Expense, Task, TaskPriority,
                     TaskStatus)
from .services import (claim_task, delete_expense, departments_with_stats,
                       department_people, event_report_stats, save_expense,
                       save_task)

CTRL = {"class": "form-control"}


class TaskForm(forms.ModelForm):
    """F3.1 - Tạo/sửa công việc. Người phụ trách là thành viên đang hoạt động của CLB."""

    class Meta:
        model = Task
        fields = ("title", "description", "department", "assignee", "priority",
                  "deadline")
        widgets = {
            "title": forms.TextInput(attrs=CTRL),
            "description": forms.Textarea(attrs={**CTRL, "rows": 3}),
            "department": forms.Select(attrs={"class": "form-select"}),
            "assignee": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "deadline": forms.DateTimeInput(
                attrs={**CTRL, "type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assignee"].queryset = club_members().order_by("full_name")
        self.fields["assignee"].label_from_instance = lambda u: f"{u.public_name} (@{u.username})"
        self.fields["assignee"].required = False
        self.fields["department"].queryset = Department.objects.active()
        self.fields["department"].required = False
        self.fields["department"].empty_label = "- Không thuộc Ban nào -"


class AssignForm(TaskForm):
    """
    Giao việc nhanh từ trang "Việc của tôi" / trang Ban.

    - Chọn được sự kiện, hoặc để trống = việc chung của CLB.
    - Giao cho MỘT NGƯỜI, cho CẢ BAN (thành viên tự nhận), hoặc cả hai
      (người đó phụ trách, Ban cùng theo dõi). Phải có ít nhất một trong hai.
    - Ban chủ nhiệm giao cho bất kỳ ai. Trưởng ban (không phải Trưởng BTC)
      chỉ giao được trong Ban mình quản và cho người trong Ban đó.
    """

    class Meta(TaskForm.Meta):
        fields = ("title", "event", "department", "assignee", "priority",
                  "deadline", "description")
        widgets = {**TaskForm.Meta.widgets,
                   "event": forms.Select(attrs={"class": "form-select"})}

    def __init__(self, *args, actor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        # Chỉ sự kiện còn đang tổ chức; sự kiện đã xong/huỷ thì không giao thêm
        self.fields["event"].queryset = Event.objects.exclude(
            status__in=[EventStatus.DONE, EventStatus.CANCELLED]).order_by("starts_at")
        self.fields["event"].empty_label = "- Việc chung của CLB (không thuộc sự kiện) -"
        self.fields["event"].required = False
        self.fields["assignee"].empty_label = "- Để Ban tự nhận -"

        if actor is not None and not actor.manages_club_work:
            led = Department.objects.filter(lead=actor)
            self.fields["department"].queryset = led
            self.fields["department"].required = True
            self.fields["department"].empty_label = None
            self.fields["assignee"].queryset = (club_members().filter(
                Q(departments__in=led) | Q(led_departments__in=led))
                .distinct().order_by("full_name"))

    def clean(self):
        data = super().clean()
        assignee, dept = data.get("assignee"), data.get("department")
        if not assignee and not dept:
            raise forms.ValidationError(
                "Chọn người nhận, hoặc chọn Ban để thành viên Ban tự nhận việc.")
        restricted = self.actor is not None and not self.actor.manages_club_work
        if restricted and assignee and dept and not dept.has_member(assignee):
            self.add_error("assignee", f"{assignee.full_name or assignee.username} "
                                       f"không thuộc {dept.name}.")
        return data


DEPARTMENT_ICONS = [
    ("bi-people", "Nhóm người"), ("bi-megaphone", "Truyền thông"), ("bi-music-note-beamed", "Âm nhạc"),
    ("bi-mic", "Thanh nhạc"), ("bi-sliders", "Âm thanh và ánh sáng"), ("bi-camera", "Hình ảnh"),
    ("bi-palette", "Thiết kế"), ("bi-calendar-event", "Sự kiện"), ("bi-briefcase", "Đối ngoại"),
    ("bi-box-seam", "Hậu cần"), ("bi-lightbulb", "Ý tưởng"),
]


class DepartmentForm(forms.Form):
    """Thông tin hiển thị của một Ban. Người và chức vụ đi qua duyệt thành viên và bổ nhiệm."""

    name = forms.CharField(label="Tên Ban", max_length=80, widget=forms.TextInput(
        attrs={**CTRL, "placeholder": "Ví dụ: Ban Đối ngoại"}))
    short_description = forms.CharField(label="Giới thiệu ngắn", max_length=255, required=False, widget=forms.Textarea(
        attrs={**CTRL, "rows": 2}))
    icon = forms.ChoiceField(label="Biểu tượng", choices=DEPARTMENT_ICONS, widget=forms.Select(attrs={"class": "form-select"}))
    display_order = forms.IntegerField(label="Thứ tự hiển thị", min_value=0, max_value=99, required=False,
                                       widget=forms.NumberInput(attrs=CTRL))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current = self.initial.get("icon")
        if current and current not in dict(DEPARTMENT_ICONS):
            self.fields["icon"].choices = [(current, "Giữ biểu tượng hiện tại"), *DEPARTMENT_ICONS]


def _can_assign(user) -> bool:
    """Người điều phối công việc toàn CLB, hoặc Trưởng của ít nhất một Ban."""
    return user.manages_club_work or Department.objects.filter(lead=user).exists()


def _require_task_manager(user, task) -> None:
    """Sửa / xoá việc: người điều phối toàn CLB, Trưởng ban phụ trách, hoặc người quản lý sự kiện."""
    if (task.department_id and task.department.lead_id == user.pk) or user.manages_club_work:
        return
    if task.event_id:
        require_duty(user, task.event, EventDuty.MANAGER)
        return
    raise PermissionDenied("Bạn không quản lý công việc này.")


def _back_to_task_list(task):
    """Sau khi sửa/xoá: việc thuộc sự kiện về bảng công việc, việc chung về 'Đã giao'."""
    if task.event_id:
        return redirect("organizing:board", event_id=task.event_id)
    return redirect(reverse("organizing:my_tasks") + "?view=assigned")


class ExpenseForm(forms.ModelForm):
    """Ghi một khoản chi của sự kiện."""

    class Meta:
        model = Expense
        fields = ("title", "category", "amount", "paid_by", "spent_on", "note",
                  "receipt")
        widgets = {
            "title": forms.TextInput(attrs=CTRL),
            "category": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={**CTRL, "min": 0, "step": 1000}),
            "paid_by": forms.Select(attrs={"class": "form-select"}),
            "spent_on": forms.DateInput(attrs={**CTRL, "type": "date"},
                                        format="%Y-%m-%d"),
            "note": forms.TextInput(attrs=CTRL),
            "receipt": forms.ClearableFileInput(attrs=CTRL),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["paid_by"].queryset = btc_members()
        self.fields["paid_by"].required = False

    def clean_receipt(self):
        receipt = self.cleaned_data.get("receipt")
        if receipt and getattr(receipt, "size", 0) > 5 * 1024 * 1024:
            raise forms.ValidationError("Ảnh hoá đơn tối đa 5 MB.")
        # Hoá đơn cần đọc được chữ nên giữ độ phân giải cao hơn
        return shrink_image(receipt, 2000, quality=85)


@event_duty_required(EventDuty.MANAGER, "event_id")
def task_board(request, event_id):
    """F3.5 - Bảng công việc của một sự kiện, kèm % tiến độ."""
    event = get_object_or_404(Event, pk=event_id)
    tasks = event.tasks.select_related("assignee", "department")
    work = Event.load_progress([event])[0]._work
    return render(request, "organizing/board.html", {
        "event": event,
        "tasks": tasks,
        "overdue_count": work["overdue"],
        "done_count": work["done"],
        "total_count": work["total"],
        "club_items": [i for i in event_work(event) if i.is_club_task],
    })


@event_duty_required(EventDuty.MANAGER, "event_id")
def task_create(request, event_id):
    """F3.1 - Trưởng BTC tạo công việc và giao người."""
    event = get_object_or_404(Event, pk=event_id)
    form = TaskForm(request.POST or None)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("organizing:board", event_id=event.pk)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.event = event
        task.created_by = request.user
        save_task(request.user, task)
        messages.success(request, f"Đã tạo công việc '{task.title}'.")
        return redirect("organizing:board", event_id=event.pk)
    return render(request, "organizing/form.html", {"form": form, "event": event})


@login_required
def task_update(request, pk):
    """F3.2 - Sửa công việc hoặc giao lại cho người khác."""
    task = get_object_or_404(Task, pk=pk)
    _require_task_manager(request.user, task)
    old = (task.assignee_id, task.department_id, task.deadline)
    # Việc chung (không thuộc sự kiện) sửa bằng form giao việc để giữ ô Sự kiện
    form_class = TaskForm if task.event_id else AssignForm
    form = form_class(request.POST or None, instance=task)
    if request.method == "POST" and form.is_valid():
        save_task(request.user, form.save(commit=False), old_assignee_id=old[0],
                  old_department_id=old[1], old_deadline=old[2])
        messages.success(request, "Đã cập nhật công việc.")
        return _back_to_task_list(task)
    return render(request, "organizing/form.html",
                  {"form": form, "event": task.event, "task": task})


@require_POST
@login_required
def task_delete(request, pk):
    """F3.2 - Xoá công việc. Task đã Xong thì không xoá được. Bắt buộc POST."""
    task = get_object_or_404(Task, pk=pk)
    _require_task_manager(request.user, task)
    if task.status == TaskStatus.DONE:
        messages.error(request, "Công việc đã hoàn thành, không xoá được.")
    else:
        task.delete()
        messages.success(request, "Đã xoá công việc.")
    return _back_to_task_list(task)


@staff_required
def task_assign(request):
    """
    Giao việc: cho một sự kiện hoặc việc chung của CLB; cho một người hoặc
    cho cả một Ban. Ban chủ nhiệm giao cho bất kỳ ai; Trưởng ban giao trong
    Ban của mình. Người nhận được thông báo + email (qua save_task).
    """
    if not _can_assign(request.user):
        raise PermissionDenied("Chỉ Ban chủ nhiệm hoặc Trưởng ban được giao việc.")
    initial = {}
    for key in ("event", "department"):
        if request.GET.get(key, "").isdigit():
            initial[key] = request.GET[key]
    form = AssignForm(request.POST or None, initial=initial, actor=request.user)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect(reverse("organizing:my_tasks") + "?view=assigned")
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.created_by = request.user
        save_task(request.user, task)
        if task.assignee_id:
            who = task.assignee.full_name or task.assignee.username
        else:
            who = f"{task.department.name} (chờ thành viên nhận)"
        messages.success(request, f"Đã giao '{task.title}' cho {who}.")
        if request.POST.get("again"):
            return redirect("organizing:assign")
        return redirect(reverse("organizing:my_tasks") + "?view=assigned")
    return render(request, "organizing/assign.html", {"form": form})


# Sắp xếp: việc chưa xong lên trước, gấp lên trước, rồi theo deadline
_OPEN_FIRST = Case(When(status=TaskStatus.DONE, then=Value(1)), default=Value(0),
                   output_field=IntegerField())
_PRIORITY_RANK = Case(When(priority=TaskPriority.URGENT, then=Value(0)),
                      When(priority=TaskPriority.HIGH, then=Value(1)),
                      When(priority=TaskPriority.NORMAL, then=Value(2)),
                      default=Value(3), output_field=IntegerField())


def work_tabs(user, active, *, preloaded=None):
    """Sáu tab của khu Công việc. Tab chỉ hiện khi người này có việc để xem ở đó."""
    preloaded = preloaded or PermissionEngine.preload_actor_permissions(user)
    assigns = _can_assign(user) or bool(PermissionEngine.departments_where(user, "dept.task.assign", _preloaded=preloaded))
    home = reverse("organizing:my_tasks")
    rows = [
        ("mine", "Việc của tôi", home, True),
        ("assigned", "Tôi đã giao", f"{home}?view=assigned", assigns),
        ("review", "Chờ nghiệm thu", f"{home}?view=review", user.has_active_club_access),
        ("department", "Việc của Ban", reverse("operations:task_list"),
         user.has_active_club_access and not _is_pure_advisor(user, _preloaded=preloaded)),
        ("events", "Việc sự kiện", f"{home}?view=events", events_for_duty(user, EventDuty.MANAGER).exists()),
        ("archive", "Lưu trữ", f"{home}?view=archive", True),
    ]
    return [{"key": key, "label": label, "url": url, "active": key == active} for key, label, url, shown in rows if shown]


EMPTY_WORK = {
    "mine": ("Không còn việc nào", "Bạn hiện không có công việc nào được giao."),
    "assigned": ("Chưa có việc nào đang mở", "Việc bạn giao và chưa hoàn thành sẽ hiện ở đây."),
    "review": ("Không có bài nào chờ nghiệm thu", "Bài bạn đã nộp hoặc cần nghiệm thu sẽ hiện ở đây."),
    "events": ("Không có việc sự kiện nào đang mở", "Việc chuẩn bị cho các sự kiện bạn quản lý sẽ hiện ở đây."),
    "archive": ("Chưa có việc nào kết thúc", "Việc đã hoàn thành hoặc đã đóng được lưu tại đây."),
}


@member_required
def my_tasks(request):
    """F3.3 - Công việc từ cả hai nguồn, chia theo tab, sắp theo mức gấp và hạn."""
    user = request.user
    preloaded = PermissionEngine.preload_actor_permissions(user)
    tabs = work_tabs(user, request.GET.get("view"), preloaded=preloaded)
    view = next((t["key"] for t in tabs if t["active"] and t["key"] != "department"), "")
    if not view:
        view = "mine"
        tabs[0]["active"] = True
    if view == "assigned":
        items = [i for i in assigned_work(user) if not i.is_done]
    elif view == "review":
        items = review_work(user, PermissionEngine.departments_where(user, "dept.task.approve", _preloaded=preloaded))
    elif view == "events":
        items = events_work(events_for_duty(user, EventDuty.MANAGER))
    elif view == "archive":
        done = {i.url: i for i in my_work(user, include_done=True) + assigned_work(user) if i.is_done}
        items = sorted(done.values(), key=lambda i: i.obj.updated_at if i.is_club_task else i.obj.done_at or i.obj.created_at,
                       reverse=True)
    else:
        items = my_work(user)

    # Việc của các Ban mình thuộc về mà CHƯA AI NHẬN - hiện riêng để nhận nhanh
    claimable = []
    if view == "mine" and (user.is_staff_btc or user.has_active_club_access):
        my_depts = Department.objects.filter(Q(members=user) | Q(lead=user)).distinct()
        claimable = list(legacy_tasks().filter(department__in=my_depts, assignee__isnull=True)
                         .exclude(status=TaskStatus.DONE).select_related("event", "department", "created_by")
                         .order_by(_PRIORITY_RANK, "deadline"))

    status = request.GET.get("status", "")
    counts = {"all": len(items), **{s.lower(): sum(1 for i in items if i.state == s) for s in TaskStatus.values}}
    if status in TaskStatus.values:
        items = [i for i in items if i.state == status]
    else:
        status = ""
    page_obj, querystring = paginate(request, items, per_page=40)
    return render(request, "organizing/my_tasks.html", {
        "items": page_obj, "page_obj": page_obj, "querystring": querystring, "tasks": [i.obj for i in page_obj],
        "overdue_count": sum(1 for i in items if i.is_overdue), "current_status": status, "view": view,
        "tabs": tabs, "title": next(t["label"] for t in tabs if t["key"] == view), "empty": EMPTY_WORK[view],
        "counts": counts, "claimable": claimable, "can_assign": _can_assign(user),
    })


@require_POST
@member_required
def task_claim(request, pk):
    """Thành viên Ban tự nhận một việc đang chờ của Ban."""
    task = get_object_or_404(Task.objects.select_related("department"), pk=pk)
    if claim_task(request.user, task):
        messages.success(request, f"Bạn đã nhận việc '{task.title}'.")
    else:
        messages.error(request, "Không nhận được: việc đã có người nhận "
                                "hoặc bạn không thuộc Ban này.")
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect("organizing:my_tasks")


# ---------------------------------------------------------------------------
# CÁC BAN - đơn vị tổ chức trong CLB
# ---------------------------------------------------------------------------
@member_required
def department_list(request):
    """Tất cả các Ban kèm tiến độ; Ban của tôi được đưa lên đầu."""
    rows = departments_with_stats()
    mine_ids = set(Department.objects.filter(
        Q(members=request.user) | Q(lead=request.user)).values_list("pk", flat=True))
    for d in rows:
        d.is_mine = d.pk in mine_ids
    rows.sort(key=lambda d: (not d.is_mine, d.order, d.name))
    return render(request, "organizing/department_list.html", {
        "departments": rows,
        "mine_count": len(mine_ids),
        "closed": Department.objects.filter(canonical__is_active=False) if request.user.manages_departments else [],
    })


@member_required
def department_detail(request, slug):
    """Trang của một Ban: thành viên, việc đang treo chờ nhận, tiến độ."""
    dept = get_object_or_404(Department.objects.select_related("lead"), slug=slug)
    status = request.GET.get("status", "")
    status = status if status in TaskStatus.values else ""
    work = department_work(dept.canonical) if dept.canonical_id else []
    states = [i.state for i in work] if dept.canonical_id else list(legacy_tasks().filter(department=dept).values_list("status", flat=True))
    counts = {"all": len(states), **{s.lower(): states.count(s) for s in TaskStatus.values}}
    tasks = legacy_tasks().filter(department=dept).select_related("event", "assignee", "created_by").order_by(
        _OPEN_FIRST, _PRIORITY_RANK, "deadline", "id")
    tasks = list(tasks.filter(status=status) if status else tasks)
    for t in tasks:
        t.claimable = t.can_be_claimed_by(request.user)
    # Số liệu tính đủ mọi việc; tên việc của Ban chỉ hiện cho người được xem việc đó.
    see_all = dept.canonical_id and (
        PermissionEngine.authorize(request.user, "dept.task.view_all", department=dept.canonical)
        or PermissionEngine.authorize(request.user, "club.dept.supervise_ops"))
    mine = set() if see_all else {i.obj.pk for i in my_work(request.user, include_done=True) if i.is_club_task}
    club_items = [i for i in work if i.is_club_task and (see_all or i.obj.pk in mine) and (not status or i.state == status)]
    stats = departments_with_stats(Department.objects.filter(pk=dept.pk))[0]

    people = sorted(department_people(dept),
                    key=lambda u: (u.pk != dept.lead_id, u.full_name or u.username))
    # Số việc đang mở của từng người trong Ban - để Trưởng ban chia việc đều tay
    load = dict(Task.objects.filter(department=dept, assignee__in=people)
                .exclude(status=TaskStatus.DONE)
                .values_list("assignee").annotate(n=Count("id")))
    club_load = dict(club_tasks().exclude(workflow_status__in=CLOSED).filter(
        department=dept.canonical_id, assignees__is_active=True).values_list("assignees__user").annotate(n=Count("id")))
    for u in people:
        u.open_load = load.get(u.pk, 0) + club_load.get(u.pk, 0)

    return render(request, "organizing/department_detail.html", {
        "dept": dept,
        "tasks": tasks,
        "counts": counts,
        "current_status": status,
        "club_items": club_items,
        "hidden_count": sum(1 for i in work if i.is_club_task) if not see_all and not club_items else 0,
        "progress": stats.progress,
        "overdue_count": stats.task_overdue,
        "unclaimed_count": stats.task_unclaimed,
        "people": people,
        "is_member": dept.has_member(request.user),
        "can_manage": dept.is_managed_by(request.user),
    })


@department_manager_required
def department_create(request):
    form = DepartmentForm(request.POST or None)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("organizing:department_list")
    if request.method == "POST" and form.is_valid():
        try:
            department = structure.create_department(request.user, **form.cleaned_data)
        except GovernanceError as exc:
            form.add_error("name", str(exc))
        else:
            messages.success(request, f"Đã thành lập {department.name}. Tiếp theo hãy thêm thành viên và "
                                      "bổ nhiệm Trưởng ban ở trang Tổ chức và phân quyền.")
            return redirect(department.legacy_department)
    return render(request, "organizing/department_form.html", {"form": form})


@department_manager_required
def department_update(request, slug):
    dept = get_object_or_404(Department.objects.select_related("canonical"), slug=slug)
    current = canonical_department_for(dept)
    form = DepartmentForm(request.POST or None, initial={
        "name": current.name, "short_description": current.short_description,
        "icon": current.icon, "display_order": current.display_order,
    } if current else {
        "name": dept.name, "short_description": dept.description, "icon": dept.icon, "display_order": dept.order})
    if request.method == "POST" and form.is_valid():
        try:
            department = structure.update_department(request.user, structure.official(dept), **form.cleaned_data)
        except GovernanceError as exc:
            form.add_error("name", str(exc))
        else:
            messages.success(request, f"Đã cập nhật {department.name}.")
            return redirect(department.legacy_department)
    others = OfficialDepartment.objects.filter(is_active=True)
    return render(request, "organizing/department_form.html", {
        "form": form, "dept": dept, "active": current is None or current.is_active,
        "open_items": structure.open_items(current) if current else [],
        "targets": others.exclude(pk=current.pk) if current else [],
    })


def _change_structure(request, slug, action, success):
    """Chạy một quyết định về cơ cấu Ban rồi quay lại danh sách; bị từ chối thì ở lại trang sửa."""
    department = structure.official(get_object_or_404(Department, slug=slug))
    try:
        action(department)
    except GovernanceError as exc:
        messages.error(request, str(exc))
        return redirect("organizing:department_update", slug=slug)
    messages.success(request, success(department))
    return redirect("organizing:department_list")


@require_POST
@department_manager_required
def department_merge(request, slug):
    target = get_object_or_404(OfficialDepartment, pk=request.POST.get("target") or 0)
    return _change_structure(
        request, slug,
        lambda d: structure.merge_department(request.user, d, target, reason=request.POST.get("reason", "")),
        lambda d: f"Đã hợp nhất {d.name} vào {target.name}. Chức vụ ở Ban cũ đã kết thúc, "
                  "hãy bổ nhiệm lại nếu cần.")


@require_POST
@department_manager_required
def department_delete(request, slug):
    """Ngừng hoạt động Ban. Đường dẫn cũ giữ tên `xoa`, nhưng không còn thao tác nào xoá dữ liệu của Ban."""
    return _change_structure(
        request, slug,
        lambda d: structure.deactivate_department(request.user, d, reason=request.POST.get("reason", "")),
        lambda d: f"{d.name} đã ngừng hoạt động. Hồ sơ cũ vẫn được giữ và có thể mở lại Ban bất cứ lúc nào.")


@require_POST
@department_manager_required
def department_reopen(request, slug):
    return _change_structure(
        request, slug, lambda d: structure.reactivate_department(request.user, d),
        lambda d: f"{d.name} đã hoạt động trở lại.")


@require_POST
@member_required
def task_set_status(request, pk):
    """F3.4 - Cập nhật tiến độ. Chỉ người phụ trách hoặc Trưởng BTC được đổi."""
    task = get_object_or_404(Task, pk=pk)
    wants_json = request.headers.get("Accept") == "application/json"

    if not task.can_be_edited_by(request.user):
        if wants_json:
            return JsonResponse({"error": "Bạn không phụ trách công việc này."}, status=403)
        messages.error(request, "Bạn không phụ trách công việc này.")
        return redirect("organizing:my_tasks")

    new_status = request.POST.get("status", "")
    if new_status not in TaskStatus.values:
        if wants_json:
            return JsonResponse({"error": "Trạng thái không hợp lệ."}, status=400)
        messages.error(request, "Trạng thái không hợp lệ.")
        return redirect("organizing:my_tasks")

    task.note = request.POST.get("note", task.note)[:255]
    task.mark(new_status)
    message = f"'{task.title}' → {task.get_status_display()}."
    if wants_json:
        counts = None
        column_order = []
        if task.event_id:
            work = event_progress([task.event_id])[task.event_id]
            counts = {k: work[k] for k in ("total", "done", "overdue", "percent")}
            column_order = list(task.event.tasks.filter(status=task.status).values_list("pk", flat=True))
        return JsonResponse({
            "status": task.status, "message": message, "counts": counts,
            "is_overdue": task.is_overdue, "column_order": column_order,
        })
    messages.success(request, message)
    # Chỉ quay về trang nội bộ - chặn open redirect qua tham số next
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect("organizing:my_tasks")


@event_duty_required(EventDuty.MANAGER, "event_id")
def ai_suggest(request, event_id):
    """
    Tích hợp AI - gợi ý công việc.

    Luồng: bấm nút -> AI trả danh sách -> Trưởng BTC tick chọn -> lưu thành
    task thật. Không tự động lưu hết, để người dùng còn quyền quyết định.
    """
    event = get_object_or_404(Event, pk=event_id)

    # Bước 2: người dùng đã tick chọn và bấm Lưu
    if request.method == "POST" and request.POST.get("action") == "save":
        titles = request.POST.getlist("title")
        days_list = request.POST.getlist("days_before")
        notes = request.POST.getlist("note")
        dept_ids = request.POST.getlist("department_id")
        priorities = request.POST.getlist("priority")
        chosen = request.POST.getlist("chosen")  # index các dòng được tick

        created = 0
        for index in chosen:
            try:
                i = int(index)
                title = titles[i].strip()
            except (ValueError, IndexError):
                continue
            if not title:
                continue
            try:
                days_before = int(days_list[i])
            except (ValueError, IndexError):
                days_before = 0

            dept_id = None
            if i < len(dept_ids) and dept_ids[i].isdigit():
                dept_id = int(dept_ids[i])
            priority = (priorities[i] if i < len(priorities)
                        and priorities[i] in TaskPriority.values
                        else TaskPriority.NORMAL)

            Task.objects.create(
                event=event,
                department_id=dept_id,
                priority=priority,
                title=title[:200],
                description=notes[i][:500] if i < len(notes) else "",
                deadline=event.starts_at - timezone.timedelta(days=days_before),
                created_by_ai=True,
                created_by=request.user,
            )
            created += 1

        messages.success(request, f"Đã thêm {created} công việc vào sự kiện.")
        return redirect("organizing:board", event_id=event.pk)

    # Bước 1: gọi AI lấy gợi ý
    from core.security import is_rate_limited
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        from aiassist.services import FALLBACK_TASKS, _clean_tasks
        days_left = max((event.starts_at - timezone.now()).days, 0)
        dept_map = {d.name: d.pk for d in Department.objects.active()}
        tasks = _clean_tasks(FALLBACK_TASKS[:8], days_left, valid_departments=dept_map)
        used_ai, error = False, "Bạn gọi AI quá nhanh, vui lòng chờ ít phút."
    else:
        tasks, used_ai, error = suggest_tasks(event)
    if not used_ai:
        # FALLBACK: vẫn có danh sách mặc định để dùng, chỉ báo cho user biết
        messages.warning(
            request,
            f"{error} Danh sách dưới đây lấy từ mẫu có sẵn, bạn vẫn chọn, sửa rồi lưu bình thường."
        )

    # Tính sẵn deadline để user thấy ngày cụ thể chứ không phải "trước 14 ngày"
    for t in tasks:
        t["deadline"] = event.starts_at - timezone.timedelta(days=t["days_before"])

    departments = Department.objects.active()
    return render(request, "organizing/ai_suggest.html", {
        "event": event, "tasks": tasks, "used_ai": used_ai,
        "departments": departments,
        "priorities": TaskPriority.choices,
    })


# ---------------------------------------------------------------------------
# NGÂN SÁCH SỰ KIỆN - chỉ Trưởng BTC trở lên (dữ liệu tài chính)
# ---------------------------------------------------------------------------
@event_duty_required(EventDuty.MANAGER, "event_id")
def budget(request, event_id):
    """Tổng quan thu - chi - lãi/lỗ và danh sách khoản chi của sự kiện."""
    event = get_object_or_404(Event, pk=event_id)
    summary = budget_summary(event)
    return render(request, "organizing/budget.html", {
        "event": event,
        "summary": summary,
        "expenses": event.expenses.select_related("paid_by"),
    })


@event_duty_required(EventDuty.MANAGER, "event_id")
def expense_create(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    form = ExpenseForm(request.POST or None, request.FILES or None,
                       initial={"paid_by": request.user})
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("organizing:budget", event_id=event.pk)
    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.event = event
        expense.created_by = request.user
        save_expense(request.user, expense, is_new=True)
        messages.success(request, f"Đã ghi khoản chi '{expense.title}'.")
        return redirect("organizing:budget", event_id=event.pk)
    return render(request, "organizing/expense_form.html",
                  {"form": form, "event": event})


@login_required
def expense_update(request, pk):
    expense = get_object_or_404(Expense.objects.select_related("event"), pk=pk)
    require_duty(request.user, expense.event, EventDuty.MANAGER)
    form = ExpenseForm(request.POST or None, request.FILES or None, instance=expense)
    if request.method == "POST" and form.is_valid():
        save_expense(request.user, form.save(commit=False), is_new=False)
        messages.success(request, "Đã cập nhật khoản chi.")
        return redirect("organizing:budget", event_id=expense.event_id)
    return render(request, "organizing/expense_form.html",
                  {"form": form, "event": expense.event, "expense": expense})


@require_POST
@login_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense.objects.select_related("event"), pk=pk)
    require_duty(request.user, expense.event, EventDuty.MANAGER)
    event_id = expense.event_id
    delete_expense(request.user, expense)
    messages.success(request, "Đã xoá khoản chi.")
    return redirect("organizing:budget", event_id=event_id)


def _serve_expense_receipt(user, expense: Expense):
    """Phục vụ tệp hóa đơn từ kho lưu trữ mật (SEC-01)."""
    from organization.permissions import PermissionEngine

    if not PermissionEngine.authorize(user, "club.finance.view_summary"):
        require_duty(user, expense.event, EventDuty.MANAGER)
    if not expense.receipt:
        raise Http404("Khoản chi này không có ảnh hoá đơn.")
    try:
        file_handle = expense.receipt.open("rb")
    except FileNotFoundError as exc:
        raise Http404("Không tìm thấy tệp hoá đơn trên máy chủ.") from exc
    content_type, _ = mimetypes.guess_type(expense.receipt.name)
    response = FileResponse(
        file_handle,
        content_type=content_type or "application/octet-stream",
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
def expense_receipt(request, pk):
    """SEC-01 - Chỉ Trưởng BTC / người có quyền tài chính mới xem được hoá đơn."""
    expense = get_object_or_404(Expense, pk=pk)
    return _serve_expense_receipt(request.user, expense)


@login_required
def private_vault_receipt(request, rel_path):
    """SEC-01 - Chặn truy cập trực tiếp đường dẫn từ widget form nếu không đủ quyền."""
    expense = Expense.objects.filter(receipt=rel_path).first()
    if expense is None:
        raise Http404("Không tìm thấy chứng từ.")
    return _serve_expense_receipt(request.user, expense)


@event_duty_required(EventDuty.MANAGER, "event_id")
def budget_csv(request, event_id):
    """Xuất bảng chi tiêu ra CSV để nộp quyết toán (SEC-02: chống CSV Injection)."""
    event = get_object_or_404(Event, pk=event_id)
    summary = budget_summary(event)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="ngan-sach-{event.pk}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Ngày chi", "Khoản chi", "Hạng mục", "Số tiền", "Người chi",
                     "Ghi chú"])
    for e in event.expenses.select_related("paid_by"):
        writer.writerow(safe_csv_row([
            e.spent_on.strftime("%d/%m/%Y"),
            e.title,
            e.get_category_display(),
            e.amount,
            e.paid_by.full_name if e.paid_by else "",
            e.note,
        ]))
    writer.writerow([])
    writer.writerow(safe_csv_row(["", "Tổng thu (vé đã xác nhận)", "", summary["income"]]))
    writer.writerow(safe_csv_row(["", "Tổng chi", "", summary["spent"]]))
    writer.writerow(safe_csv_row(["", "Chênh lệch", "", summary["balance"]]))
    return response


@event_duty_required(EventDuty.MANAGER, "event_id")
def event_report(request, event_id):
    """F3.6 - Trang Dashboard Báo cáo Tổng kết Sự kiện (Post-Mortem Executive Report)."""
    event = get_object_or_404(Event, pk=event_id)
    post_mortem = getattr(event, "post_mortem", None)

    # Nếu chưa tạo báo cáo AI, chuẩn bị sẵn bản preview các số liệu thực tế
    stats = {}
    if post_mortem:
        stats = post_mortem.stats_snapshot or {}
    else:
        stats = event_report_stats(event)

    return render(request, "organizing/event_report.html", {
        "event": event,
        "post_mortem": post_mortem,
        "stats": stats,
    })


@require_POST
@event_duty_required(EventDuty.MANAGER, "event_id")
def event_report_generate(request, event_id):
    """F3.6 - Kích hoạt AI tổng hợp báo cáo tổng kết sự kiện từ 4 nguồn dữ liệu."""
    from core.security import is_rate_limited
    event = get_object_or_404(Event, pk=event_id)
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        messages.warning(request, "Bạn yêu cầu tạo báo cáo AI quá nhanh, vui lòng chờ ít phút.")
        return redirect("organizing:report", event_id=event.pk)
    data, stats, md, used_ai, err = generate_event_postmortem(event)

    EventPostMortem.objects.update_or_create(
        event=event,
        defaults={
            "executive_summary": data.get("executive_summary", ""),
            "highlights": data.get("highlights", []),
            "financial_analysis": data.get("financial_analysis", ""),
            "feedback_analysis": data.get("feedback_analysis", ""),
            "lessons_learned": data.get("lessons_learned", []),
            "action_items": data.get("action_items", []),
            "stats_snapshot": stats,
            "markdown_content": md,
            "generated_by": request.user,
        },
    )

    if used_ai:
        messages.success(request, "Đã tổng hợp Báo cáo Tổng kết Sự kiện bằng AI thành công.")
    else:
        messages.info(request, f"Đã lập Báo cáo Tổng kết mặc định từ số liệu hệ thống ({err}).")

    return redirect("organizing:report", event_id=event.pk)


@event_duty_required(EventDuty.MANAGER, "event_id")
def event_report_markdown(request, event_id):
    """F3.6 - Tải về văn bản Báo cáo Tổng kết Sự kiện dạng Markdown (.md)."""
    event = get_object_or_404(Event, pk=event_id)
    post_mortem = getattr(event, "post_mortem", None)
    if not post_mortem or not post_mortem.markdown_content:
        _, _, md, _, _ = generate_event_postmortem(event)
    else:
        md = post_mortem.markdown_content

    slug_name = slugify(event.name) or f"sukien-{event.pk}"
    response = HttpResponse(md, content_type="text/markdown; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="Bao-cao-tong-ket-{slug_name}.md"'
    return response
