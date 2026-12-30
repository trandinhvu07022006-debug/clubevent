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
    trang_thai = request.GET.get("status", "")
    tu_khoa = request.GET.get("q", "").strip()
    phan_loai = request.GET.get("category", "")
    khi_nao = request.GET.get("when", "")
    # Giá trị lạ trên URL -> bỏ qua, không lỗi
    if trang_thai not in EventStatus.values:
        trang_thai = ""
    if phan_loai not in EventCategory.values:
        phan_loai = ""

    ds_su_kien = Event.objects.prefetch_related("ticket_types")
    # INT-01: Khách / Guest chưa là thành viên CLB chỉ thấy sự kiện CÔNG KHAI
    if not can_view_internal_events(request.user):
        ds_su_kien = ds_su_kien.filter(visibility=EventVisibility.PUBLIC)
    # Người thường không thấy sự kiện đang chuẩn bị (bản nháp của BTC)
    if not (request.user.is_authenticated and request.user.is_staff_btc):
        ds_su_kien = ds_su_kien.exclude(status=EventStatus.DRAFT)
    if trang_thai:
        ds_su_kien = ds_su_kien.filter(status=trang_thai)
    if phan_loai:
        ds_su_kien = ds_su_kien.filter(category=phan_loai)
    bay_gio = timezone.now()
    if khi_nao in ("upcoming", "ongoing", "past"):
        ds_su_kien = Event.in_period(ds_su_kien, khi_nao, bay_gio)
    elif khi_nao == "attended" and request.user.is_authenticated:
        ds_su_kien = ds_su_kien.filter(tickets__user=request.user, tickets__status=TicketStatus.CHECKED_IN).distinct()
    else:
        khi_nao = ""
        ds_su_kien = Event.nearest_first(ds_su_kien, bay_gio)
    if tu_khoa:
        ds_su_kien = ds_su_kien.filter(Q(name__icontains=tu_khoa)
                                       | Q(location__icontains=tu_khoa)
                                       | Q(description__icontains=tu_khoa))

    trang_hien_tai, chuoi_truy_van = paginate(request, ds_su_kien, per_page=9)
    return render(request, "events/list.html", {
        "events": trang_hien_tai,          # lặp qua page_obj cho ra các item của trang
        "page_obj": trang_hien_tai,
        "querystring": chuoi_truy_van,
        "statuses": EventStatus.choices,
        "categories": [(v, l, CATEGORY_ICONS[v]) for v, l in EventCategory.choices],
        "current_status": trang_thai,
        "current_category": phan_loai,
        "current_when": khi_nao,
        "keyword": tu_khoa,
        "upcoming_mine": upcoming_for_user(request.user),
        "can_create": can_create_events(request.user),
    })


def event_detail(request, pk):
    """F2.5 - Chi tiết sự kiện, hiển thị số chỗ còn lại từng loại vé."""
    su_kien = get_object_or_404(
        Event.objects.prefetch_related("ticket_types"), pk=pk)

    nguoi_dung = request.user
    # INT-01: Sự kiện nội bộ không lộ ra cho khách vãng lai / Guest
    if su_kien.visibility == EventVisibility.INTERNAL and not can_view_internal_events(nguoi_dung):
        raise Http404
    # Bản nháp chỉ BTC xem được
    if su_kien.status == EventStatus.DRAFT and not (
            nguoi_dung.is_authenticated and nguoi_dung.is_staff_btc) and not can_do(nguoi_dung, su_kien, EventDuty.CHECKIN):
        raise Http404

    # Số vé user đang giữ, để biết còn được đặt bao nhiêu
    ve_cua_toi = []
    cho_ve_cua_toi = {}
    duoc_cap_chung_nhan = False
    if nguoi_dung.is_authenticated:
        ve_cua_toi = su_kien.tickets.filter(user=nguoi_dung).exclude(status="CANCELLED")
        # F4.8 - lượt chờ của user theo từng loại vé, kèm vị trí hiện tại
        for muc_ghi in WaitlistEntry.objects.filter(
                user=nguoi_dung, ticket_type__event=su_kien, status=WaitlistStatus.WAITING):
            cho_ve_cua_toi[muc_ghi.ticket_type_id] = muc_ghi
        duoc_cap_chung_nhan = certificate_ticket(nguoi_dung, su_kien) is not None

    ds_loai_ve = list(su_kien.ticket_types.all())
    for tt in ds_loai_ve:
        tt.my_wait = cho_ve_cua_toi.get(tt.pk)

    so_ve_cua_toi = len(ve_cua_toi)
    gioi_han = su_kien.ticket_limit
    duoc_quan_ly = can_do(nguoi_dung, su_kien, EventDuty.MANAGER)
    phe_duyet = getattr(su_kien, "club_profile", None) if duoc_quan_ly and su_kien.status == EventStatus.DRAFT else None
    chua_duyet = duoc_quan_ly and (phe_duyet is not None or needs_approval(nguoi_dung, su_kien))
    return render(request, "events/detail.html", {
        "approval": phe_duyet,
        "unapproved": chua_duyet,
        "can_submit": chua_duyet and (phe_duyet is None or phe_duyet.approval_status in ("DRAFT", "REJECTED")),
        "next_statuses": [(s, nhan) for s, nhan in su_kien.next_statuses()
                          if s != EventStatus.OPEN or not chua_duyet] if duoc_quan_ly else [],
        "event": su_kien,
        "ticket_types": ds_loai_ve,
        "has_available": any(not tt.is_sold_out for tt in ds_loai_ve),
        "my_ticket_count": so_ve_cua_toi,
        "max_tickets": gioi_han,
        "can_book_more": max(gioi_han - so_ve_cua_toi - len(cho_ve_cua_toi), 0),
        "can_certificate": duoc_cap_chung_nhan,
        "share_url": request.build_absolute_uri(su_kien.get_absolute_url()),
        "can_manage": duoc_quan_ly,
        "can_checkin": can_do(nguoi_dung, su_kien, EventDuty.CHECKIN),
        "can_payment": can_do(nguoi_dung, su_kien, EventDuty.PAYMENT),
        "stat": event_statistics(su_kien) if duoc_quan_ly else None,
    })


@login_required
def event_create(request):
    """F2.1 - Tạo sự kiện mới, trạng thái ban đầu là Đang chuẩn bị. Sự kiện của Ban kèm hồ sơ chờ duyệt."""
    if not can_create_events(request.user):
        raise PermissionDenied("Bạn chưa được giao lập kế hoạch sự kiện.")
    ds_phong_ban = [] if has_club_wide_duty(request.user, EventDuty.MANAGER) else planning_departments(request.user)
    form = EventForm(request.POST or None, request.FILES or None, departments=ds_phong_ban)
    if request.method == "POST" and not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("events:list")
    if request.method == "POST" and form.is_valid():
        su_kien = form.save(commit=False)
        su_kien.created_by = request.user
        with transaction.atomic():
            su_kien.save()
            if ds_phong_ban:
                open_event_file(request.user, su_kien, form.cleaned_data.get("lead_department") or ds_phong_ban[0])
        messages.success(request, "Đã tạo sự kiện. Bước tiếp theo: thêm loại vé rồi "
                                  + ("gửi Ban Chủ nhiệm duyệt." if ds_phong_ban else "mở đăng ký."))
        return redirect("events:detail", pk=su_kien.pk)
    return render(request, "events/form.html", {"form": form, "is_new": True, "needs_review": bool(ds_phong_ban)})


@event_duty_required(EventDuty.MANAGER)
def event_update(request, pk):
    """F2.3 - Sửa sự kiện. Không sửa được sự kiện đã huỷ hoặc đã diễn ra."""
    su_kien = get_object_or_404(Event, pk=pk)
    if su_kien.status in (EventStatus.CANCELLED, EventStatus.DONE):
        messages.error(request, "Không sửa được sự kiện đã huỷ hoặc đã diễn ra.")
        return redirect("events:detail", pk=pk)

    form = EventForm(request.POST or None, request.FILES or None, instance=su_kien)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã cập nhật sự kiện.")
        return redirect("events:detail", pk=pk)
    return render(request, "events/form.html",
                  {"form": form, "event": su_kien, "is_new": False})


@require_POST
@event_duty_required(EventDuty.MANAGER)
def event_submit(request, pk):
    """Gửi sự kiện của Ban cho Ban Chủ nhiệm duyệt."""
    su_kien = get_object_or_404(Event, pk=pk)
    try:
        propose_event(request.user, su_kien)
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
    su_kien = get_object_or_404(Event, pk=pk)
    cu = su_kien.get_status_display()
    try:
        su_kien = change_event_status(request.user, su_kien, request.POST.get("status", ""))
    except EventError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Trạng thái: {cu} -> {su_kien.get_status_display()}.")
    return redirect("events:detail", pk=pk)


def _tickets_tab(pk):
    """Quay lại đúng thẻ Loại vé, để người dùng thấy ngay việc mình vừa làm."""
    return redirect(reverse("events:detail", args=[pk]) + "#dang-ky")


@event_duty_required(EventDuty.MANAGER)
def ticket_type_create(request, pk):
    """F2.2 - Thêm loại vé cho sự kiện."""
    su_kien = get_object_or_404(Event, pk=pk)
    # Chặn ở server, không chỉ ẩn nút trên giao diện
    if su_kien.status in (EventStatus.CANCELLED, EventStatus.DONE):
        messages.error(request, "Không thêm loại vé cho sự kiện đã huỷ hoặc đã diễn ra.")
        return _tickets_tab(pk)
    form = TicketTypeForm(request.POST or None, event=su_kien)
    if request.method == "POST" and form.is_valid():
        loai_ve = form.save(commit=False)
        loai_ve.event = su_kien
        loai_ve.save()
        messages.success(request, f"Đã thêm loại vé '{loai_ve.name}'.")
        return _tickets_tab(pk)
    return render(request, "events/ticket_type_form.html",
                  {"form": form, "event": su_kien})


@login_required
def ticket_type_update(request, pk):
    """Sửa loại vé. Tăng số lượng thì người đang chờ được cấp vé ngay."""
    loai_ve = get_object_or_404(TicketType.objects.select_related("event"), pk=pk)
    su_kien = loai_ve.event
    require_duty(request.user, su_kien, EventDuty.MANAGER)
    if su_kien.status in (EventStatus.CANCELLED, EventStatus.DONE):
        messages.error(request, "Không sửa loại vé của sự kiện đã huỷ hoặc đã diễn ra.")
        return _tickets_tab(su_kien.pk)
    form = TicketTypeForm(request.POST or None, instance=loai_ve, event=su_kien)
    if request.method == "POST" and form.is_valid():
        try:
            duoc_nang_len = save_ticket_type(request.user, pk, **form.cleaned_data)
        except EventError as exc:
            form.add_error("quota", str(exc))
        else:
            bo_sung = f" Đã cấp vé cho {duoc_nang_len} người trong danh sách chờ." if duoc_nang_len else ""
            messages.success(request, f"Đã lưu loại vé '{form.cleaned_data['name']}'.{bo_sung}")
            return _tickets_tab(su_kien.pk)
    return render(request, "events/ticket_type_form.html",
                  {"form": form, "event": su_kien, "ticket_type": loai_ve})


@event_duty_required(EventDuty.MANAGER)
def event_staff(request, pk):
    """Phân công người phụ trách cho riêng sự kiện này."""
    su_kien = get_object_or_404(Event, pk=pk)
    form = EventStaffForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        assign_event_staff(request.user, su_kien, form.cleaned_data["user"],
                           form.cleaned_data["duty"])
        messages.success(request, "Đã phân công. Người này nhận được thông báo.")
        return redirect("events:staff", pk=pk)
    return render(request, "events/staff.html", {
        "event": su_kien, "form": form, "can_manage": True,
        "staff": su_kien.staff.select_related("user", "assigned_by"),
    })


@require_POST
@login_required
def event_staff_remove(request, pk):
    dong_du_lieu = get_object_or_404(EventStaff.objects.select_related("event", "user"), pk=pk)
    require_duty(request.user, dong_du_lieu.event, EventDuty.MANAGER)
    remove_event_staff(request.user, dong_du_lieu)
    messages.success(request, "Đã thu hồi phân công.")
    return redirect("events:staff", pk=dong_du_lieu.event_id)


@require_POST
@login_required
def ticket_type_delete(request, pk):
    """Xoá loại vé. Không xoá được nếu đã có người đặt. Bắt buộc POST (chống CSRF qua link)."""
    loai_ve = get_object_or_404(TicketType.objects.select_related("event"), pk=pk)
    ma_su_kien = loai_ve.event_id
    require_duty(request.user, loai_ve.event, EventDuty.MANAGER)
    if loai_ve.sold > 0:
        messages.error(request,
                       "Loại vé này đã có người đăng ký, không xoá được.")
    else:
        loai_ve.delete()
        messages.success(request, "Đã xoá loại vé.")
    return _tickets_tab(ma_su_kien)


@lead_required
def dashboard(request):
    """F6.3 + F6.4 - Trang thống kê tổng hợp cho Trưởng BTC."""
    from feedback.services import semester_overview

    cua_toi = events_for_duty(request.user, EventDuty.MANAGER)
    ds_dong_du_lieu = semester_overview(cua_toi)

    # Tính KPI tổng quan
    tong_da_ban = sum(r["sold"] for r in ds_dong_du_lieu)
    tong_doanh_thu = sum(r["revenue"] for r in ds_dong_du_lieu)
    tong_vao_cua = sum(r["checked_in"] for r in ds_dong_du_lieu)
    ty_le_vao_cua = round(tong_vao_cua * 100 / tong_da_ban) if tong_da_ban else 0

    # Dữ liệu cho biểu đồ. Truyền sang template bằng |json_script để tránh XSS
    # khi tên sự kiện có ký tự đặc biệt. Tên dài thì cắt bớt cho nhãn đỡ tràn.
    def short(name, limit=28):
        return name if len(name) <= limit else name[:limit - 1] + "…"

    bieu_do_vao_cua = {
        "labels": [short(r["event"].name) for r in ds_dong_du_lieu],
        "checked": [r["checked_in"] for r in ds_dong_du_lieu],
        "remaining": [max(r["sold"] - r["checked_in"], 0) for r in ds_dong_du_lieu],
    }

    # Chỉ vẽ sự kiện đã có đánh giá, tránh những thanh bằng 0 vô nghĩa
    da_cham = [r for r in ds_dong_du_lieu if r["rating_avg"]]
    bieu_do_diem_sao = {
        "labels": [short(r["event"].name) for r in da_cham],
        "values": [r["rating_avg"] for r in da_cham],
        "counts": [r["rating_count"] for r in da_cham],
    }

    return render(request, "events/dashboard.html", {
        "rows": ds_dong_du_lieu,
        "checkin_chart": bieu_do_vao_cua,
        "rating_chart": bieu_do_diem_sao,
        "upcoming": cua_toi.filter(
            status=EventStatus.OPEN, starts_at__gt=timezone.now()).count(),
        "total_sold": tong_da_ban,
        "total_revenue": tong_doanh_thu,
        "total_checked": tong_vao_cua,
        "checkin_rate": ty_le_vao_cua,
    })


def event_ics_download(request, pk):
    """F7.4 - Tải file lịch .ics. Bản nháp chỉ BTC tải được; sự kiện nội bộ ẩn với khách."""
    su_kien = get_object_or_404(Event, pk=pk)
    if su_kien.visibility == EventVisibility.INTERNAL and not can_view_internal_events(request.user):
        raise Http404
    if su_kien.status == EventStatus.DRAFT and not (
            request.user.is_authenticated and request.user.is_staff_btc):
        raise Http404
    phan_hoi = HttpResponse(event_ics(su_kien),
                            content_type="text/calendar; charset=utf-8")
    phan_hoi["Content-Disposition"] = f'attachment; filename="su-kien-{su_kien.pk}.ics"'
    return phan_hoi


def event_calendar(request):
    """Lịch theo tháng: sự kiện, lịch tập, đào tạo, casting, ca trực và hạn việc của người xem."""
    hom_nay = timezone.localdate()
    try:
        nam = int(request.GET.get("y", hom_nay.year))
        thang = int(request.GET.get("m", hom_nay.month))
        date(nam, thang, 1)
    except (TypeError, ValueError):
        nam, thang = hom_nay.year, hom_nay.month

    tz = timezone.get_current_timezone()
    bat_dau = datetime(nam, thang, 1, tzinfo=tz)
    ket_thuc = datetime(nam + (thang == 12), thang % 12 + 1, 1, tzinfo=tz)
    kieu, chi_cua_toi = request.GET.get("loai", ""), request.GET.get("cua-toi") == "1"
    kieu = kieu if kieu in KINDS else ""
    if request.user.is_authenticated:
        cac_muc_ghi = agenda(request.user, bat_dau, ket_thuc, kind=kieu, only_mine=chi_cua_toi)
        ds_kieu = KINDS if request.user.is_club_member else {k: KINDS[k] for k in ("event", "casting")}
    else:
        cac_muc_ghi, ds_kieu, kieu, chi_cua_toi = [
            Entry("event", e.name, e.starts_at, e.effective_ends_at, e.get_absolute_url(), e.location,
                  status=e.get_status_display(), cancelled=e.status == EventStatus.CANCELLED)
            for e in events_for_calendar(request.user, nam, thang)], {}, "", False
    theo_ngay = {}
    for muc_ghi in cac_muc_ghi:
        theo_ngay.setdefault(muc_ghi.day.day, []).append(muc_ghi)

    ds_tuan = []
    for tuan in pycalendar.Calendar(firstweekday=0).monthdayscalendar(nam, thang):
        ds_tuan.append([{"day": d, "entries": theo_ngay.get(d, []),
                         "is_today": (nam, thang, d) == (hom_nay.year, hom_nay.month, hom_nay.day)}
                        for d in tuan])

    nam_truoc, thang_truoc = (nam - 1, 12) if thang == 1 else (nam, thang - 1)
    nam_sau, thang_sau = (nam + 1, 1) if thang == 12 else (nam, thang + 1)
    return render(request, "events/calendar.html", {
        "weeks": ds_tuan, "year": nam, "month": thang,
        "prev": {"y": nam_truoc, "m": thang_truoc}, "next": {"y": nam_sau, "m": thang_sau},
        "today": hom_nay,
        "weekdays": ["T2", "T3", "T4", "T5", "T6", "T7", "CN"],
        "entries": cac_muc_ghi, "kinds": ds_kieu, "kind": kieu, "only_mine": chi_cua_toi,
        "clashes": [e for e in cac_muc_ghi if e.clash],
        "filters": (f"&loai={kieu}" if kieu else "") + ("&cua-toi=1" if chi_cua_toi else ""),
    })


@login_required
def certificate(request, pk):
    """F8.2 - Giấy chứng nhận tham gia, trang HTML in được (A4 ngang)."""
    su_kien = get_object_or_404(Event.objects.select_related("created_by"), pk=pk)
    ve = certificate_ticket(request.user, su_kien)
    if ve is None:
        raise Http404
    token = cert_token(ve)
    dia_chi_xac_thuc = settings.SITE_URL + reverse("events:cert_verify",
                                                   args=[ve.code, token])
    return render(request, "events/certificate.html", {
        "event": su_kien,
        "ticket": ve,
        "person": request.user,
        "issued_on": timezone.localdate(),
        "verify_url": dia_chi_xac_thuc,
        "verify_qr": qr_data_uri(dia_chi_xac_thuc),
    })


def certificate_verify(request, code, token):
    """
    F8.2 - Trang xác thực CÔNG KHAI. Mọi lý do không hợp lệ đều cùng một
    thông báo; chỉ hiện dữ liệu cá nhân tối thiểu (MSSV đã che).
    """
    ve = verify_certificate(code, token)
    return render(request, "events/certificate_verify.html", {
        "ticket": ve,
        "masked_mssv": mask_mssv(ve.user.mssv or "") if ve else "",
    })


@event_duty_required(EventDuty.MANAGER)
def event_media_ai(request, pk):
    """Trợ lý AI tạo nội dung truyền thông cho sự kiện (mô tả, kịch bản, fanpage)."""
    su_kien = get_object_or_404(Event, pk=pk)
    from aiassist.services import generate_event_content

    if request.method == "POST" and request.POST.get("action") == "apply_description":
        mo_ta_moi = request.POST.get("description", "").strip()
        if mo_ta_moi:
            su_kien.description = mo_ta_moi[:2000]
            su_kien.save(update_fields=["description"])
            messages.success(request, "Đã cập nhật mô tả mới vào sự kiện thành công!")
            return redirect("events:detail", pk=su_kien.pk)

    from core.security import is_rate_limited
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        from aiassist.services import _fallback_marketing
        noi_dung, co_goi_ai, thong_bao_loi = _fallback_marketing(su_kien), False, "Bạn gọi AI quá nhanh, vui lòng chờ ít phút."
    else:
        noi_dung, co_goi_ai, thong_bao_loi = generate_event_content(su_kien)
    if not co_goi_ai and thong_bao_loi:
        messages.warning(
            request,
            f"{thong_bao_loi} Nội dung dưới đây soạn theo mẫu có sẵn, bạn sửa lại trước khi đăng."
        )

    return render(request, "events/media_ai.html", {
        "event": su_kien,
        "content": noi_dung,
        "used_ai": co_goi_ai,
    })
