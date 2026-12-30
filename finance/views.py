"""
Giao diện Web Phase 5 — Quỹ & Tài chính CLB (`/workspace/tai-chinh/`).

- Thành viên: xem đóng góp quỹ cá nhân.
- Trưởng/Phó ban: đề xuất phiếu chi thuộc Ban mình (`PA-06`).
- BCN mảng Tài chính: lập phiếu (Maker), duyệt độc lập (Checker — `INV-03`), bút toán điều chỉnh.
- Cố vấn: chỉ đọc báo cáo tổng hợp (`INV-04`), không có form thao tác.
"""
from __future__ import annotations

import mimetypes

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date

from accounts.models import User
from operations.models import ClubEventProfile
from organization.models import ClubMembershipStatus, Department
from organization.permissions import PermissionEngine, club_member_required
from organization.services import GovernanceError
from programs.services import _is_pure_advisor

from .models import (
    AdjustmentDirection,
    FinancialTransaction,
    FundCategory,
    MemberContribution,
    TransactionStatus,
    TransactionType,
)
from . import dues
from .services import (
    bootstrap_finance_categories,
    can_export_ledger,
    can_propose_dept_expense,
    can_view_club_finance,
    can_view_transaction,
    compute_club_fund_summary,
    create_adjustment_transaction,
    create_financial_transaction,
    export_ledger_csv,
    review_financial_transaction,
)


def _int_or_none(value):
    value = (value or "").strip()
    return int(value) if value.isdigit() else None


@club_member_required
def finance_hub(request):
    """Trang chính của Tài chính: số dư, phiếu gần đây, kỳ thu quỹ, và nơi lập phiếu hoặc ghi nhận đóng quỹ."""
    nguoi_thuc_hien = request.user
    bootstrap_finance_categories()
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    duoc_xem_toan_clb = can_view_club_finance(nguoi_thuc_hien)
    duoc_lap = PermissionEngine.authorize(nguoi_thuc_hien, "club.finance.create_transaction")
    duoc_duyet = PermissionEngine.authorize(nguoi_thuc_hien, "club.finance.approve_transaction")
    ban_de_xuat_duoc = [
        d for d in Department.objects.filter(is_active=True) if can_propose_dept_expense(nguoi_thuc_hien, d)
    ]

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "create_transaction":
                phan_loai = get_object_or_404(FundCategory, pk=request.POST.get("category_id"))
                id_ban = _int_or_none(request.POST.get("department_id"))
                ban = Department.objects.filter(pk=id_ban, is_active=True).first() if id_ban else None
                id_su_kien = _int_or_none(request.POST.get("club_event_id"))
                su_kien_clb = ClubEventProfile.objects.filter(pk=id_su_kien).first() if id_su_kien else None
                tx = create_financial_transaction(
                    nguoi_thuc_hien,
                    tx_type=request.POST.get("tx_type", ""),
                    category=phan_loai,
                    title=request.POST.get("title", ""),
                    amount=request.POST.get("amount", ""),
                    transaction_date=parse_date(request.POST.get("transaction_date") or ""),
                    department=ban,
                    club_event=su_kien_clb,
                    description=request.POST.get("description", ""),
                    receipt_file=request.FILES.get("receipt"),
                    handled_by=User.objects.filter(pk=_int_or_none(request.POST.get("handled_by_id"))).first(),
                )
                messages.success(request, f"Đã lập phiếu {tx.tx_code}. Phiếu đang chờ người duyệt độc lập xác nhận.")
            elif hanh_dong == "record_contribution":
                thanh_vien = get_object_or_404(User, pk=request.POST.get("member_id"))
                id_ban = _int_or_none(request.POST.get("department_id"))
                ban = Department.objects.filter(pk=id_ban).first() if id_ban else None
                khoan_dong_gop = dues.record_contribution(
                    nguoi_thuc_hien,
                    member=thanh_vien,
                    period_label=request.POST.get("period_label", ""),
                    title=request.POST.get("title", ""),
                    amount=request.POST.get("amount", ""),
                    department=ban,
                    paid_on=parse_date(request.POST.get("paid_on") or ""),
                    note=request.POST.get("note", ""),
                    receipt_file=request.FILES.get("receipt"),
                )
                messages.success(
                    request,
                    f"Đã ghi nhận đóng góp của {thanh_vien.public_name} (phiếu {khoan_dong_gop.ledger_transaction.tx_code}).",
                )
            else:
                messages.error(request, "Thao tác không hợp lệ.")
            return redirect("finance:hub")
        except (GovernanceError, PermissionDenied, ValidationError) as exc:
            messages.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))

    dong_gop_cua_toi = list(
        MemberContribution.objects.select_related("ledger_transaction", "department").filter(
            member=nguoi_thuc_hien, period__isnull=True
        )[:20]
    )
    boi_canh = {
        "is_advisor": la_co_van,
        "can_view_club": duoc_xem_toan_clb,
        "can_make": duoc_lap and not la_co_van,
        "can_approve": duoc_duyet and not la_co_van,
        "can_export": can_export_ledger(nguoi_thuc_hien),
        "proposable_depts": ban_de_xuat_duoc,
        "dept_txs": [],
        "club_events": [],
        "my_contributions": dong_gop_cua_toi,
        "my_dues": dues.dues_of(nguoi_thuc_hien),
        # Tiền quỹ thành viên có biểu mẫu riêng ghi rõ người nộp, nên không lập bằng phiếu thu chung.
        "categories": list(FundCategory.objects.filter(is_active=True).exclude(tx_type="ADJUSTMENT").exclude(code="THU-QUY")),
        "tx_types": [(TransactionType.INCOME, "Phiếu thu"), (TransactionType.EXPENSE, "Phiếu chi")],
    }
    if duoc_xem_toan_clb:
        boi_canh["summary"] = compute_club_fund_summary()
        ky = dues.current_period()
        boi_canh["fund_board"] = dues.board(ky) if ky else None
        boi_canh["pending_txs"] = list(
            FinancialTransaction.objects.select_related("category", "department", "created_by")
            .filter(status=TransactionStatus.PENDING_APPROVAL)
            .order_by("transaction_date", "id")[:30]
        )
        boi_canh["recent_txs"] = list(
            FinancialTransaction.objects.select_related(
                "category", "department", "created_by", "approved_by", "handled_by"
            )[:40]
        )
        if duoc_lap and not la_co_van:
            boi_canh["active_members"] = list(
                User.objects.filter(club_membership__status=ClubMembershipStatus.ACTIVE)
                .order_by("full_name")[:300]
            )
            boi_canh["departments"] = list(Department.objects.filter(is_active=True))
    elif ban_de_xuat_duoc:
        boi_canh["dept_txs"] = list(
            FinancialTransaction.objects.select_related("category", "department", "created_by", "handled_by")
            .filter(department__in=ban_de_xuat_duoc)[:40]
        )
        boi_canh["club_events"] = list(
            ClubEventProfile.objects.select_related("event", "lead_department")
            .filter(lead_department__in=ban_de_xuat_duoc)[:30]
        )
    return render(request, "finance/hub.html", boi_canh)


@club_member_required
def transaction_detail(request, pk: int):
    """Trang chi tiết phiếu quỹ: duyệt, từ chối hoặc lập bút toán điều chỉnh tùy quyền của người xem."""
    nguoi_thuc_hien = request.user
    tx = get_object_or_404(
        FinancialTransaction.objects.select_related(
            "category", "department", "created_by", "handled_by", "approved_by", "adjusted_from", "legacy_expense"
        ),
        pk=pk,
    )
    if not can_view_transaction(nguoi_thuc_hien, tx):
        raise PermissionDenied("Bạn không có quyền xem phiếu tài chính này.")
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong in ("approve", "reject"):
                review_financial_transaction(
                    nguoi_thuc_hien,
                    tx,
                    approve=(hanh_dong == "approve"),
                    rejection_reason=request.POST.get("rejection_reason", ""),
                )
                messages.success(
                    request,
                    "Đã duyệt và ghi sổ." if hanh_dong == "approve" else "Đã từ chối phiếu.",
                )
            elif hanh_dong == "adjust":
                dieu_chinh = create_adjustment_transaction(
                    nguoi_thuc_hien,
                    tx,
                    direction=request.POST.get("direction", ""),
                    amount=request.POST.get("amount", ""),
                    reason=request.POST.get("reason", ""),
                    receipt_file=request.FILES.get("receipt"),
                )
                messages.success(request, f"Đã lập bút toán điều chỉnh {dieu_chinh.tx_code}.")
                return redirect("finance:transaction_detail", pk=dieu_chinh.pk)
            else:
                messages.error(request, "Thao tác không hợp lệ.")
            return redirect("finance:transaction_detail", pk=tx.pk)
        except (GovernanceError, PermissionDenied, ValidationError) as exc:
            messages.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))

    duoc_xet = (
        not la_co_van
        and tx.status == TransactionStatus.PENDING_APPROVAL
        and PermissionEngine.authorize(
            nguoi_thuc_hien, "club.finance.approve_transaction", target_user=tx.created_by
        )
    )
    duoc_dieu_chinh = (
        not la_co_van
        and tx.status == TransactionStatus.CONFIRMED
        and PermissionEngine.authorize(nguoi_thuc_hien, "club.finance.create_transaction")
    )
    return render(
        request,
        "finance/transaction_detail.html",
        {
            "tx": tx,
            "can_review": duoc_xet,
            "is_self_maker": tx.created_by_id == nguoi_thuc_hien.pk,
            "can_adjust": duoc_dieu_chinh,
            "adjustments": list(tx.adjustments.select_related("created_by")),
            "directions": AdjustmentDirection.choices,
        },
    )


@club_member_required
def transaction_receipt(request, pk: int):
    """Trả tệp chứng từ sau khi kiểm tra quyền; đặt no-store để trình duyệt không lưu lại bản sao."""
    tx = get_object_or_404(FinancialTransaction, pk=pk)
    if not can_view_transaction(request.user, tx):
        raise PermissionDenied("Bạn không có quyền xem chứng từ này.")
    if not tx.receipt:
        raise Http404("Phiếu này không có chứng từ đính kèm.")
    try:
        fh = tx.receipt.open("rb")
    except FileNotFoundError as exc:
        raise Http404("Không tìm thấy tệp chứng từ.") from exc
    ctype = tx.receipt_content_type or mimetypes.guess_type(tx.receipt.name)[0] or "application/octet-stream"
    phan_hoi_ngan = FileResponse(fh, content_type=ctype)
    phan_hoi_ngan["X-Content-Type-Options"] = "nosniff"
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    phan_hoi_ngan["Content-Disposition"] = f'inline; filename="{tx.tx_code}"'
    return phan_hoi_ngan


@club_member_required
def ledger_csv(request):
    noi_dung = export_ledger_csv(request.user)
    phan_hoi_ngan = HttpResponse(noi_dung, content_type="text/csv; charset=utf-8")
    phan_hoi_ngan["Content-Disposition"] = 'attachment; filename="so-cai-quy-kmg.csv"'
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan
