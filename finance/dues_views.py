"""Giao diện kỳ quỹ thành viên (`/workspace/tai-chinh/ky-quy/`): danh sách kỳ, bảng theo dõi, từng người."""
from __future__ import annotations

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from events.templatetags.ui import vnd
from organization.permissions import club_member_required
from organization.services import GovernanceError

from . import dues
from .models import FundDue, FundPeriod
from .services import can_export_ledger, can_view_club_finance


def _date(value: str):
    try:
        return parse_date(value or "")
    except ValueError as exc:
        raise GovernanceError("Ngày không hợp lệ.") from exc


def _explain(request, exc) -> None:
    messages.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))


def _require_view(actor) -> None:
    if not can_view_club_finance(actor):
        raise PermissionDenied("Bạn không có quyền xem quỹ của toàn CLB.")


@club_member_required
def periods(request):
    """Trang danh sách kỳ thu quỹ; người có quyền thu được mở kỳ mới tại đây."""
    _require_view(request.user)
    if request.method == "POST":
        try:
            ky = dues.open_period(
                request.user, name=request.POST.get("name", ""), standard_amount=request.POST.get("standard_amount"),
                starts_on=_date(request.POST.get("starts_on")), due_on=_date(request.POST.get("due_on")),
                note=request.POST.get("note", ""))
        except (GovernanceError, ValidationError) as exc:
            _explain(request, exc)
        else:
            messages.success(request, f"Đã mở kỳ quỹ {ky.name} cho {ky.dues.count()} thành viên.")
            return redirect("finance:period", pk=ky.pk)
    return render(request, "finance/periods.html", {
        "boards": [dues.board(ky) for ky in FundPeriod.objects.all()[:12]],
        "can_collect": dues.can_collect(request.user),
        "today": timezone.localdate(),
    })


@club_member_required
def period(request, pk: int):
    """Trang một kỳ thu quỹ: bảng ai đã nộp, còn thiếu, được miễn; kèm các thao tác thêm thành viên và đóng hoặc mở kỳ."""
    _require_view(request.user)
    ky = get_object_or_404(FundPeriod, pk=pk)
    if request.method == "POST":
        try:
            hanh_dong = request.POST.get("action")
            if hanh_dong == "sync":
                da_them, da_chuyen = dues.sync_members(request.user, ky)
                messages.success(request, f"Đã thêm {da_them} thành viên và cập nhật Ban cho {da_chuyen} người.")
            elif hanh_dong in ("close", "reopen"):
                ky = dues.set_open(request.user, ky, hanh_dong == "reopen")
                messages.success(request, f"Kỳ quỹ {ky.name}: {ky.get_status_display().lower()}.")
            else:
                messages.error(request, "Thao tác không hợp lệ.")
        except (GovernanceError, ValidationError) as exc:
            _explain(request, exc)
        return redirect("finance:period", pk=ky.pk)
    bang = dues.board(ky)
    da_chon = {ten: request.GET.get(ten, "").strip() for ten in ("ban", "trang-thai", "q")}
    return render(request, "finance/period.html", {
        "board": bang,
        "period": ky,
        "rows": bang.filtered(unit=da_chon["ban"], state=da_chon["trang-thai"], query=da_chon["q"]),
        "states": [(ma, nhan, bang.counts[ma]) for ma, nhan in dues.STATES.items()],
        "unit": da_chon["ban"], "state": da_chon["trang-thai"], "query": da_chon["q"],
        "can_collect": dues.can_collect(request.user),
        "can_export": can_export_ledger(request.user),
        "missing": dues.missing_members(ky) if ky.is_open else 0,
    })


@club_member_required
def period_csv(request, pk: int):
    ky = get_object_or_404(FundPeriod, pk=pk)
    phan_hoi = HttpResponse(dues.export_board_csv(request.user, ky), content_type="text/csv; charset=utf-8")
    phan_hoi["Content-Disposition"] = f'attachment; filename="theo-doi-quy-{ky.pk}.csv"'
    phan_hoi["Cache-Control"] = "private, no-store"
    return phan_hoi


@club_member_required
def due(request, pk: int):
    """Một thành viên trong một kỳ. Chính người đó xem được, người khác cần quyền xem quỹ."""
    muc_phai_nop = get_object_or_404(FundDue.objects.select_related("period", "member", "department", "exempted_by"), pk=pk)
    if muc_phai_nop.member_id != request.user.pk:
        _require_view(request.user)
    if request.method == "POST":
        try:
            hanh_dong = request.POST.get("action")
            if hanh_dong == "pay":
                muc_ghi = dues.record_payment(
                    request.user, member=muc_phai_nop.member, period=muc_phai_nop.period, amount=request.POST.get("amount"),
                    title=f"Quỹ {muc_phai_nop.period.name}", paid_on=_date(request.POST.get("paid_on")),
                    note=request.POST.get("note", ""), receipt_file=request.FILES.get("receipt"))
                messages.success(
                    request, f"Đã ghi nhận {vnd(muc_ghi.amount)}đ (phiếu {muc_ghi.ledger_transaction.tx_code}). "
                    "Số tiền được tính sau khi người khác duyệt.")
            elif hanh_dong in ("exempt", "charge"):
                dues.set_exemption(request.user, muc_phai_nop, hanh_dong == "exempt", request.POST.get("reason", ""))
                messages.success(request, "Đã miễn quỹ." if hanh_dong == "exempt" else "Đã bỏ miễn quỹ.")
            elif hanh_dong == "amount":
                dues.set_amount(request.user, muc_phai_nop, request.POST.get("amount"), request.POST.get("reason", ""))
                messages.success(request, "Đã đổi mức quỹ.")
            else:
                messages.error(request, "Thao tác không hợp lệ.")
        except (GovernanceError, ValidationError) as exc:
            _explain(request, exc)
        return redirect("finance:due", pk=muc_phai_nop.pk)
    return render(request, "finance/due.html", {
        "row": dues.row_of(muc_phai_nop),
        "due": muc_phai_nop,
        "payments": muc_phai_nop.member.member_contributions.filter(period=muc_phai_nop.period).select_related(
            "ledger_transaction__created_by", "ledger_transaction__approved_by"),
        "can_view_club": can_view_club_finance(request.user),
        "can_collect": muc_phai_nop.period.is_open and dues.can_collect(request.user),
        "can_decide": muc_phai_nop.period.is_open and dues.can_decide(request.user, muc_phai_nop.member),
        "today": timezone.localdate(),
    })
