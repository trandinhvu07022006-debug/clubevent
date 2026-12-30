"""
REST API `/api/v1/finance/...` — Phase 5 Quỹ & Tài chính Bất biến.
"""
from __future__ import annotations

from functools import wraps

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import User
from organization.api_views import _parse_json_body, api_error, api_ok
from organization.models import Department
from organization.permissions import api_login_required
from organization.services import GovernanceError

from .dues import record_contribution
from .models import FinancialTransaction, FundCategory, MemberContribution
from .services import (
    can_view_club_finance,
    can_view_transaction,
    compute_club_fund_summary,
    create_adjustment_transaction,
    create_financial_transaction,
    export_ledger_csv,
    review_financial_transaction,
)


def _api_guard(view_func):
    """Bọc API tài chính: đổi lỗi nghiệp vụ, thiếu quyền, không tìm thấy thành JSON có mã lỗi thay vì trang HTML."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except PermissionDenied as exc:
            return api_error("PERMISSION_DENIED", str(exc) or "Không đủ quyền.", status=403)
        except Http404:
            return api_error("NOT_FOUND", "Không tìm thấy tài nguyên.", status=404)
        except ValidationError as exc:
            return api_error("VALIDATION_ERROR", "; ".join(exc.messages), status=400)
        except GovernanceError as exc:
            return api_error(getattr(exc, "code", "BUSINESS_RULE"), str(exc), status=400)

    return wrapper


def tx_to_json(tx: FinancialTransaction) -> dict:
    """Đổi một phiếu quỹ sang dữ liệu JSON trả về cho API."""
    return {
        "id": tx.id,
        "tx_code": tx.tx_code,
        "tx_type": tx.tx_type,
        "status": tx.status,
        "category": tx.category.code,
        "department_id": tx.department_id,
        "title": tx.title,
        "amount": int(tx.amount),
        "signed_amount": tx.signed_amount,
        "adjustment_direction": tx.adjustment_direction or None,
        "adjusted_from_id": tx.adjusted_from_id,
        "legacy_expense_id": tx.legacy_expense_id,
        "transaction_date": tx.transaction_date.isoformat(),
        "has_receipt": bool(tx.receipt),
        "created_by_id": tx.created_by_id,
        "approved_by_id": tx.approved_by_id,
        "approved_at": tx.approved_at.isoformat() if tx.approved_at else None,
        "rejection_reason": tx.rejection_reason,
    }


def contribution_to_json(c: MemberContribution) -> dict:
    return {
        "id": c.id,
        "period_label": c.period_label,
        "title": c.title,
        "amount": int(c.amount),
        "status": c.status,
        "paid_on": c.paid_on.isoformat() if c.paid_on else None,
        "department_id": c.department_id,
        "tx_code": c.ledger_transaction.tx_code if c.ledger_transaction_id else None,
    }


@require_GET
@api_login_required
@_api_guard
def api_finance_summary(request):
    """API tổng quan quỹ CLB; chỉ người được xem tài chính mới gọi được."""
    if not can_view_club_finance(request.user):
        raise PermissionDenied("Bạn không có quyền xem báo cáo quỹ CLB.")
    s = compute_club_fund_summary()
    return api_ok(
        {
            "confirmed_income": s["confirmed_income"],
            "confirmed_expense": s["confirmed_expense"],
            "net_club_balance": s["net_club_balance"],
            "pending_count": s["pending_count"],
            "confirmed_count": s["confirmed_count"],
            "rejected_count": s["rejected_count"],
            "legacy_ticket_revenue": s["legacy_ticket_revenue"],
            "legacy_expense_total": s["legacy_expense_total"],
            "legacy_expense_locked_count": s["legacy_expense_locked_count"],
            "by_department": [
                {"department_id": r["department"].id, "income": r["income"], "expense": r["expense"], "net": r["net"]}
                for r in s["by_department"]
            ],
        }
    )


@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_finance_transactions(request):
    """API sổ quỹ: GET liệt kê tối đa 200 phiếu theo bộ lọc, POST lập phiếu mới ở trạng thái chờ duyệt."""
    nguoi_thuc_hien = request.user
    if request.method == "GET":
        if not can_view_club_finance(nguoi_thuc_hien):
            raise PermissionDenied("Bạn không có quyền xem sổ cái quỹ CLB.")
        qs = FinancialTransaction.objects.select_related("category")
        trang_thai = request.GET.get("status")
        if trang_thai:
            qs = qs.filter(status=trang_thai)
        return api_ok([tx_to_json(t) for t in qs[:200]])

    du_lieu_gui = _parse_json_body(request)
    phan_loai = FundCategory.objects.filter(code=du_lieu_gui.get("category", "")).first()
    if phan_loai is None:
        raise GovernanceError("Danh mục quỹ không hợp lệ.")
    ban = None
    if du_lieu_gui.get("department_id"):
        ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"), is_active=True)
    tx = create_financial_transaction(
        nguoi_thuc_hien,
        tx_type=du_lieu_gui.get("tx_type", ""),
        category=phan_loai,
        title=du_lieu_gui.get("title", ""),
        amount=du_lieu_gui.get("amount"),
        transaction_date=parse_date(du_lieu_gui.get("transaction_date") or ""),
        department=ban,
        description=du_lieu_gui.get("description", ""),
    )
    return api_ok(tx_to_json(tx), status=201)


@require_GET
@api_login_required
@_api_guard
def api_finance_transaction_detail(request, pk: int):
    tx = get_object_or_404(FinancialTransaction.objects.select_related("category"), pk=pk)
    if not can_view_transaction(request.user, tx):
        raise PermissionDenied("Bạn không có quyền xem phiếu tài chính này.")
    return api_ok(tx_to_json(tx))


@require_POST
@api_login_required
@_api_guard
def api_finance_transaction_review(request, pk: int):
    """API duyệt hoặc từ chối phiếu quỹ; người lập phiếu không được tự duyệt phiếu của mình."""
    tx = get_object_or_404(FinancialTransaction, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    quyet_dinh = (du_lieu_gui.get("decision") or "").upper()
    if quyet_dinh not in ("APPROVE", "REJECT"):
        raise GovernanceError("decision phải là APPROVE hoặc REJECT.")
    tx = review_financial_transaction(
        request.user,
        tx,
        approve=(quyet_dinh == "APPROVE"),
        rejection_reason=du_lieu_gui.get("rejection_reason", ""),
    )
    return api_ok(tx_to_json(tx))


@require_POST
@api_login_required
@_api_guard
def api_finance_transaction_adjust(request, pk: int):
    tx = get_object_or_404(FinancialTransaction, pk=pk)
    du_lieu_gui = _parse_json_body(request)
    dieu_chinh = create_adjustment_transaction(
        request.user,
        tx,
        direction=du_lieu_gui.get("direction", ""),
        amount=du_lieu_gui.get("amount"),
        reason=du_lieu_gui.get("reason", ""),
    )
    return api_ok(tx_to_json(dieu_chinh), status=201)


@require_http_methods(["POST"])
@api_login_required
@_api_guard
def api_finance_contributions(request):
    """API ghi nhận đóng quỹ của thành viên theo kỳ."""
    du_lieu_gui = _parse_json_body(request)
    thanh_vien = get_object_or_404(User, pk=du_lieu_gui.get("member_id"))
    ban = None
    if du_lieu_gui.get("department_id"):
        ban = get_object_or_404(Department, pk=du_lieu_gui.get("department_id"))
    c = record_contribution(
        request.user,
        member=thanh_vien,
        period_label=du_lieu_gui.get("period_label", ""),
        title=du_lieu_gui.get("title", ""),
        amount=du_lieu_gui.get("amount"),
        department=ban,
        paid_on=parse_date(du_lieu_gui.get("paid_on") or ""),
        note=du_lieu_gui.get("note", ""),
    )
    return api_ok(contribution_to_json(c), status=201)


@require_GET
@api_login_required
@_api_guard
def api_finance_my_contributions(request):
    """Chính chủ (kể cả thành viên đang SUSPENDED) xem lịch sử đóng góp quỹ của mình."""
    ds_muc = MemberContribution.objects.select_related("ledger_transaction").filter(member=request.user)
    return api_ok([contribution_to_json(c) for c in ds_muc[:100]])


@require_GET
@api_login_required
@_api_guard
def api_finance_ledger_export(request):
    noi_dung = export_ledger_csv(request.user)
    phan_hoi_ngan = HttpResponse(noi_dung, content_type="text/csv; charset=utf-8")
    phan_hoi_ngan["Content-Disposition"] = 'attachment; filename="so-cai-quy-kmg.csv"'
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan
