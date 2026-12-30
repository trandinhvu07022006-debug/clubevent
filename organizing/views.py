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
        """Chỉ hiện sự kiện còn đang tổ chức; Trưởng ban chỉ thấy Ban mình phụ trách và người trong Ban đó."""
        super().__init__(*args, **kwargs)
        self.actor = actor
        # Chỉ sự kiện còn đang tổ chức; sự kiện đã xong/huỷ thì không giao thêm
        self.fields["event"].queryset = Event.objects.exclude(
            status__in=[EventStatus.DONE, EventStatus.CANCELLED]).order_by("starts_at")
        self.fields["event"].empty_label = "- Việc chung của CLB (không thuộc sự kiện) -"
        self.fields["event"].required = False
        self.fields["assignee"].empty_label = "- Để Ban tự nhận -"

        if actor is not None and not actor.manages_club_work:
            ban_dang_phu_trach = Department.objects.filter(lead=actor)
            self.fields["department"].queryset = ban_dang_phu_trach
            self.fields["department"].required = True
            self.fields["department"].empty_label = None
            self.fields["assignee"].queryset = (club_members().filter(
                Q(departments__in=ban_dang_phu_trach) | Q(led_departments__in=ban_dang_phu_trach))
                .distinct().order_by("full_name"))

    def clean(self):
        du_lieu = super().clean()
        nguoi_nhan_viec, ban = du_lieu.get("assignee"), du_lieu.get("department")
        if not nguoi_nhan_viec and not ban:
            raise forms.ValidationError(
                "Chọn người nhận, hoặc chọn Ban để thành viên Ban tự nhận việc.")
        bi_han_che = self.actor is not None and not self.actor.manages_club_work
        if bi_han_che and nguoi_nhan_viec and ban and not ban.has_member(nguoi_nhan_viec):
            self.add_error("assignee", f"{nguoi_nhan_viec.full_name or nguoi_nhan_viec.username} "
                                       f"không thuộc {ban.name}.")
        return du_lieu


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
        hien_tai = self.initial.get("icon")
        if hien_tai and hien_tai not in dict(DEPARTMENT_ICONS):
            self.fields["icon"].choices = [(hien_tai, "Giữ biểu tượng hiện tại"), *DEPARTMENT_ICONS]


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
        chung_tu = self.cleaned_data.get("receipt")
        if chung_tu and getattr(chung_tu, "size", 0) > 5 * 1024 * 1024:
            raise forms.ValidationError("Ảnh hoá đơn tối đa 5 MB.")
        # Hoá đơn cần đọc được chữ nên giữ độ phân giải cao hơn
        return shrink_image(chung_tu, 2000, quality=85)


@event_duty_required(EventDuty.MANAGER, "event_id")
def task_board(request, event_id):
    """F3.5 - Bảng công việc của một sự kiện, kèm % tiến độ."""
    su_kien = get_object_or_404(Event, pk=event_id)
    ds_viec = su_kien.tasks.select_related("assignee", "department")
    cong_viec = Event.load_progress([su_kien])[0]._work
    return render(request, "organizing/board.html", {
        "event": su_kien,
        "tasks": ds_viec,
        "overdue_count": cong_viec["overdue"],
        "done_count": cong_viec["done"],
        "total_count": cong_viec["total"],
        "club_items": [i for i in event_work(su_kien) if i.is_club_task],
    })


@event_duty_required(EventDuty.MANAGER, "event_id")
def task_create(request, event_id):
    """F3.1 - Trưởng BTC tạo công việc và giao người."""
    su_kien = get_object_or_404(Event, pk=event_id)
    form = TaskForm(request.POST or None)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("organizing:board", event_id=su_kien.pk)
    if request.method == "POST" and form.is_valid():
        viec = form.save(commit=False)
        viec.event = su_kien
        viec.created_by = request.user
        save_task(request.user, viec)
        messages.success(request, f"Đã tạo công việc '{viec.title}'.")
        return redirect("organizing:board", event_id=su_kien.pk)
    return render(request, "organizing/form.html", {"form": form, "event": su_kien})


@login_required
def task_update(request, pk):
    """F3.2 - Sửa công việc hoặc giao lại cho người khác."""
    viec = get_object_or_404(Task, pk=pk)
    _require_task_manager(request.user, viec)
    cu = (viec.assignee_id, viec.department_id, viec.deadline)
    # Việc chung (không thuộc sự kiện) sửa bằng form giao việc để giữ ô Sự kiện
    lop_form = TaskForm if viec.event_id else AssignForm
    form = lop_form(request.POST or None, instance=viec)
    if request.method == "POST" and form.is_valid():
        save_task(request.user, form.save(commit=False), old_assignee_id=cu[0],
                  old_department_id=cu[1], old_deadline=cu[2])
        messages.success(request, "Đã cập nhật công việc.")
        return _back_to_task_list(viec)
    return render(request, "organizing/form.html",
                  {"form": form, "event": viec.event, "task": viec})


@require_POST
@login_required
def task_delete(request, pk):
    """F3.2 - Xoá công việc. Task đã Xong thì không xoá được. Bắt buộc POST."""
    viec = get_object_or_404(Task, pk=pk)
    _require_task_manager(request.user, viec)
    if viec.status == TaskStatus.DONE:
        messages.error(request, "Công việc đã hoàn thành, không xoá được.")
    else:
        viec.delete()
        messages.success(request, "Đã xoá công việc.")
    return _back_to_task_list(viec)


@staff_required
def task_assign(request):
    """
    Giao việc: cho một sự kiện hoặc việc chung của CLB; cho một người hoặc
    cho cả một Ban. Ban chủ nhiệm giao cho bất kỳ ai; Trưởng ban giao trong
    Ban của mình. Người nhận được thông báo + email (qua save_task).
    """
    if not _can_assign(request.user):
        raise PermissionDenied("Chỉ Ban chủ nhiệm hoặc Trưởng ban được giao việc.")
    ban_dau = {}
    for khoa in ("event", "department"):
        if request.GET.get(khoa, "").isdigit():
            ban_dau[khoa] = request.GET[khoa]
    form = AssignForm(request.POST or None, initial=ban_dau, actor=request.user)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect(reverse("organizing:my_tasks") + "?view=assigned")
    if request.method == "POST" and form.is_valid():
        viec = form.save(commit=False)
        viec.created_by = request.user
        save_task(request.user, viec)
        if viec.assignee_id:
            ai_do = viec.assignee.full_name or viec.assignee.username
        else:
            ai_do = f"{viec.department.name} (chờ thành viên nhận)"
        messages.success(request, f"Đã giao '{viec.title}' cho {ai_do}.")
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
    ds_phan_cong = _can_assign(user) or bool(PermissionEngine.departments_where(user, "dept.task.assign", _preloaded=preloaded))
    trang_nha = reverse("organizing:my_tasks")
    ds_dong_du_lieu = [
        ("mine", "Việc của tôi", trang_nha, True),
        ("assigned", "Tôi đã giao", f"{trang_nha}?view=assigned", ds_phan_cong),
        ("review", "Chờ nghiệm thu", f"{trang_nha}?view=review", user.has_active_club_access),
        ("department", "Việc của Ban", reverse("operations:task_list"),
         user.has_active_club_access and not _is_pure_advisor(user, _preloaded=preloaded)),
        ("events", "Việc sự kiện", f"{trang_nha}?view=events", events_for_duty(user, EventDuty.MANAGER).exists()),
        ("archive", "Lưu trữ", f"{trang_nha}?view=archive", True),
    ]
    return [{"key": khoa, "label": nhan, "url": url, "active": khoa == active} for khoa, nhan, url, duoc_hien in ds_dong_du_lieu if duoc_hien]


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
    nguoi_dung = request.user
    da_nap_san = PermissionEngine.preload_actor_permissions(nguoi_dung)
    ds_the = work_tabs(nguoi_dung, request.GET.get("view"), preloaded=da_nap_san)
    khung_xem = next((t["key"] for t in ds_the if t["active"] and t["key"] != "department"), "")
    if not khung_xem:
        khung_xem = "mine"
        ds_the[0]["active"] = True
    if khung_xem == "assigned":
        ds_muc = [i for i in assigned_work(nguoi_dung) if not i.is_done]
    elif khung_xem == "review":
        ds_muc = review_work(nguoi_dung, PermissionEngine.departments_where(nguoi_dung, "dept.task.approve", _preloaded=da_nap_san))
    elif khung_xem == "events":
        ds_muc = events_work(events_for_duty(nguoi_dung, EventDuty.MANAGER))
    elif khung_xem == "archive":
        da_xong = {i.url: i for i in my_work(nguoi_dung, include_done=True) + assigned_work(nguoi_dung) if i.is_done}
        ds_muc = sorted(da_xong.values(), key=lambda i: i.obj.updated_at if i.is_club_task else i.obj.done_at or i.obj.created_at,
                        reverse=True)
    else:
        ds_muc = my_work(nguoi_dung)

    # Việc của các Ban mình thuộc về mà CHƯA AI NHẬN - hiện riêng để nhận nhanh
    viec_co_the_nhan = []
    if khung_xem == "mine" and (nguoi_dung.is_staff_btc or nguoi_dung.has_active_club_access):
        ban_cua_toi = Department.objects.filter(Q(members=nguoi_dung) | Q(lead=nguoi_dung)).distinct()
        viec_co_the_nhan = list(legacy_tasks().filter(department__in=ban_cua_toi, assignee__isnull=True)
                                .exclude(status=TaskStatus.DONE).select_related("event", "department", "created_by")
                                .order_by(_PRIORITY_RANK, "deadline"))

    trang_thai = request.GET.get("status", "")
    cac_so_luong = {"all": len(ds_muc), **{s.lower(): sum(1 for i in ds_muc if i.state == s) for s in TaskStatus.values}}
    if trang_thai in TaskStatus.values:
        ds_muc = [i for i in ds_muc if i.state == trang_thai]
    else:
        trang_thai = ""
    trang_hien_tai, chuoi_truy_van = paginate(request, ds_muc, per_page=40)
    return render(request, "organizing/my_tasks.html", {
        "items": trang_hien_tai, "page_obj": trang_hien_tai, "querystring": chuoi_truy_van, "tasks": [i.obj for i in trang_hien_tai],
        "overdue_count": sum(1 for i in ds_muc if i.is_overdue), "current_status": trang_thai, "view": khung_xem,
        "tabs": ds_the, "title": next(t["label"] for t in ds_the if t["key"] == khung_xem), "empty": EMPTY_WORK[khung_xem],
        "counts": cac_so_luong, "claimable": viec_co_the_nhan, "can_assign": _can_assign(nguoi_dung),
    })


@require_POST
@member_required
def task_claim(request, pk):
    """Thành viên Ban tự nhận một việc đang chờ của Ban."""
    viec = get_object_or_404(Task.objects.select_related("department"), pk=pk)
    if claim_task(request.user, viec):
        messages.success(request, f"Bạn đã nhận việc '{viec.title}'.")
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
    ds_dong_du_lieu = departments_with_stats()
    ma_cua_toi = set(Department.objects.filter(
        Q(members=request.user) | Q(lead=request.user)).values_list("pk", flat=True))
    for d in ds_dong_du_lieu:
        d.is_mine = d.pk in ma_cua_toi
    ds_dong_du_lieu.sort(key=lambda d: (not d.is_mine, d.order, d.name))
    return render(request, "organizing/department_list.html", {
        "departments": ds_dong_du_lieu,
        "mine_count": len(ma_cua_toi),
        "closed": Department.objects.filter(canonical__is_active=False) if request.user.manages_departments else [],
    })


@member_required
def department_detail(request, slug):
    """Trang của một Ban: thành viên, việc đang treo chờ nhận, tiến độ."""
    ban = get_object_or_404(Department.objects.select_related("lead"), slug=slug)
    trang_thai = request.GET.get("status", "")
    trang_thai = trang_thai if trang_thai in TaskStatus.values else ""
    cong_viec = department_work(ban.canonical) if ban.canonical_id else []
    ds_tinh_trang = [i.state for i in cong_viec] if ban.canonical_id else list(legacy_tasks().filter(department=ban).values_list("status", flat=True))
    cac_so_luong = {"all": len(ds_tinh_trang), **{s.lower(): ds_tinh_trang.count(s) for s in TaskStatus.values}}
    ds_viec = legacy_tasks().filter(department=ban).select_related("event", "assignee", "created_by").order_by(
        _OPEN_FIRST, _PRIORITY_RANK, "deadline", "id")
    ds_viec = list(ds_viec.filter(status=trang_thai) if trang_thai else ds_viec)
    for t in ds_viec:
        t.claimable = t.can_be_claimed_by(request.user)
    # Số liệu tính đủ mọi việc; tên việc của Ban chỉ hiện cho người được xem việc đó.
    xem_tat_ca = ban.canonical_id and (
        PermissionEngine.authorize(request.user, "dept.task.view_all", department=ban.canonical)
        or PermissionEngine.authorize(request.user, "club.dept.supervise_ops"))
    cua_toi = set() if xem_tat_ca else {i.obj.pk for i in my_work(request.user, include_done=True) if i.is_club_task}
    muc_cap_clb = [i for i in cong_viec if i.is_club_task and (xem_tat_ca or i.obj.pk in cua_toi) and (not trang_thai or i.state == trang_thai)]
    thong_ke = departments_with_stats(Department.objects.filter(pk=ban.pk))[0]

    moi_nguoi = sorted(department_people(ban),
                       key=lambda u: (u.pk != ban.lead_id, u.full_name or u.username))
    # Số việc đang mở của từng người trong Ban - để Trưởng ban chia việc đều tay
    khoi_luong = dict(Task.objects.filter(department=ban, assignee__in=moi_nguoi)
                      .exclude(status=TaskStatus.DONE)
                      .values_list("assignee").annotate(n=Count("id")))
    khoi_luong_clb = dict(club_tasks().exclude(workflow_status__in=CLOSED).filter(
        department=ban.canonical_id, assignees__is_active=True).values_list("assignees__user").annotate(n=Count("id")))
    for u in moi_nguoi:
        u.open_load = khoi_luong.get(u.pk, 0) + khoi_luong_clb.get(u.pk, 0)

    return render(request, "organizing/department_detail.html", {
        "dept": ban,
        "tasks": ds_viec,
        "counts": cac_so_luong,
        "current_status": trang_thai,
        "club_items": muc_cap_clb,
        "hidden_count": sum(1 for i in cong_viec if i.is_club_task) if not xem_tat_ca and not muc_cap_clb else 0,
        "progress": thong_ke.progress,
        "overdue_count": thong_ke.task_overdue,
        "unclaimed_count": thong_ke.task_unclaimed,
        "people": moi_nguoi,
        "is_member": ban.has_member(request.user),
        "can_manage": ban.is_managed_by(request.user),
    })


@department_manager_required
def department_create(request):
    """Tạo Ban mới; bấm gửi hai lần chỉ tạo một Ban."""
    form = DepartmentForm(request.POST or None)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("organizing:department_list")
    if request.method == "POST" and form.is_valid():
        try:
            phong_ban = structure.create_department(request.user, **form.cleaned_data)
        except GovernanceError as exc:
            form.add_error("name", str(exc))
        else:
            messages.success(request, f"Đã thành lập {phong_ban.name}. Tiếp theo hãy thêm thành viên và "
                                      "bổ nhiệm Trưởng ban ở trang Tổ chức và phân quyền.")
            return redirect(phong_ban.legacy_department)
    return render(request, "organizing/department_form.html", {"form": form})


@department_manager_required
def department_update(request, slug):
    """Sửa thông tin Ban và cho thấy các việc còn mở phải xử lý trước khi ngừng hoặc hợp nhất Ban."""
    ban = get_object_or_404(Department.objects.select_related("canonical"), slug=slug)
    hien_tai = canonical_department_for(ban)
    form = DepartmentForm(request.POST or None, initial={
        "name": hien_tai.name, "short_description": hien_tai.short_description,
        "icon": hien_tai.icon, "display_order": hien_tai.display_order,
    } if hien_tai else {
        "name": ban.name, "short_description": ban.description, "icon": ban.icon, "display_order": ban.order})
    if request.method == "POST" and form.is_valid():
        try:
            phong_ban = structure.update_department(request.user, structure.official(ban), **form.cleaned_data)
        except GovernanceError as exc:
            form.add_error("name", str(exc))
        else:
            messages.success(request, f"Đã cập nhật {phong_ban.name}.")
            return redirect(phong_ban.legacy_department)
    nguoi_khac = OfficialDepartment.objects.filter(is_active=True)
    return render(request, "organizing/department_form.html", {
        "form": form, "dept": ban, "active": hien_tai is None or hien_tai.is_active,
        "open_items": structure.open_items(hien_tai) if hien_tai else [],
        "targets": nguoi_khac.exclude(pk=hien_tai.pk) if hien_tai else [],
    })


def _change_structure(request, slug, action, success):
    """Chạy một quyết định về cơ cấu Ban rồi quay lại danh sách; bị từ chối thì ở lại trang sửa."""
    phong_ban = structure.official(get_object_or_404(Department, slug=slug))
    try:
        action(phong_ban)
    except GovernanceError as exc:
        messages.error(request, str(exc))
        return redirect("organizing:department_update", slug=slug)
    messages.success(request, success(phong_ban))
    return redirect("organizing:department_list")


@require_POST
@department_manager_required
def department_merge(request, slug):
    ban_dich = get_object_or_404(OfficialDepartment, pk=request.POST.get("target") or 0)
    return _change_structure(
        request, slug,
        lambda d: structure.merge_department(request.user, d, ban_dich, reason=request.POST.get("reason", "")),
        lambda d: f"Đã hợp nhất {d.name} vào {ban_dich.name}. Chức vụ ở Ban cũ đã kết thúc, "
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
    viec = get_object_or_404(Task, pk=pk)
    muon_json = request.headers.get("Accept") == "application/json"

    if not viec.can_be_edited_by(request.user):
        if muon_json:
            return JsonResponse({"error": "Bạn không phụ trách công việc này."}, status=403)
        messages.error(request, "Bạn không phụ trách công việc này.")
        return redirect("organizing:my_tasks")

    trang_thai_moi = request.POST.get("status", "")
    if trang_thai_moi not in TaskStatus.values:
        if muon_json:
            return JsonResponse({"error": "Trạng thái không hợp lệ."}, status=400)
        messages.error(request, "Trạng thái không hợp lệ.")
        return redirect("organizing:my_tasks")

    viec.note = request.POST.get("note", viec.note)[:255]
    viec.mark(trang_thai_moi)
    tin_nhan = f"'{viec.title}' → {viec.get_status_display()}."
    if muon_json:
        cac_so_luong = None
        thu_tu_cot = []
        if viec.event_id:
            cong_viec = event_progress([viec.event_id])[viec.event_id]
            cac_so_luong = {k: cong_viec[k] for k in ("total", "done", "overdue", "percent")}
            thu_tu_cot = list(viec.event.tasks.filter(status=viec.status).values_list("pk", flat=True))
        return JsonResponse({
            "status": viec.status, "message": tin_nhan, "counts": cac_so_luong,
            "is_overdue": viec.is_overdue, "column_order": thu_tu_cot,
        })
    messages.success(request, tin_nhan)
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
    su_kien = get_object_or_404(Event, pk=event_id)

    # Bước 2: người dùng đã tick chọn và bấm Lưu
    if request.method == "POST" and request.POST.get("action") == "save":
        ds_tieu_de = request.POST.getlist("title")
        ds_ngay = request.POST.getlist("days_before")
        ds_ghi_chu = request.POST.getlist("note")
        ds_ma_ban = request.POST.getlist("department_id")
        ds_uu_tien = request.POST.getlist("priority")
        da_chon = request.POST.getlist("chosen")  # index các dòng được tick

        moi_tao = 0
        for vi_tri in da_chon:
            try:
                i = int(vi_tri)
                tieu_de = ds_tieu_de[i].strip()
            except (ValueError, IndexError):
                continue
            if not tieu_de:
                continue
            try:
                so_ngay_truoc = int(ds_ngay[i])
            except (ValueError, IndexError):
                so_ngay_truoc = 0

            id_ban = None
            if i < len(ds_ma_ban) and ds_ma_ban[i].isdigit():
                id_ban = int(ds_ma_ban[i])
            muc_uu_tien = (ds_uu_tien[i] if i < len(ds_uu_tien)
                           and ds_uu_tien[i] in TaskPriority.values
                           else TaskPriority.NORMAL)

            Task.objects.create(
                event=su_kien,
                department_id=id_ban,
                priority=muc_uu_tien,
                title=tieu_de[:200],
                description=ds_ghi_chu[i][:500] if i < len(ds_ghi_chu) else "",
                deadline=su_kien.starts_at - timezone.timedelta(days=so_ngay_truoc),
                created_by_ai=True,
                created_by=request.user,
            )
            moi_tao += 1

        messages.success(request, f"Đã thêm {moi_tao} công việc vào sự kiện.")
        return redirect("organizing:board", event_id=su_kien.pk)

    # Bước 1: gọi AI lấy gợi ý
    from core.security import is_rate_limited
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        from aiassist.services import FALLBACK_TASKS, _clean_tasks
        so_ngay_con_lai = max((su_kien.starts_at - timezone.now()).days, 0)
        bang_tra_ban = {d.name: d.pk for d in Department.objects.active()}
        ds_viec = _clean_tasks(FALLBACK_TASKS[:8], so_ngay_con_lai, valid_departments=bang_tra_ban)
        co_goi_ai, thong_bao_loi = False, "Bạn gọi AI quá nhanh, vui lòng chờ ít phút."
    else:
        ds_viec, co_goi_ai, thong_bao_loi = suggest_tasks(su_kien)
    if not co_goi_ai:
        # FALLBACK: vẫn có danh sách mặc định để dùng, chỉ báo cho user biết
        messages.warning(
            request,
            f"{thong_bao_loi} Danh sách dưới đây lấy từ mẫu có sẵn, bạn vẫn chọn, sửa rồi lưu bình thường."
        )

    # Tính sẵn deadline để user thấy ngày cụ thể chứ không phải "trước 14 ngày"
    for t in ds_viec:
        t["deadline"] = su_kien.starts_at - timezone.timedelta(days=t["days_before"])

    ds_phong_ban = Department.objects.active()
    return render(request, "organizing/ai_suggest.html", {
        "event": su_kien, "tasks": ds_viec, "used_ai": co_goi_ai,
        "departments": ds_phong_ban,
        "priorities": TaskPriority.choices,
    })


# ---------------------------------------------------------------------------
# NGÂN SÁCH SỰ KIỆN - chỉ Trưởng BTC trở lên (dữ liệu tài chính)
# ---------------------------------------------------------------------------
@event_duty_required(EventDuty.MANAGER, "event_id")
def budget(request, event_id):
    """Tổng quan thu - chi - lãi/lỗ và danh sách khoản chi của sự kiện."""
    su_kien = get_object_or_404(Event, pk=event_id)
    tom_tat = budget_summary(su_kien)
    return render(request, "organizing/budget.html", {
        "event": su_kien,
        "summary": tom_tat,
        "expenses": su_kien.expenses.select_related("paid_by"),
    })


@event_duty_required(EventDuty.MANAGER, "event_id")
def expense_create(request, event_id):
    """Ghi khoản chi của sự kiện; chỉ người được giao quản lý sự kiện đó mới vào được."""
    su_kien = get_object_or_404(Event, pk=event_id)
    form = ExpenseForm(request.POST or None, request.FILES or None,
                       initial={"paid_by": request.user})
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("organizing:budget", event_id=su_kien.pk)
    if request.method == "POST" and form.is_valid():
        khoan_chi = form.save(commit=False)
        khoan_chi.event = su_kien
        khoan_chi.created_by = request.user
        save_expense(request.user, khoan_chi, is_new=True)
        messages.success(request, f"Đã ghi khoản chi '{khoan_chi.title}'.")
        return redirect("organizing:budget", event_id=su_kien.pk)
    return render(request, "organizing/expense_form.html",
                  {"form": form, "event": su_kien})


@login_required
def expense_update(request, pk):
    khoan_chi = get_object_or_404(Expense.objects.select_related("event"), pk=pk)
    require_duty(request.user, khoan_chi.event, EventDuty.MANAGER)
    form = ExpenseForm(request.POST or None, request.FILES or None, instance=khoan_chi)
    if request.method == "POST" and form.is_valid():
        save_expense(request.user, form.save(commit=False), is_new=False)
        messages.success(request, "Đã cập nhật khoản chi.")
        return redirect("organizing:budget", event_id=khoan_chi.event_id)
    return render(request, "organizing/expense_form.html",
                  {"form": form, "event": khoan_chi.event, "expense": khoan_chi})


@require_POST
@login_required
def expense_delete(request, pk):
    khoan_chi = get_object_or_404(Expense.objects.select_related("event"), pk=pk)
    require_duty(request.user, khoan_chi.event, EventDuty.MANAGER)
    ma_su_kien = khoan_chi.event_id
    delete_expense(request.user, khoan_chi)
    messages.success(request, "Đã xoá khoản chi.")
    return redirect("organizing:budget", event_id=ma_su_kien)


def _serve_expense_receipt(user, expense: Expense):
    """Phục vụ tệp hóa đơn từ kho lưu trữ mật (SEC-01)."""
    from organization.permissions import PermissionEngine

    if not PermissionEngine.authorize(user, "club.finance.view_summary"):
        require_duty(user, expense.event, EventDuty.MANAGER)
    if not expense.receipt:
        raise Http404("Khoản chi này không có ảnh hoá đơn.")
    try:
        tep_dang_mo = expense.receipt.open("rb")
    except FileNotFoundError as exc:
        raise Http404("Không tìm thấy tệp hoá đơn trên máy chủ.") from exc
    loai_noi_dung, _ = mimetypes.guess_type(expense.receipt.name)
    phan_hoi = FileResponse(
        tep_dang_mo,
        content_type=loai_noi_dung or "application/octet-stream",
    )
    phan_hoi["X-Content-Type-Options"] = "nosniff"
    phan_hoi["Cache-Control"] = "private, no-store"
    return phan_hoi


@login_required
def expense_receipt(request, pk):
    """SEC-01 - Chỉ Trưởng BTC / người có quyền tài chính mới xem được hoá đơn."""
    khoan_chi = get_object_or_404(Expense, pk=pk)
    return _serve_expense_receipt(request.user, khoan_chi)


@login_required
def private_vault_receipt(request, rel_path):
    """SEC-01 - Chặn truy cập trực tiếp đường dẫn từ widget form nếu không đủ quyền."""
    khoan_chi = Expense.objects.filter(receipt=rel_path).first()
    if khoan_chi is None:
        raise Http404("Không tìm thấy chứng từ.")
    return _serve_expense_receipt(request.user, khoan_chi)


@event_duty_required(EventDuty.MANAGER, "event_id")
def budget_csv(request, event_id):
    """Xuất bảng chi tiêu ra CSV để nộp quyết toán (SEC-02: chống CSV Injection)."""
    su_kien = get_object_or_404(Event, pk=event_id)
    tom_tat = budget_summary(su_kien)
    phan_hoi = HttpResponse(content_type="text/csv; charset=utf-8")
    phan_hoi["Content-Disposition"] = f'attachment; filename="ngan-sach-{su_kien.pk}.csv"'
    phan_hoi.write("\ufeff")
    bo_ghi = csv.writer(phan_hoi)
    bo_ghi.writerow(["Ngày chi", "Khoản chi", "Hạng mục", "Số tiền", "Người chi",
                     "Ghi chú"])
    for e in su_kien.expenses.select_related("paid_by"):
        bo_ghi.writerow(safe_csv_row([
            e.spent_on.strftime("%d/%m/%Y"),
            e.title,
            e.get_category_display(),
            e.amount,
            e.paid_by.full_name if e.paid_by else "",
            e.note,
        ]))
    bo_ghi.writerow([])
    bo_ghi.writerow(safe_csv_row(["", "Tổng thu (vé đã xác nhận)", "", tom_tat["income"]]))
    bo_ghi.writerow(safe_csv_row(["", "Tổng chi", "", tom_tat["spent"]]))
    bo_ghi.writerow(safe_csv_row(["", "Chênh lệch", "", tom_tat["balance"]]))
    return phan_hoi


@event_duty_required(EventDuty.MANAGER, "event_id")
def event_report(request, event_id):
    """F3.6 - Trang Dashboard Báo cáo Tổng kết Sự kiện (Post-Mortem Executive Report)."""
    su_kien = get_object_or_404(Event, pk=event_id)
    tong_ket_sau_su_kien = getattr(su_kien, "post_mortem", None)

    # Nếu chưa tạo báo cáo AI, chuẩn bị sẵn bản preview các số liệu thực tế
    thong_ke = {}
    if tong_ket_sau_su_kien:
        thong_ke = tong_ket_sau_su_kien.stats_snapshot or {}
    else:
        thong_ke = event_report_stats(su_kien)

    return render(request, "organizing/event_report.html", {
        "event": su_kien,
        "post_mortem": tong_ket_sau_su_kien,
        "stats": thong_ke,
    })


@require_POST
@event_duty_required(EventDuty.MANAGER, "event_id")
def event_report_generate(request, event_id):
    """F3.6 - Kích hoạt AI tổng hợp báo cáo tổng kết sự kiện từ 4 nguồn dữ liệu."""
    from core.security import is_rate_limited
    su_kien = get_object_or_404(Event, pk=event_id)
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        messages.warning(request, "Bạn yêu cầu tạo báo cáo AI quá nhanh, vui lòng chờ ít phút.")
        return redirect("organizing:report", event_id=su_kien.pk)
    du_lieu, thong_ke, md, co_goi_ai, loi = generate_event_postmortem(su_kien)

    EventPostMortem.objects.update_or_create(
        event=su_kien,
        defaults={
            "executive_summary": du_lieu.get("executive_summary", ""),
            "highlights": du_lieu.get("highlights", []),
            "financial_analysis": du_lieu.get("financial_analysis", ""),
            "feedback_analysis": du_lieu.get("feedback_analysis", ""),
            "lessons_learned": du_lieu.get("lessons_learned", []),
            "action_items": du_lieu.get("action_items", []),
            "stats_snapshot": thong_ke,
            "markdown_content": md,
            "generated_by": request.user,
        },
    )

    if co_goi_ai:
        messages.success(request, "Đã tổng hợp Báo cáo Tổng kết Sự kiện bằng AI thành công.")
    else:
        messages.info(request, f"Đã lập Báo cáo Tổng kết mặc định từ số liệu hệ thống ({loi}).")

    return redirect("organizing:report", event_id=su_kien.pk)


@event_duty_required(EventDuty.MANAGER, "event_id")
def event_report_markdown(request, event_id):
    """F3.6 - Tải về văn bản Báo cáo Tổng kết Sự kiện dạng Markdown (.md)."""
    su_kien = get_object_or_404(Event, pk=event_id)
    tong_ket_sau_su_kien = getattr(su_kien, "post_mortem", None)
    if not tong_ket_sau_su_kien or not tong_ket_sau_su_kien.markdown_content:
        _, _, md, _, _ = generate_event_postmortem(su_kien)
    else:
        md = tong_ket_sau_su_kien.markdown_content

    ten_duong_dan = slugify(su_kien.name) or f"sukien-{su_kien.pk}"
    phan_hoi = HttpResponse(md, content_type="text/markdown; charset=utf-8")
    phan_hoi["Content-Disposition"] = f'attachment; filename="Bao-cao-tong-ket-{ten_duong_dan}.md"'
    return phan_hoi
