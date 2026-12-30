"""View cho M4 - Đăng ký vé và M5 - Check-in."""
import csv
import hmac
import json
from datetime import datetime
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from accounts.services import OTPError, send_email_otp
from core import once
from core.pagination import paginate
from core.qr import qr_data_uri
from core.security import safe_csv_row
from events.access import (can_do, event_duty_required, events_for_duty,
                           has_club_wide_duty, require_duty)
from events.models import (Event, EventDuty, EventStatus, EventVisibility, TicketType,
                           can_view_internal_events)

from .models import (PaymentState, Ticket, TicketStatus, TicketTransfer,
                     TransferStatus, WaitlistEntry, WaitlistStatus)
from .payments import (PaymentError, advance_refund, can_approve_refunds,
                       can_execute_refunds, payments_for, refund_actions,
                       refund_payment, refunds_for, reissue_late_payment,
                       resolve_payment)
from .services import (CHECKIN_OK, CHECKIN_USED, CHECKIN_VERIFY, BookingError,
                       EmailNotVerified, accept_transfer, auto_confirm_transfer,
                       book_tickets, cancel_ticket, check_in,
                       checkin_progress_data, claim_payment, confirm_booking,
                       confirm_payment, decline_transfer, event_waitlist,
                       join_waitlist, leave_waitlist, participants,
                       pending_bookings, reject_id_check,
                       transfer_block_reason, transfer_ticket)
from .vietqr import payment_info, transfer_content


def _to_verify(request, event_id):
    """F1.7 - Gửi mã OTP rồi chuyển sang trang nhập mã, xong quay lại sự kiện."""
    try:
        send_email_otp(request.user)
        messages.info(request, f"Đã gửi mã xác minh tới {request.user.email}. "
                               f"Nhập mã để tiếp tục đặt vé.")
    except OTPError as e:
        messages.warning(request, str(e))
    dia_chi_tiep_theo = reverse("events:detail", args=[event_id])
    return redirect(f"{reverse('accounts:verify_email')}?{urlencode({'next': dia_chi_tiep_theo})}")


def _require_event_visible(user, event: Event) -> None:
    """Chặn người dùng không đủ quyền truy cập sự kiện nội bộ hoặc bản nháp."""
    if event.visibility == EventVisibility.INTERNAL and not can_view_internal_events(user):
        raise Http404
    if event.status == EventStatus.DRAFT and not (user.is_authenticated and user.is_staff_btc) \
            and not can_do(user, event, EventDuty.CHECKIN):
        raise Http404


@login_required
def book(request, event_id):
    """F4.1 - Đăng ký tham gia / đặt vé."""
    su_kien = get_object_or_404(Event, pk=event_id)
    _require_event_visible(request.user, su_kien)

    if request.method != "POST":
        return redirect("events:detail", pk=event_id)
    # Bấm đúp / mạng chậm bấm lại: KHÔNG đặt thêm vé lần nữa
    if not once.consume(request):
        messages.info(request, "Yêu cầu này đã được gửi rồi - bỏ qua lần bấm trùng.")
        return redirect("registrations:my_tickets")

    try:
        ma_loai_ve = int(request.POST.get("ticket_type", 0))
        so_luong_dat = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        messages.error(request, "Dữ liệu không hợp lệ.")
        return redirect("events:detail", pk=event_id)

    try:
        ds_ve = book_tickets(request.user, ma_loai_ve, so_luong_dat, event_id=su_kien.pk)
    except EmailNotVerified:
        return _to_verify(request, event_id)
    except BookingError as e:
        # Lỗi nghiệp vụ: hết chỗ, vượt giới hạn, quá hạn...
        messages.error(request, str(e))
        return redirect("events:detail", pk=event_id)

    dau_tien = ds_ve[0]
    if dau_tien.status == TicketStatus.CONFIRMED:
        messages.success(request,
                         f"Đăng ký thành công {len(ds_ve)} vé (miễn phí). "
                         f"Mã vé đã có trong mục 'Vé của tôi'.")
    else:
        messages.success(request,
                         f"Đã giữ {len(ds_ve)} vé đến "
                         f"{timezone.localtime(dau_tien.payment_deadline):%H:%M %d/%m}. "
                         f"Hãy chuyển khoản rồi bấm 'Tôi đã chuyển khoản'.")
    return redirect("registrations:my_tickets")


@login_required
def my_tickets(request):
    """
    F4.2 - Vé của tôi, kèm mã QR.

    Chia 3 nhóm cho dễ nhìn: sắp tới (còn hiệu lực), đã qua/đã huỷ, và khối
    "Cần thanh toán" gom theo mã giao dịch kèm VietQR (F4.7).
    """
    the = request.GET.get("tab", "active")
    ds_ve = list(Ticket.objects
                 .filter(user=request.user)
                 .select_related("event", "ticket_type", "refund")
                 .order_by("event__starts_at", "created_at"))
    # Lời mời chuyển vé còn hạn: gửi cho mình, và mình đang gửi đi
    ds_loi_moi = (TicketTransfer.objects.filter(status=TransferStatus.PENDING,
                                                expires_at__gt=timezone.now())
                  .select_related("ticket__event", "ticket__ticket_type", "from_user", "to_user"))
    di_ra = {loi_moi_gui.ticket_id: loi_moi_gui for loi_moi_gui in ds_loi_moi.filter(from_user=request.user)}

    dang_hoat_dong, lich_su = [], []
    for ve in ds_ve:
        if ve.is_active and ve.status != TicketStatus.CHECKED_IN \
                and ve.event.status in ("OPEN", "CLOSED") and not ve.event.is_past:
            dang_hoat_dong.append(ve)
        else:
            lich_su.append(ve)
    lich_su.reverse()      # đã qua: mới nhất lên đầu

    # Gắn QR trực tiếp vào từng vé để template chỉ cần {{ ticket.qr }}.
    # Chỉ sinh QR cho vé đang hiển thị và còn hiệu lực, đỡ tốn thời gian render.
    duoc_hien = dang_hoat_dong if the == "active" else lich_su
    for ve in duoc_hien:
        ve.qr = (qr_data_uri(ve.code)
                 if ve.is_active and ve.status != TicketStatus.PENDING
                 else None)
        ve.offer = di_ra.get(ve.pk)
        ve.can_transfer = (ve.status == TicketStatus.CONFIRMED
                           and ve.offer is None and not transfer_block_reason(ve))

    # F4.7 - nhóm vé chờ thanh toán theo mã giao dịch
    ds_thanh_toan = {}
    for t in dang_hoat_dong:
        if t.status != TicketStatus.PENDING:
            continue
        p = ds_thanh_toan.setdefault(t.booking_ref, {
            "ref": t.booking_ref, "event": t.event, "count": 0, "total": 0,
            "deadline": t.payment_deadline, "claimed": t.payment_claimed_at,
            "expired": t.is_payment_expired,
            "content": transfer_content(t.booking_ref),
        })
        p["count"] += 1
        p["total"] += t.price
    for p in ds_thanh_toan.values():
        p["bank"] = payment_info(p["ref"], p["total"])

    ds_xep_hang = (WaitlistEntry.objects
                   .filter(user=request.user, status=WaitlistStatus.WAITING)
                   .select_related("ticket_type__event"))
    return render(request, "registrations/my_tickets.html", {
        "tab": the,
        "tickets": duoc_hien,
        "active_count": len(dang_hoat_dong),
        "history_count": len(lich_su),
        "payments": list(ds_thanh_toan.values()),
        "incoming_offers": ds_loi_moi.filter(to_user=request.user),
        "refunds": request.user.refunds.select_related("event"),
        "waitlist": ds_xep_hang,
    })


@login_required
def ticket_print(request, pk):
    """Bản in / lưu PDF của một vé (khổ nhỏ, có QR to)."""
    ve = get_object_or_404(
        Ticket.objects.select_related("event", "ticket_type"),
        pk=pk, user=request.user)
    return render(request, "registrations/ticket_print.html", {
        "ticket": ve,
        "qr": qr_data_uri(ve.code) if ve.is_active else None,
    })


@login_required
def transfer(request, pk):
    """F4.10 - Chuyển nhượng vé cho tài khoản khác (mã vé đổi mới)."""
    ve = get_object_or_404(
        Ticket.objects.select_related("event", "ticket_type"),
        pk=pk, user=request.user)
    if request.method == "POST":
        if not once.consume(request):
            return redirect("registrations:my_tickets")
        try:
            loi_moi = transfer_ticket(request.user, ve.pk, request.POST.get("recipient", ""))
            messages.success(
                request,
                f"Đã gửi lời mời cho {loi_moi.to_user.full_name or loi_moi.to_user.username}. "
                f"Vé vẫn là của bạn cho tới khi họ đồng ý.")
            return redirect("registrations:my_tickets")
        except BookingError as e:
            messages.error(request, str(e))
    return render(request, "registrations/transfer.html", {
        "ticket": ve,
        "blocked": transfer_block_reason(ve),
        "recipient": request.POST.get("recipient", ""),
        "before_hours": settings.TRANSFER_BEFORE_HOURS,
    })


@require_POST
@login_required
def transfer_answer(request, pk):
    """Người nhận đồng ý / từ chối, hoặc người gửi rút lại lời mời."""
    try:
        if request.POST.get("answer") == "accept":
            ve = accept_transfer(request.user, pk)
            messages.success(request, f"Vé đã là của bạn. Mã vé mới: {ve.code}.")
        else:
            decline_transfer(request.user, pk)
            messages.success(request, "Đã đóng lời mời chuyển vé.")
    except BookingError as e:
        messages.error(request, str(e))
    return redirect("registrations:my_tickets")


@require_POST
@login_required
def payment_claim(request, ref):
    """Người mua báo đã chuyển khoản để giữ chỗ trong lúc BTC đối soát."""
    try:
        claim_payment(request.user, ref)
        messages.success(request, "Đã ghi nhận. Chỗ của bạn được giữ trong lúc BTC đối soát.")
    except BookingError as e:
        messages.error(request, str(e))
    return redirect("registrations:my_tickets")


@require_POST
@login_required
def waitlist_join(request, ticket_type_id):
    """F4.8 - Vào danh sách chờ của loại vé đã hết chỗ."""
    tt = get_object_or_404(TicketType.objects.select_related("event"), pk=ticket_type_id)
    _require_event_visible(request.user, tt.event)
    try:
        muc_ghi = join_waitlist(request.user, tt.pk)
        messages.success(
            request,
            f"Đã vào danh sách chờ '{tt.name}'. Bạn đang ở vị trí thứ "
            f"{muc_ghi.position}. Khi có người huỷ, hệ thống tự cấp vé và báo cho bạn.")
    except EmailNotVerified:
        return _to_verify(request, tt.event_id)
    except BookingError as e:
        messages.error(request, str(e))
    return redirect("events:detail", pk=tt.event_id)


@require_POST
@login_required
def waitlist_leave(request, pk):
    """F4.8 - Rời danh sách chờ."""
    try:
        muc_ghi = leave_waitlist(request.user, pk)
        messages.success(request, "Đã rời danh sách chờ.")
        ma_su_kien = muc_ghi.ticket_type.event_id
    except BookingError as e:
        messages.error(request, str(e))
        return redirect("registrations:my_tickets")
    if request.POST.get("next") == "event":
        return redirect("events:detail", pk=ma_su_kien)
    return redirect("registrations:my_tickets")


@require_POST
@login_required
def cancel(request, pk):
    """F4.3 - Huỷ vé, trả lại chỗ cho người khác."""
    try:
        cancel_ticket(request.user, pk)
        messages.success(request, "Đã huỷ vé và trả lại chỗ.")
    except BookingError as e:
        messages.error(request, str(e))
    return redirect("registrations:my_tickets")


def _payment_events(user):
    """Sự kiện mà người này đối soát tiền vé; không có sự kiện nào thì chặn 403."""
    ds_su_kien = events_for_duty(user, EventDuty.PAYMENT)
    if not has_club_wide_duty(user, EventDuty.PAYMENT) and not ds_su_kien.exists():
        raise PermissionDenied("Bạn không được phân công đối soát thanh toán.")
    return ds_su_kien


@login_required
def payment_list(request):
    """
    F4.4 + F4.7 - Vé chờ xác nhận thanh toán, gom theo mã giao dịch.
    Tìm theo nội dung chuyển khoản ("KMG ABCD2345"), mã vé, tên hoặc MSSV.
    """
    tu_khoa = request.GET.get("q", "").strip()
    ds_nhom = pending_bookings(tu_khoa, events=_payment_events(request.user))
    return render(request, "registrations/payment_list.html", {
        "groups": ds_nhom,
        "keyword": tu_khoa,
        "total_amount": sum(g["total"] for g in ds_nhom),
        "ticket_count": sum(len(g["tickets"]) for g in ds_nhom),
        "issues": payments_for(request.user).exclude(
            state__in=[PaymentState.MATCHED, PaymentState.RESOLVED])[:50],
        "can_record": has_club_wide_duty(request.user, EventDuty.PAYMENT),
        "open_refunds": refunds_for(request.user).exclude(
            status__in=["DONE", "REJECTED"]).count(),
    })


@require_POST
@login_required
def payment_confirm_booking(request, ref):
    """F4.7 - Xác nhận cả nhóm vé cùng mã giao dịch."""
    ds_su_kien = _payment_events(request.user)
    tu_khoa = request.POST.get("q", "")
    muon_json = request.headers.get("Accept") == "application/json"
    ve_cho_thu_tien = (Ticket.objects.filter(booking_ref=ref.upper(), status=TicketStatus.PENDING)
                       .select_related("event").first())
    if ve_cho_thu_tien:
        require_duty(request.user, ve_cho_thu_tien.event, EventDuty.PAYMENT)
    try:
        ds_ve = confirm_booking(request.user, ref,
                                accept_late=request.POST.get("accept_late") == "1")
    except BookingError as exc:
        if muon_json:
            return JsonResponse({"error": str(exc)}, status=400)
        messages.error(request, str(exc))
    else:
        tin_nhan = f"Đã xác nhận {len(ds_ve)} vé của giao dịch {ref}."
        if muon_json:
            ds_nhom = pending_bookings(tu_khoa.strip(), events=ds_su_kien)
            return JsonResponse({
                "confirmed": True,
                "message": tin_nhan,
                "groups": len(ds_nhom),
                "tickets": sum(len(nhom["tickets"]) for nhom in ds_nhom),
                "amount": sum(nhom["total"] for nhom in ds_nhom),
                "rows_html": render_to_string(
                    "registrations/partials/payment_rows.html",
                    {"groups": ds_nhom, "keyword": tu_khoa},
                    request=request,
                ),
            })
        messages.success(request, tin_nhan)
    # Giữ lại từ khoá tìm kiếm để BTC xác nhận tiếp các giao dịch khác
    url = reverse("registrations:payment_list")
    return redirect(f"{url}?{urlencode({'q': tu_khoa})}" if tu_khoa else url)


@require_POST
@login_required
def payment_record_create(request):
    """Nhập một khoản tiền từ sao kê khi không có webhook. Dùng chung quy tắc khớp tiền."""
    if not has_club_wide_duty(request.user, EventDuty.PAYMENT):
        raise PermissionDenied("Bạn không được phân công đối soát toàn CLB.")
    ma_ngan_hang = request.POST.get("external_id", "").strip()
    nop_luc = _bank_time(request.POST.get("paid_at", ""))
    try:
        so_tien = int(request.POST.get("amount", ""))
    except ValueError:
        so_tien = 0
    if not ma_ngan_hang or nop_luc is None or so_tien <= 0:
        messages.error(request, "Nhập đủ số tiền, giờ nhận và mã giao dịch ngân hàng trên sao kê.")
        return redirect("registrations:payment_list")
    ok, tin_nhan = auto_confirm_transfer(
        request.POST.get("content", ""), so_tien, settings.BANK_ACCOUNT, ma_ngan_hang,
        paid_at=nop_luc, staff=request.user)
    (messages.success if ok else messages.warning)(request, tin_nhan)
    return redirect("registrations:payment_list")


@require_POST
@login_required
def payment_issue(request, pk):
    """Xử lý khoản tiền thiếu, thừa, trùng, muộn hoặc sai nội dung."""
    hanh_dong = request.POST.get("action", "")
    try:
        if hanh_dong == "refund":
            refund_payment(request.user, pk)
            messages.success(request, "Đã tạo yêu cầu hoàn tiền.")
        elif hanh_dong == "reissue":
            ds_ve = reissue_late_payment(request.user, pk)
            messages.success(request, f"Đã cấp lại {len(ds_ve)} vé.")
        else:
            resolve_payment(request.user, pk, request.POST.get("note", ""))
            messages.success(request, "Đã đóng khoản tiền này.")
    except (PaymentError, BookingError) as exc:
        messages.error(request, str(exc))
    return redirect("registrations:payment_list")


@login_required
def refund_list(request):
    """Yêu cầu hoàn tiền vé: kiểm tra, duyệt, ghi nhận đã chuyển."""
    if not (can_approve_refunds(request.user) or can_execute_refunds(request.user)):
        _payment_events(request.user)
    hien_da_dong = request.GET.get("view") == "closed"
    da_dong = ["DONE", "REJECTED"]
    ds_dong_du_lieu = refunds_for(request.user)
    ds_dong_du_lieu = ds_dong_du_lieu.filter(status__in=da_dong) if hien_da_dong else ds_dong_du_lieu.exclude(status__in=da_dong)
    trang_hien_tai, chuoi_truy_van = paginate(request, ds_dong_du_lieu, per_page=25)
    for hoan_tien in trang_hien_tai:
        hoan_tien.actions = refund_actions(request.user, hoan_tien)
    return render(request, "registrations/refund_list.html", {
        "refunds": trang_hien_tai, "page_obj": trang_hien_tai, "querystring": chuoi_truy_van,
        "show_closed": hien_da_dong,
    })


@require_POST
@login_required
def refund_advance(request, pk):
    try:
        hoan_tien = advance_refund(
            request.user, pk, request.POST.get("action", ""),
            note=request.POST.get("note", ""), reference=request.POST.get("reference", ""))
        messages.success(request, f"Yêu cầu hoàn tiền: {hoan_tien.get_status_display()}.")
    except PaymentError as exc:
        messages.error(request, str(exc))
    return redirect("registrations:refund_list")


def _bank_time(value):
    """Giờ ngân hàng ghi nhận, theo giờ Việt Nam. Sai định dạng hoặc ở tương lai -> None."""
    try:
        thoi_diem = datetime.fromisoformat(str(value or "").strip())
    except ValueError:
        return None
    if timezone.is_naive(thoi_diem):
        thoi_diem = timezone.make_aware(thoi_diem)
    return thoi_diem if thoi_diem <= timezone.now() + timezone.timedelta(minutes=5) else None


@csrf_exempt
@require_POST
def sepay_webhook(request):
    """
    SePay gọi vào đây mỗi khi tài khoản ngân hàng có giao dịch.
    Xác thực bằng header "Authorization: Apikey <SEPAY_API_KEY>".
    Phải trả 200 + {"success": true}, nếu không SePay sẽ gọi lại tối đa 7 lần.
    """
    khoa = settings.SEPAY_API_KEY
    if not khoa:
        raise Http404
    da_gui = request.headers.get("Authorization", "")
    if not hmac.compare_digest(da_gui.encode(), f"Apikey {khoa}".encode()):
        return JsonResponse({"success": False}, status=401)
    try:
        du_lieu = json.loads(request.body)
        so_tien = int(du_lieu.get("transferAmount") or 0)
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({"success": False, "message": "JSON lỗi"}, status=400)

    if du_lieu.get("transferType") != "in":
        return JsonResponse({"success": True, "message": "Bỏ qua tiền ra."})
    ok, tin_nhan = auto_confirm_transfer(du_lieu.get("content", ""), so_tien,
                                         str(du_lieu.get("accountNumber") or ""),
                                         external_id=str(du_lieu.get("id") or ""),
                                         paid_at=_bank_time(du_lieu.get("transactionDate")))
    return JsonResponse({"success": True, "confirmed": ok, "message": tin_nhan})


@require_POST
@login_required
def payment_confirm(request, pk):
    """F4.4 - Xác nhận một vé đã thanh toán."""
    _payment_events(request.user)
    ve_cho_thu_tien = Ticket.objects.select_related("event").filter(pk=pk).first()
    if ve_cho_thu_tien:
        require_duty(request.user, ve_cho_thu_tien.event, EventDuty.PAYMENT)
    try:
        ve = confirm_payment(request.user, pk)
        messages.success(request, f"Đã xác nhận thanh toán vé {ve.code}.")
    except BookingError as e:
        messages.error(request, str(e))
    return redirect("registrations:payment_list")


CSS_CLASS = {CHECKIN_OK: "success", CHECKIN_USED: "warning", CHECKIN_VERIFY: "info"}


@event_duty_required(EventDuty.CHECKIN, "event_id")
def checkin(request, event_id):
    """Trang soát vé vào cửa (F5.1 và F5.2)."""
    su_kien = get_object_or_404(Event, pk=event_id)
    ket_qua = ve = None
    ghi_chu = ""

    if request.method == "POST":
        ma = request.POST.get("code", "")
        if request.POST.get("decision") == "reject":
            ket_qua, ghi_chu = reject_id_check(request.user, ma, su_kien)
        else:
            ket_qua, ve, ghi_chu = check_in(
                request.user, ma, event=su_kien,
                id_confirmed=request.POST.get("decision") == "confirm")

    tien_do = checkin_progress_data(su_kien)

    return render(request, "registrations/checkin.html", {
        "event": su_kien,
        "result": ket_qua,
        "ticket": ve,
        "note": ghi_chu,
        "can_manage": can_do(request.user, su_kien, EventDuty.MANAGER),
        "css_class": CSS_CLASS.get(ket_qua, "danger"),
        **tien_do,
    })



@event_duty_required(EventDuty.CHECKIN, "event_id")
@require_POST
def checkin_scan(request, event_id):
    """F5.3 - API quét QR bằng camera."""
    su_kien = get_object_or_404(Event, pk=event_id)
    try:
        du_lieu = json.loads(request.body)
        ma = du_lieu.get("code", "") if isinstance(du_lieu, dict) else None
        quyet_dinh = du_lieu.get("decision", "") if isinstance(du_lieu, dict) else ""
    except (json.JSONDecodeError, UnicodeDecodeError):
        ma = None
    if not isinstance(ma, str):
        return JsonResponse({"result": "INVALID", "error": "Dữ liệu không hợp lệ.",
                             "note": "Dữ liệu không hợp lệ."}, status=400)

    if quyet_dinh == "reject":
        ket_qua, ghi_chu = reject_id_check(request.user, ma, su_kien)
        ve = None
    else:
        ket_qua, ve, ghi_chu = check_in(request.user, ma, event=su_kien,
                                        id_confirmed=quyet_dinh == "confirm")

    # Thông tin người tham gia để BTC đối chiếu tại cửa
    du_lieu_ve = None
    if ve:
        u = ve.user
        du_lieu_ve = {
            "code": ve.code,
            "user_name": u.full_name or u.username,
            "mssv": u.mssv or "",
            "affiliation": u.get_affiliation_display(),
            "school": u.school,
            "ticket_type": ve.ticket_type.name,
        }

    return JsonResponse({
        "result": ket_qua,
        "note": ghi_chu,
        "ticket": du_lieu_ve,
        "css_class": CSS_CLASS.get(ket_qua, "danger"),
    })


@event_duty_required(EventDuty.CHECKIN, "event_id")
def checkin_progress(request, event_id):
    """F5.4 - API lấy tiến độ điểm danh (cập nhật liên tục)."""
    su_kien = get_object_or_404(Event, pk=event_id)
    return JsonResponse(checkin_progress_data(su_kien))


@event_duty_required(EventDuty.MANAGER, "event_id")
def participant_list(request, event_id):
    """F4.6 - Danh sách người tham gia, lọc theo trạng thái."""
    su_kien = get_object_or_404(Event, pk=event_id)
    trang_thai = request.GET.get("status", "")
    tu_khoa = request.GET.get("q", "").strip()
    ds_ve = participants(su_kien, status=trang_thai or None, keyword=tu_khoa)
    trang_hien_tai, chuoi_truy_van = paginate(request, ds_ve, per_page=25)
    return render(request, "registrations/participants.html", {
        "event": su_kien,
        "waitlist": event_waitlist(su_kien),
        "view": request.GET.get("view", ""),
        "tickets": trang_hien_tai,
        "page_obj": trang_hien_tai,
        "querystring": chuoi_truy_van,
        "statuses": TicketStatus.choices,
        "current_status": trang_thai,
        "keyword": tu_khoa,
    })


@event_duty_required(EventDuty.MANAGER, "event_id")
def participant_csv(request, event_id):
    """F4.6 - Xuất danh sách người tham gia ra CSV (Excel mở được)."""
    su_kien = get_object_or_404(Event, pk=event_id)
    # charset utf-8 + ghi BOM MỘT lần ở đầu file. Không dùng "utf-8-sig" làm
    # charset: HttpResponse mã hoá TỪNG lần write nên mỗi dòng sẽ dính 1 BOM.
    phan_hoi = HttpResponse(content_type="text/csv; charset=utf-8")
    phan_hoi["Content-Disposition"] = (
        f'attachment; filename="nguoi-tham-gia-{su_kien.pk}.csv"')
    
    phan_hoi.write('\ufeff')  # Dấu BOM để Excel đọc đúng tiếng Việt

    bo_ghi = csv.writer(phan_hoi)
    bo_ghi.writerow(["Mã vé", "Mã giao dịch", "Họ tên", "MSSV", "Đối tượng", "Trường / đơn vị", "Email",
                     "Loại vé", "Giá", "Trạng thái", "Ngày đặt", "Check-in lúc"])
    for t in participants(su_kien):
        bo_ghi.writerow(safe_csv_row([
            t.code, t.booking_ref, t.user.full_name, t.user.mssv or "",
            t.user.get_affiliation_display(), t.user.school, t.user.email, t.ticket_type.name,
            t.price, t.get_status_display(),
            timezone.localtime(t.created_at).strftime("%d/%m/%Y %H:%M"),
            timezone.localtime(t.checked_in_at).strftime("%d/%m/%Y %H:%M")
            if t.checked_in_at else "",
        ]))
    return phan_hoi
