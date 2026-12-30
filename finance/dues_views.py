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
    _require_view(request.user)
    if request.method == "POST":
        try:
            period = dues.open_period(
                request.user, name=request.POST.get("name", ""), standard_amount=request.POST.get("standard_amount"),
                starts_on=_date(request.POST.get("starts_on")), due_on=_date(request.POST.get("due_on")),
                note=request.POST.get("note", ""))
        except (GovernanceError, ValidationError) as exc:
            _explain(request, exc)
        else:
            messages.success(request, f"Đã mở kỳ quỹ {period.name} cho {period.dues.count()} thành viên.")
            return redirect("finance:period", pk=period.pk)
    return render(request, "finance/periods.html", {
        "boards": [dues.board(period) for period in FundPeriod.objects.all()[:12]],
        "can_collect": dues.can_collect(request.user),
        "today": timezone.localdate(),
    })


@club_member_required
def period(request, pk: int):
    _require_view(request.user)
    period = get_object_or_404(FundPeriod, pk=pk)
    if request.method == "POST":
        try:
            action = request.POST.get("action")
            if action == "sync":
                added, moved = dues.sync_members(request.user, period)
                messages.success(request, f"Đã thêm {added} thành viên và cập nhật Ban cho {moved} người.")
            elif action in ("close", "reopen"):
                period = dues.set_open(request.user, period, action == "reopen")
                messages.success(request, f"Kỳ quỹ {period.name}: {period.get_status_display().lower()}.")
            else:
                messages.error(request, "Thao tác không hợp lệ.")
        except (GovernanceError, ValidationError) as exc:
            _explain(request, exc)
        return redirect("finance:period", pk=period.pk)
    board = dues.board(period)
    chosen = {name: request.GET.get(name, "").strip() for name in ("ban", "trang-thai", "q")}
    return render(request, "finance/period.html", {
        "board": board,
        "period": period,
        "rows": board.filtered(unit=chosen["ban"], state=chosen["trang-thai"], query=chosen["q"]),
        "states": [(code, label, board.counts[code]) for code, label in dues.STATES.items()],
        "unit": chosen["ban"], "state": chosen["trang-thai"], "query": chosen["q"],
        "can_collect": dues.can_collect(request.user),
        "can_export": can_export_ledger(request.user),
        "missing": dues.missing_members(period) if period.is_open else 0,
    })


@club_member_required
def period_csv(request, pk: int):
    period = get_object_or_404(FundPeriod, pk=pk)
    response = HttpResponse(dues.export_board_csv(request.user, period), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="theo-doi-quy-{period.pk}.csv"'
    response["Cache-Control"] = "private, no-store"
    return response


@club_member_required
def due(request, pk: int):
    """Một thành viên trong một kỳ. Chính người đó xem được, người khác cần quyền xem quỹ."""
    due = get_object_or_404(FundDue.objects.select_related("period", "member", "department", "exempted_by"), pk=pk)
    if due.member_id != request.user.pk:
        _require_view(request.user)
    if request.method == "POST":
        try:
            action = request.POST.get("action")
            if action == "pay":
                entry = dues.record_payment(
                    request.user, member=due.member, period=due.period, amount=request.POST.get("amount"),
                    title=f"Quỹ {due.period.name}", paid_on=_date(request.POST.get("paid_on")),
                    note=request.POST.get("note", ""), receipt_file=request.FILES.get("receipt"))
                messages.success(
                    request, f"Đã ghi nhận {vnd(entry.amount)}đ (phiếu {entry.ledger_transaction.tx_code}). "
                    "Số tiền được tính sau khi người khác duyệt.")
            elif action in ("exempt", "charge"):
                dues.set_exemption(request.user, due, action == "exempt", request.POST.get("reason", ""))
                messages.success(request, "Đã miễn quỹ." if action == "exempt" else "Đã bỏ miễn quỹ.")
            elif action == "amount":
                dues.set_amount(request.user, due, request.POST.get("amount"), request.POST.get("reason", ""))
                messages.success(request, "Đã đổi mức quỹ.")
            else:
                messages.error(request, "Thao tác không hợp lệ.")
        except (GovernanceError, ValidationError) as exc:
            _explain(request, exc)
        return redirect("finance:due", pk=due.pk)
    return render(request, "finance/due.html", {
        "row": dues.row_of(due),
        "due": due,
        "payments": due.member.member_contributions.filter(period=due.period).select_related(
            "ledger_transaction__created_by", "ledger_transaction__approved_by"),
        "can_view_club": can_view_club_finance(request.user),
        "can_collect": due.period.is_open and dues.can_collect(request.user),
        "can_decide": due.period.is_open and dues.can_decide(request.user, due.member),
        "today": timezone.localdate(),
    })
