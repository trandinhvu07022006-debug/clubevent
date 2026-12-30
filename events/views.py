"""View cho M2 - Quản lý sự kiện."""
import calendar as pycalendar
from datetime import date, datetime

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import lead_required
from core import once
from core.pagination import paginate
from core.qr import qr_data_uri
from feedback.services import event_statistics
from operations.services import open_event_file, propose_event
from organization.services import GovernanceError
from registrations.models import TicketStatus, WaitlistEntry, WaitlistStatus

from .agenda import KINDS, Entry, agenda
from .access import (can_create_events, can_do, event_duty_required, events_for_duty, has_club_wide_duty,
                     needs_approval, planning_departments, require_duty)
from .forms import EventForm, EventStaffForm, TicketTypeForm
from .models import (CATEGORY_ICONS, Event, EventCategory, EventDuty, EventStaff,
                     EventStatus, EventVisibility, TicketType,
                     can_view_internal_events)
from .services import (EventError, assign_event_staff, cert_token, certificate_ticket, change_event_status, event_ics,
                       events_for_calendar, mask_mssv, remove_event_staff,
                       save_ticket_type, upcoming_for_user, verify_certificate)


def event_list(request):
    """F2.5 - Danh sách sự kiện, có lọc trạng thái và tìm theo tên."""
    status = request.GET.get("status", "")
    keyword = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    when = request.GET.get("when", "")
    # Giá trị lạ trên URL -> bỏ qua, không lỗi
    if status not in EventStatus.values:
        status = ""
    if category not in EventCategory.values:
        category = ""

    events = Event.objects.prefetch_related("ticket_types")
    # INT-01: Khách / Guest chưa là thành viên CLB chỉ thấy sự kiện CÔNG KHAI
    if not can_view_internal_events(request.user):
        events = events.filter(visibility=EventVisibility.PUBLIC)
    # Người thường không thấy sự kiện đang chuẩn bị (bản nháp của BTC)
    if not (request.user.is_authenticated and request.user.is_staff_btc):
        events = events.exclude(status=EventStatus.DRAFT)
    if status:
        events = events.filter(status=status)
    if category:
        events = events.filter(category=category)
    now = timezone.now()
    if when in ("upcoming", "ongoing", "past"):
        events = Event.in_period(events, when, now)
    elif when == "attended" and request.user.is_authenticated:
        events = events.filter(tickets__user=request.user, tickets__status=TicketStatus.CHECKED_IN).distinct()
    else:
        when = ""
        events = Event.nearest_first(events, now)
    if keyword:
        events = events.filter(Q(name__icontains=keyword)
                               | Q(location__icontains=keyword)
                               | Q(description__icontains=keyword))

    page_obj, querystring = paginate(request, events, per_page=9)
    return render(request, "events/list.html", {
        "events": page_obj,          # lặp qua page_obj cho ra các item của trang
        "page_obj": page_obj,
        "querystring": querystring,
        "statuses": EventStatus.choices,
        "categories": [(v, l, CATEGORY_ICONS[v]) for v, l in EventCategory.choices],
        "current_status": status,
        "current_category": category,
        "current_when": when,
        "keyword": keyword,
        "upcoming_mine": upcoming_for_user(request.user),
        "can_create": can_create_events(request.user),
    })


def event_detail(request, pk):
    """F2.5 - Chi tiết sự kiện, hiển thị số chỗ còn lại từng loại vé."""
    event = get_object_or_404(
        Event.objects.prefetch_related("ticket_types"), pk=pk)

    user = request.user
    # INT-01: Sự kiện nội bộ không lộ ra cho khách vãng lai / Guest
    if event.visibility == EventVisibility.INTERNAL and not can_view_internal_events(user):
        raise Http404
    # Bản nháp chỉ BTC xem được
    if event.status == EventStatus.DRAFT and not (
            user.is_authenticated and user.is_staff_btc) and not can_do(user, event, EventDuty.CHECKIN):
        raise Http404

    # Số vé user đang giữ, để biết còn được đặt bao nhiêu
    my_tickets = []
    my_waitlist = {}
    can_certificate = False
    if user.is_authenticated:
        my_tickets = event.tickets.filter(user=user).exclude(status="CANCELLED")
        # F4.8 - lượt chờ của user theo từng loại vé, kèm vị trí hiện tại
        for entry in WaitlistEntry.objects.filter(
                user=user, ticket_type__event=event, status=WaitlistStatus.WAITING):
            my_waitlist[entry.ticket_type_id] = entry
        can_certificate = certificate_ticket(user, event) is not None

    ticket_types = list(event.ticket_types.all())
    for tt in ticket_types:
        tt.my_wait = my_waitlist.get(tt.pk)

    my_ticket_count = len(my_tickets)
    limit = event.ticket_limit
    can_manage = can_do(user, event, EventDuty.MANAGER)
    approval = getattr(event, "club_profile", None) if can_manage and event.status == EventStatus.DRAFT else None
    unapproved = can_manage and (approval is not None or needs_approval(user, event))
    return render(request, "events/detail.html", {
        "approval": approval,
        "unapproved": unapproved,
        "can_submit": unapproved and (approval is None or approval.approval_status in ("DRAFT", "REJECTED")),
        "next_statuses": [(s, label) for s, label in event.next_statuses()
                          if s != EventStatus.OPEN or not unapproved] if can_manage else [],
        "event": event,
        "ticket_types": ticket_types,
        "has_available": any(not tt.is_sold_out for tt in ticket_types),
        "my_ticket_count": my_ticket_count,
        "max_tickets": limit,
        "can_book_more": max(limit - my_ticket_count - len(my_waitlist), 0),
        "can_certificate": can_certificate,
        "share_url": request.build_absolute_uri(event.get_absolute_url()),
        "can_manage": can_manage,
        "can_checkin": can_do(user, event, EventDuty.CHECKIN),
        "can_payment": can_do(user, event, EventDuty.PAYMENT),
        "stat": event_statistics(event) if can_manage else None,
    })


@login_required
def event_create(request):
    """F2.1 - Tạo sự kiện mới, trạng thái ban đầu là Đang chuẩn bị. Sự kiện của Ban kèm hồ sơ chờ duyệt."""
    if not can_create_events(request.user):
        raise PermissionDenied("Bạn chưa được giao lập kế hoạch sự kiện.")
    departments = [] if has_club_wide_duty(request.user, EventDuty.MANAGER) else planning_departments(request.user)
    form = EventForm(request.POST or None, request.FILES or None, departments=departments)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("events:list")
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        event.created_by = request.user
        with transaction.atomic():
            event.save()
            if departments:
                open_event_file(request.user, event, form.cleaned_data.get("lead_department") or departments[0])
        messages.success(request, "Đã tạo sự kiện. Bước tiếp theo: thêm loại vé rồi "
                                  + ("gửi Ban Chủ nhiệm duyệt." if departments else "mở đăng ký."))
        return redirect("events:detail", pk=event.pk)
    return render(request, "events/form.html", {"form": form, "is_new": True, "needs_review": bool(departments)})


@event_duty_required(EventDuty.MANAGER)
def event_update(request, pk):
    """F2.3 - Sửa sự kiện. Không sửa được sự kiện đã huỷ hoặc đã diễn ra."""
    event = get_object_or_404(Event, pk=pk)
    if event.status in (EventStatus.CANCELLED, EventStatus.DONE):
        messages.error(request, "Không sửa được sự kiện đã huỷ hoặc đã diễn ra.")
        return redirect("events:detail", pk=pk)

    form = EventForm(request.POST or None, request.FILES or None, instance=event)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã cập nhật sự kiện.")
        return redirect("events:detail", pk=pk)
    return render(request, "events/form.html",
                  {"form": form, "event": event, "is_new": False})


@require_POST
@event_duty_required(EventDuty.MANAGER)
def event_submit(request, pk):
    """Gửi sự kiện của Ban cho Ban Chủ nhiệm duyệt."""
    event = get_object_or_404(Event, pk=pk)
    try:
        propose_event(request.user, event)
    except GovernanceError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Đã gửi Ban Chủ nhiệm duyệt. Bạn sẽ nhận thông báo khi có kết quả.")
    return redirect("events:detail", pk=pk)


@require_POST
@event_duty_required(EventDuty.MANAGER)
def event_set_status(request, pk):
    """
    F2.4 - Chuyển trạng thái sự kiện, kiểm tra qua bảng ALLOWED_TRANSITIONS.

    Nhờ máy trạng thái mà không thể nhảy trạng thái sai, ví dụ từ Đã huỷ
    quay lại Mở đăng ký.
    """
    event = get_object_or_404(Event, pk=pk)
    old = event.get_status_display()
    try:
        event = change_event_status(request.user, event, request.POST.get("status", ""))
    except EventError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Trạng thái: {old} -> {event.get_status_display()}.")
    return redirect("events:detail", pk=pk)


def _tickets_tab(pk):
    """Quay lại đúng thẻ Loại vé, để người dùng thấy ngay việc mình vừa làm."""
    return redirect(reverse("events:detail", args=[pk]) + "#dang-ky")


@event_duty_required(EventDuty.MANAGER)
def ticket_type_create(request, pk):
    """F2.2 - Thêm loại vé cho sự kiện."""
    event = get_object_or_404(Event, pk=pk)
    # Chặn ở server, không chỉ ẩn nút trên giao diện
    if event.status in (EventStatus.CANCELLED, EventStatus.DONE):
        messages.error(request, "Không thêm loại vé cho sự kiện đã huỷ hoặc đã diễn ra.")
        return _tickets_tab(pk)
    form = TicketTypeForm(request.POST or None, event=event)
    if request.method == "POST" and form.is_valid():
        ticket_type = form.save(commit=False)
        ticket_type.event = event
        ticket_type.save()
        messages.success(request, f"Đã thêm loại vé '{ticket_type.name}'.")
        return _tickets_tab(pk)
    return render(request, "events/ticket_type_form.html",
                  {"form": form, "event": event})


@login_required
def ticket_type_update(request, pk):
    """Sửa loại vé. Tăng số lượng thì người đang chờ được cấp vé ngay."""
    ticket_type = get_object_or_404(TicketType.objects.select_related("event"), pk=pk)
    event = ticket_type.event
    require_duty(request.user, event, EventDuty.MANAGER)
    if event.status in (EventStatus.CANCELLED, EventStatus.DONE):
        messages.error(request, "Không sửa loại vé của sự kiện đã huỷ hoặc đã diễn ra.")
        return _tickets_tab(event.pk)
    form = TicketTypeForm(request.POST or None, instance=ticket_type, event=event)
    if request.method == "POST" and form.is_valid():
        try:
            promoted = save_ticket_type(request.user, pk, **form.cleaned_data)
        except EventError as exc:
            form.add_error("quota", str(exc))
        else:
            extra = f" Đã cấp vé cho {promoted} người trong danh sách chờ." if promoted else ""
            messages.success(request, f"Đã lưu loại vé '{form.cleaned_data['name']}'.{extra}")
            return _tickets_tab(event.pk)
    return render(request, "events/ticket_type_form.html",
                  {"form": form, "event": event, "ticket_type": ticket_type})


@event_duty_required(EventDuty.MANAGER)
def event_staff(request, pk):
    """Phân công người phụ trách cho riêng sự kiện này."""
    event = get_object_or_404(Event, pk=pk)
    form = EventStaffForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        assign_event_staff(request.user, event, form.cleaned_data["user"],
                           form.cleaned_data["duty"])
        messages.success(request, "Đã phân công. Người này nhận được thông báo.")
        return redirect("events:staff", pk=pk)
    return render(request, "events/staff.html", {
        "event": event, "form": form, "can_manage": True,
        "staff": event.staff.select_related("user", "assigned_by"),
    })


@require_POST
@login_required
def event_staff_remove(request, pk):
    row = get_object_or_404(EventStaff.objects.select_related("event", "user"), pk=pk)
    require_duty(request.user, row.event, EventDuty.MANAGER)
    remove_event_staff(request.user, row)
    messages.success(request, "Đã thu hồi phân công.")
    return redirect("events:staff", pk=row.event_id)


@require_POST
@login_required
def ticket_type_delete(request, pk):
    """Xoá loại vé. Không xoá được nếu đã có người đặt. Bắt buộc POST (chống CSRF qua link)."""
    ticket_type = get_object_or_404(TicketType.objects.select_related("event"), pk=pk)
    event_id = ticket_type.event_id
    require_duty(request.user, ticket_type.event, EventDuty.MANAGER)
    if ticket_type.sold > 0:
        messages.error(request,
                       "Loại vé này đã có người đăng ký, không xoá được.")
    else:
        ticket_type.delete()
        messages.success(request, "Đã xoá loại vé.")
    return _tickets_tab(event_id)


@lead_required
def dashboard(request):
    """F6.3 + F6.4 - Trang thống kê tổng hợp cho Trưởng BTC."""
    from feedback.services import semester_overview

    mine = events_for_duty(request.user, EventDuty.MANAGER)
    rows = semester_overview(mine)

    # Tính KPI tổng quan
    total_sold = sum(r["sold"] for r in rows)
    total_revenue = sum(r["revenue"] for r in rows)
    total_checked = sum(r["checked_in"] for r in rows)
    checkin_rate = round(total_checked * 100 / total_sold) if total_sold else 0

    # Dữ liệu cho biểu đồ. Truyền sang template bằng |json_script để tránh XSS
    # khi tên sự kiện có ký tự đặc biệt. Tên dài thì cắt bớt cho nhãn đỡ tràn.
    def short(name, limit=28):
        return name if len(name) <= limit else name[:limit - 1] + "…"

    checkin_chart = {
        "labels": [short(r["event"].name) for r in rows],
        "checked": [r["checked_in"] for r in rows],
        "remaining": [max(r["sold"] - r["checked_in"], 0) for r in rows],
    }

    # Chỉ vẽ sự kiện đã có đánh giá, tránh những thanh bằng 0 vô nghĩa
    rated = [r for r in rows if r["rating_avg"]]
    rating_chart = {
        "labels": [short(r["event"].name) for r in rated],
        "values": [r["rating_avg"] for r in rated],
        "counts": [r["rating_count"] for r in rated],
    }

    return render(request, "events/dashboard.html", {
        "rows": rows,
        "checkin_chart": checkin_chart,
        "rating_chart": rating_chart,
        "upcoming": mine.filter(
            status=EventStatus.OPEN, starts_at__gt=timezone.now()).count(),
        "total_sold": total_sold,
        "total_revenue": total_revenue,
        "total_checked": total_checked,
        "checkin_rate": checkin_rate,
    })


def event_ics_download(request, pk):
    """F7.4 - Tải file lịch .ics. Bản nháp chỉ BTC tải được; sự kiện nội bộ ẩn với khách."""
    event = get_object_or_404(Event, pk=pk)
    if event.visibility == EventVisibility.INTERNAL and not can_view_internal_events(request.user):
        raise Http404
    if event.status == EventStatus.DRAFT and not (
            request.user.is_authenticated and request.user.is_staff_btc):
        raise Http404
    response = HttpResponse(event_ics(event),
                            content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="su-kien-{event.pk}.ics"'
    return response


def event_calendar(request):
    """Lịch theo tháng: sự kiện, lịch tập, đào tạo, casting, ca trực và hạn việc của người xem."""
    today = timezone.localdate()
    try:
        year = int(request.GET.get("y", today.year))
        month = int(request.GET.get("m", today.month))
        date(year, month, 1)
    except (TypeError, ValueError):
        year, month = today.year, today.month

    tz = timezone.get_current_timezone()
    start = datetime(year, month, 1, tzinfo=tz)
    end = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=tz)
    kind, only_mine = request.GET.get("loai", ""), request.GET.get("cua-toi") == "1"
    kind = kind if kind in KINDS else ""
    if request.user.is_authenticated:
        entries = agenda(request.user, start, end, kind=kind, only_mine=only_mine)
        kinds = KINDS if request.user.is_club_member else {k: KINDS[k] for k in ("event", "casting")}
    else:
        entries, kinds, kind, only_mine = [
            Entry("event", e.name, e.starts_at, e.effective_ends_at, e.get_absolute_url(), e.location,
                  status=e.get_status_display(), cancelled=e.status == EventStatus.CANCELLED)
            for e in events_for_calendar(request.user, year, month)], {}, "", False
    by_day = {}
    for entry in entries:
        by_day.setdefault(entry.day.day, []).append(entry)

    weeks = []
    for week in pycalendar.Calendar(firstweekday=0).monthdayscalendar(year, month):
        weeks.append([{"day": d, "entries": by_day.get(d, []),
                       "is_today": (year, month, d) == (today.year, today.month, today.day)}
                      for d in week])

    prev_y, prev_m = (year - 1, 12) if month == 1 else (year, month - 1)
    next_y, next_m = (year + 1, 1) if month == 12 else (year, month + 1)
    return render(request, "events/calendar.html", {
        "weeks": weeks, "year": year, "month": month,
        "prev": {"y": prev_y, "m": prev_m}, "next": {"y": next_y, "m": next_m},
        "today": today,
        "weekdays": ["T2", "T3", "T4", "T5", "T6", "T7", "CN"],
        "entries": entries, "kinds": kinds, "kind": kind, "only_mine": only_mine,
        "clashes": [e for e in entries if e.clash],
        "filters": (f"&loai={kind}" if kind else "") + ("&cua-toi=1" if only_mine else ""),
    })


@login_required
def certificate(request, pk):
    """F8.2 - Giấy chứng nhận tham gia, trang HTML in được (A4 ngang)."""
    event = get_object_or_404(Event.objects.select_related("created_by"), pk=pk)
    ticket = certificate_ticket(request.user, event)
    if ticket is None:
        raise Http404
    token = cert_token(ticket)
    verify_url = settings.SITE_URL + reverse("events:cert_verify",
                                             args=[ticket.code, token])
    return render(request, "events/certificate.html", {
        "event": event,
        "ticket": ticket,
        "person": request.user,
        "issued_on": timezone.localdate(),
        "verify_url": verify_url,
        "verify_qr": qr_data_uri(verify_url),
    })


def certificate_verify(request, code, token):
    """
    F8.2 - Trang xác thực CÔNG KHAI. Mọi lý do không hợp lệ đều cùng một
    thông báo; chỉ hiện dữ liệu cá nhân tối thiểu (MSSV đã che).
    """
    ticket = verify_certificate(code, token)
    return render(request, "events/certificate_verify.html", {
        "ticket": ticket,
        "masked_mssv": mask_mssv(ticket.user.mssv or "") if ticket else "",
    })


@event_duty_required(EventDuty.MANAGER)
def event_media_ai(request, pk):
    """Trợ lý AI tạo nội dung truyền thông cho sự kiện (mô tả, kịch bản, fanpage)."""
    event = get_object_or_404(Event, pk=pk)
    from aiassist.services import generate_event_content

    if request.method == "POST" and request.POST.get("action") == "apply_description":
        new_desc = request.POST.get("description", "").strip()
        if new_desc:
            event.description = new_desc[:2000]
            event.save(update_fields=["description"])
            messages.success(request, "Đã cập nhật mô tả mới vào sự kiện thành công!")
            return redirect("events:detail", pk=event.pk)

    from core.security import is_rate_limited
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        from aiassist.services import _fallback_marketing
        content, used_ai, error = _fallback_marketing(event), False, "Bạn gọi AI quá nhanh, vui lòng chờ ít phút."
    else:
        content, used_ai, error = generate_event_content(event)
    if not used_ai and error:
        messages.warning(
            request,
            f"{error} Nội dung dưới đây soạn theo mẫu có sẵn, bạn sửa lại trước khi đăng."
        )

    return render(request, "events/media_ai.html", {
        "event": event,
        "content": content,
        "used_ai": used_ai,
    })
