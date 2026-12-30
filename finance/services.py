"""
Tầng Nghiệp vụ Phase 5: Quản lý Quỹ & Tài chính Bất biến (`finance.services`):

- `WF22` & `INV-03`: Maker-Checker (`created_by != approved_by`).
- Bất biến giao dịch `CONFIRMED`: mọi sai lệch phải lập bút toán `ADJUSTMENT` (`CREDIT`/`DEBIT`).
- `CM-03` Bridge: Đồng bộ `organizing.Expense` -> Sổ cái và khoá sửa/xoá khi đã `CONFIRMED`.
- `PA-06`: Trưởng/Phó ban chỉ được đề xuất chi cho phạm vi Ban mình hoặc sự kiện Ban mình.
- `SEC-01`: Kiểm tra chứng từ hoá đơn (PDF/PNG/JPG/WEBP, magic bytes, <=10MB) và lưu trong `PrivateVaultStorage`.
- `SEC-02`: Xuất CSV an toàn với `safe_csv_row` chống Formula Injection.
"""
from __future__ import annotations

import csv
import hashlib
import io
import mimetypes
import os
import uuid
from datetime import date

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, User
from core.security import safe_csv_row
from notifications.models import NotificationKind
from notifications.services import notify_on_commit
from organization.models import (
    Appointment,
    Department,
    PositionCode,
)
from organization.permissions import PermissionEngine
from organization.services import GovernanceError
from programs.services import _is_active_club_actor, _is_pure_advisor

from .models import (
    AdjustmentDirection,
    ContributionStatus,
    FinancialTransaction,
    FundCategory,
    FundCategoryType,
    FundPeriod,
    MemberContribution,
    TransactionStatus,
    TransactionType,
)

MAX_RECEIPT_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_RECEIPT_EXTENSIONS = frozenset({".pdf", ".png", ".jpg", ".jpeg", ".webp"})


def bootstrap_finance_categories() -> list[FundCategory]:
    """Khởi tạo idempotent các danh mục Thu / Chi / Điều chỉnh mặc định của CLB KMG."""
    gia_tri_mac_dinh = [
        ("THU-QUY", "Đóng góp quỹ thành viên định kỳ", FundCategoryType.INCOME, 1, "Quỹ sinh hoạt định kỳ của thành viên các Ban"),
        ("THU-TAI-TRO", "Tài trợ & Hợp tác biểu diễn", FundCategoryType.INCOME, 2, "Nguồn thu tài trợ, cat-xe biểu diễn hợp tác"),
        ("THU-VE-CLB", "Kết chuyển doanh thu bán vé sự kiện", FundCategoryType.INCOME, 3, "Chuyển doanh thu vé thực thu từ hệ thống bán vé"),
        ("CHI-SU-KIEN", "Chi phí tổ chức sự kiện & sân khấu", FundCategoryType.EXPENSE, 4, "Âm thanh, ánh sáng, trang trí, MC, hậu cần đêm nhạc"),
        ("CHI-TAP-LUYEN", "Thuê phòng tập, nhạc cụ & đạo cụ", FundCategoryType.EXPENSE, 5, "Chi phí thuê studio, dây đàn, dùi trống, phụ kiện"),
        ("CHI-THIET-BI", "Mua sắm & bảo trì thiết bị CLB", FundCategoryType.EXPENSE, 6, "Micro, dây tín hiệu, mixer, vật tư kỹ thuật"),
        ("CHI-DAO-TAO", "Chi phí đào tạo & gắn kết nội bộ", FundCategoryType.EXPENSE, 7, "Workshop chuyên môn, tài liệu học thuật"),
        ("THU-KHAC", "Thu khác", FundCategoryType.INCOME, 8, "Khoản thu không thuộc quỹ thành viên, tài trợ hay vé"),
        ("CHI-LIEN-HOAN", "Ăn uống & liên hoan", FundCategoryType.EXPENSE, 9, "Liên hoan, nước uống, bữa ăn chung của CLB"),
        ("CHI-IN-AN", "In ấn & vật phẩm", FundCategoryType.EXPENSE, 10, "Áp phích, thẻ, áo, quà lưu niệm"),
        ("CHI-TEAMBUILDING", "Teambuilding & sự kiện nội bộ", FundCategoryType.EXPENSE, 11, "Dã ngoại, trò chơi, sinh hoạt gắn kết thành viên"),
        ("CHI-PHAT-SINH", "Chi phí phát sinh", FundCategoryType.EXPENSE, 12, "Khoản chi ngoài kế hoạch, cần ghi rõ nội dung"),
        ("DIEU-CHINH", "Bút toán điều chỉnh & hoàn ứng", FundCategoryType.ADJUSTMENT, 99, "Bút toán bù trừ sai sót sổ cái sau khi đã CONFIRMED"),
    ]
    da_co = {hang_muc.code: hang_muc for hang_muc in FundCategory.objects.filter(code__in=[dong_du_lieu[0] for dong_du_lieu in gia_tri_mac_dinh])}
    for ma, ten, loai_phieu, thu_tu, mo_ta_ngan in gia_tri_mac_dinh:
        if ma not in da_co:
            da_co[ma], _ = FundCategory.objects.get_or_create(
                code=ma,
                defaults={
                    "name": ten,
                    "tx_type": loai_phieu,
                    "display_order": thu_tu,
                    "description": mo_ta_ngan,
                },
            )
    return [da_co[dong_du_lieu[0]] for dong_du_lieu in gia_tri_mac_dinh]


def _generate_tx_code() -> str:
    return f"TX-{timezone.localdate():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"


def validate_receipt_file(uploaded_file) -> dict:
    """
    Xác thực tệp chứng từ hoá đơn (`SEC-01`, `WF20`):
    - Chỉ chấp nhận `.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp`, tối đa 10 MB.
    - Kiểm tra chữ ký byte đầu tệp (magic bytes) để chặn giả mạo HTML/SVG/PHP/EXE.
    """
    if uploaded_file is None:
        raise GovernanceError("Vui lòng chọn tệp chứng từ hoá đơn hợp lệ.")

    ten_tho = os.path.basename(getattr(uploaded_file, "name", "") or "").strip()
    if not ten_tho:
        raise GovernanceError("Tên tệp chứng từ không hợp lệ.")
    _, duoi_tep = os.path.splitext(ten_tho)
    duoi_tep = duoi_tep.lower()
    if duoi_tep not in ALLOWED_RECEIPT_EXTENSIONS:
        raise GovernanceError(
            f"Định dạng '{duoi_tep}' không được hỗ trợ cho chứng từ tài chính. Chỉ nhận PDF, PNG, JPG, JPEG, WEBP."
        )

    kich_thuoc = getattr(uploaded_file, "size", None)
    if kich_thuoc is not None and kich_thuoc > MAX_RECEIPT_BYTES:
        raise GovernanceError("Dung lượng chứng từ vượt quá 10 MB.")

    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    du_lieu = uploaded_file.read()
    try:
        uploaded_file.seek(0)
    except Exception:
        pass

    if not du_lieu:
        raise GovernanceError("Tệp chứng từ rỗng (0 bytes).")
    if len(du_lieu) > MAX_RECEIPT_BYTES:
        raise GovernanceError("Dung lượng chứng từ vượt quá 10 MB.")

    phan_dau_tep = du_lieu[:512]
    head_l = phan_dau_tep.lstrip().lower()
    if phan_dau_tep.startswith(b"MZ") or phan_dau_tep.startswith(b"\x7fELF") or any(
        sig in head_l for sig in (b"<script", b"<html", b"<!doctype html", b"<svg", b"<?php", b"#!")
    ):
        raise GovernanceError("Phát hiện mã độc hoặc script giả mạo chứng từ, đã chặn tải lên.")

    # Kiểm tra magic bytes theo từng định dạng cho phép
    if duoi_tep == ".pdf" and not phan_dau_tep.lstrip().startswith(b"%PDF-"):
        raise GovernanceError("Tệp .pdf không đúng cấu trúc PDF chuẩn.")
    elif duoi_tep == ".png" and not du_lieu.startswith(b"\x89PNG\r\n\x1a\n"):
        raise GovernanceError("Tệp .png không đúng cấu trúc PNG chuẩn.")
    elif duoi_tep in (".jpg", ".jpeg") and not du_lieu.startswith(b"\xff\xd8\xff"):
        raise GovernanceError("Tệp ảnh JPEG không đúng cấu trúc chuẩn.")
    elif duoi_tep == ".webp" and not (du_lieu[:4] == b"RIFF" and du_lieu[8:12] == b"WEBP"):
        raise GovernanceError("Tệp .webp không đúng cấu trúc WEBP chuẩn.")

    ma_kiem = hashlib.sha256(du_lieu).hexdigest()
    guessed_ct, _ = mimetypes.guess_type(ten_tho)
    loai_noi_dung = (
        getattr(uploaded_file, "content_type", "") or guessed_ct or "application/octet-stream"
    )[:120]
    ten_an_toan = f"{uuid.uuid4().hex}{duoi_tep}"
    return {
        "original_name": ten_tho[:255],
        "content_type": loai_noi_dung,
        "checksum_sha256": ma_kiem,
        "content_file": ContentFile(du_lieu, name=ten_an_toan),
    }


def can_view_club_finance(actor: User) -> bool:
    """Kiểm tra actor có quyền xem sổ cái quỹ cấp toàn CLB (kể cả Cố vấn đọc giám sát `INV-04`)."""
    if not actor or not getattr(actor, "is_authenticated", False) or not actor.pk:
        return False
    return any(
        PermissionEngine.authorize(actor, ma)
        for ma in (
            "club.finance.view_summary",
            "club.finance.create_transaction",
            "club.finance.approve_transaction",
        )
    )


def can_export_ledger(actor: User) -> bool:
    """Xem quỹ chưa đủ để xuất sổ. Quyền báo cáo chung cũ vẫn dùng được cho người đã được cấp."""
    return any(PermissionEngine.authorize(actor, ma) for ma in ("club.finance.export", "club.report.export"))


def can_propose_dept_expense(actor: User, department: Department | None) -> bool:
    """Kiểm tra Trưởng/Phó ban có quyền đề xuất khoản chi cho đúng Ban của mình."""
    if department is None or _is_pure_advisor(actor) or not _is_active_club_actor(actor):
        return False
    return PermissionEngine.authorize(
        actor, "dept.event.manage_internal", department=department
    ) or PermissionEngine.authorize(
        actor, "dept.proposal.submit_to_bcn", department=department
    )


def can_view_transaction(actor: User, tx: FinancialTransaction) -> bool:
    """Quyền xem chi tiết một phiếu thu/chi và tải chứng từ bảo mật (`SEC-01`, `PA-06`)."""
    if can_view_club_finance(actor):
        return True
    if not actor or not getattr(actor, "is_authenticated", False) or not actor.pk:
        return False
    if tx.created_by_id == actor.pk:
        return True
    if tx.department_id and can_propose_dept_expense(actor, tx.department):
        return True
    return False


def _notify_finance_approvers(actor: User, tx: FinancialTransaction) -> None:
    """Thông báo các Checker có quyền phê duyệt độc lập (loại trừ chính Maker `INV-03`)."""
    url = reverse("finance:transaction_detail", kwargs={"pk": tx.pk})
    ds_ung_vien = User.objects.filter(
        is_locked=False,
        appointments__is_active=True,
        appointments__ended_at__isnull=True,
    ).filter(
        Q(appointments__position__code=PositionCode.CHAIRMAN)
        | Q(appointments__permission_grants__is_active=True)
    ).exclude(pk=actor.pk).distinct()
    # Hỏi thẳng động cơ phân quyền để không lệch khi thêm hoặc tách gói quyền.
    ds_nguoi_nhan = [
        u for u in ds_ung_vien if PermissionEngine.authorize(u, "club.finance.approve_transaction")
    ]
    for nguoi_nhan in ds_nguoi_nhan:
        notify_on_commit(
            nguoi_nhan,
            NotificationKind.FINANCE_TX,
            f"Phiếu tài chính chờ duyệt: {tx.tx_code}",
            f"{actor.public_name} vừa lập {tx.get_tx_type_display().lower()} \"{tx.title}\" ({tx.amount:,}đ).",
            url=url,
        )


@transaction.atomic
def create_financial_transaction(
    actor: User,
    *,
    tx_type: str,
    category: FundCategory,
    title: str,
    amount: int,
    transaction_date: date | None = None,
    department: Department | None = None,
    club_event=None,
    description: str = "",
    receipt_file=None,
    handled_by: User | None = None,
) -> FinancialTransaction:
    """
    Lập phiếu Thu hoặc Chi mới ở trạng thái `PENDING_APPROVAL` (Maker-Checker `INV-03`).
    - Cố vấn bị chặn (`INV-04`).
    - Trưởng/Phó ban không có quyền tài chính toàn CLB chỉ được đề xuất phiếu CHI cho đúng Ban mình (`PA-06`).
    """
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không thể lập phiếu tài chính.")
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Tài khoản không có quyền hoạt động trong Không gian CLB.")

    if tx_type not in (TransactionType.INCOME, TransactionType.EXPENSE):
        raise GovernanceError("Hãy chọn lập phiếu thu hoặc phiếu chi.")

    co_quyen_lap_phieu_clb = PermissionEngine.authorize(actor, "club.finance.create_transaction")
    if not co_quyen_lap_phieu_clb:
        if tx_type != TransactionType.EXPENSE or department is None:
            raise PermissionDenied(
                "Bạn không có quyền lập phiếu tài chính toàn CLB. Cán bộ Ban chỉ được đề xuất phiếu chi thuộc Ban mình."
            )
        if not can_propose_dept_expense(actor, department):
            raise PermissionDenied(
                f"Bạn không có quyền đề xuất chi tiêu cho {department.name}."
            )

    if club_event is not None and department is not None:
        if (
            getattr(club_event, "lead_department_id", None)
            and club_event.lead_department_id != department.id
            and not co_quyen_lap_phieu_clb
        ):
            raise PermissionDenied(
                "Sự kiện được chọn không thuộc phạm vi Ban của bạn."
            )

    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Vui lòng nhập nội dung phiếu thu / chi.")
    try:
        gia_tri_tien = int(amount)
    except (TypeError, ValueError) as exc:
        raise GovernanceError("Số tiền giao dịch không hợp lệ.") from exc
    if gia_tri_tien <= 0:
        raise GovernanceError("Số tiền giao dịch phải lớn hơn 0 VND.")

    if category.tx_type != tx_type:
        raise GovernanceError(
            f"Danh mục '{category.name}' ({category.get_tx_type_display()}) không khớp loại phiếu."
        )

    if handled_by is not None and handled_by != actor and not _is_active_club_actor(handled_by):
        raise GovernanceError("Người phụ trách phải là thành viên đang sinh hoạt tại CLB.")

    thong_tin_chung_tu = validate_receipt_file(receipt_file) if receipt_file is not None else None

    tx = FinancialTransaction(
        tx_code=_generate_tx_code(),
        tx_type=tx_type,
        status=TransactionStatus.PENDING_APPROVAL,
        category=category,
        department=department,
        club_event=club_event,
        title=tieu_de_sach[:200],
        description=(description or "").strip(),
        amount=gia_tri_tien,
        transaction_date=transaction_date or timezone.localdate(),
        created_by=actor,
        handled_by=handled_by or actor,
    )
    if thong_tin_chung_tu:
        tx.receipt = thong_tin_chung_tu["content_file"]
        tx.receipt_original_name = thong_tin_chung_tu["original_name"]
        tx.receipt_content_type = thong_tin_chung_tu["content_type"]
        tx.receipt_checksum_sha256 = thong_tin_chung_tu["checksum_sha256"]
    tx.save()

    AuditLog.write(
        actor,
        "Lập phiếu tài chính",
        tx.tx_code,
        f"{tx.get_tx_type_display()} · {tx.title} · {tx.amount:,}đ",
    )
    _notify_finance_approvers(actor, tx)
    return tx


@transaction.atomic
def review_financial_transaction(
    actor: User,
    tx: FinancialTransaction,
    *,
    approve: bool,
    rejection_reason: str = "",
) -> FinancialTransaction:
    """
    Phê duyệt hoặc từ chối phiếu tài chính bởi Checker độc lập (`INV-03`).
    - Bắt buộc có quyền `club.finance.approve_transaction` và `actor != tx.created_by`.
    - Sau khi chuyển sang `CONFIRMED`, giao dịch trở thành BẤT BIẾN toàn phần.
    """
    # Giữ cùng thứ tự khóa với model Expense/FinancialTransaction để tránh
    # vừa sửa khoản chi vừa duyệt sổ quỹ hoặc deadlock giữa hai thao tác.
    from organizing.models import Expense
    ma_khoan_chi = FinancialTransaction.objects.filter(pk=tx.pk).values_list("legacy_expense_id", flat=True).get()
    khoan_chi_kieu_cu = None
    if ma_khoan_chi:
        khoan_chi_kieu_cu = Expense.objects.select_for_update().get(pk=ma_khoan_chi)
    phieu_da_khoa = FinancialTransaction.objects.select_for_update().select_related(
        "created_by", "category", "department"
    ).get(pk=tx.pk)

    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không thể phê duyệt giao dịch tài chính.")
    PermissionEngine.require(
        actor,
        "club.finance.approve_transaction",
        target_user=phieu_da_khoa.created_by,
    )

    if phieu_da_khoa.status != TransactionStatus.PENDING_APPROVAL:
        raise GovernanceError(
            f"Phiếu {phieu_da_khoa.tx_code} đã ở trạng thái '{phieu_da_khoa.get_status_display()}', không thể duyệt lại."
        )

    bay_gio = timezone.now()
    if approve:
        if khoan_chi_kieu_cu is not None and (
            khoan_chi_kieu_cu.amount != phieu_da_khoa.amount
            or khoan_chi_kieu_cu.spent_on != phieu_da_khoa.transaction_date
        ):
            raise GovernanceError(
                "Khoản chi nguồn đã thay đổi sau khi kết chuyển. Hãy đối soát lại phiếu trước khi duyệt."
            )
        phieu_da_khoa.status = TransactionStatus.CONFIRMED
        phieu_da_khoa.approved_by = actor
        phieu_da_khoa.approved_at = bay_gio
        phieu_da_khoa.rejection_reason = ""
        phieu_da_khoa.save()

        # Tự động xác nhận khoản đóng góp thành viên liên kết (nếu có)
        khoan_dong_gop = getattr(phieu_da_khoa, "member_contribution", None)
        if khoan_dong_gop is not None:
            khoan_dong_gop.status = ContributionStatus.CONFIRMED
            if not khoan_dong_gop.paid_on:
                khoan_dong_gop.paid_on = phieu_da_khoa.transaction_date
            khoan_dong_gop.save(update_fields=["status", "paid_on"])

        AuditLog.write(
            actor,
            "Duyệt ghi sổ quỹ CLB",
            phieu_da_khoa.tx_code,
            f"CONFIRMED · {phieu_da_khoa.amount:,}đ (Người lập: {phieu_da_khoa.created_by.username})",
        )
        notify_on_commit(
            phieu_da_khoa.created_by,
            NotificationKind.FINANCE_TX,
            f"Phiếu {phieu_da_khoa.tx_code} đã được duyệt ghi sổ",
            f"{actor.public_name} đã xác nhận ghi sổ khoản '{phieu_da_khoa.title}' ({phieu_da_khoa.amount:,}đ).",
            url=reverse("finance:transaction_detail", kwargs={"pk": phieu_da_khoa.pk}),
        )
    else:
        ly_do_sach = (rejection_reason or "").strip()
        if not ly_do_sach:
            raise GovernanceError("Vui lòng nêu rõ lý do khi từ chối phiếu tài chính.")
        phieu_da_khoa.status = TransactionStatus.REJECTED
        phieu_da_khoa.approved_by = actor
        phieu_da_khoa.approved_at = bay_gio
        phieu_da_khoa.rejection_reason = ly_do_sach[:300]
        phieu_da_khoa.save()

        khoan_dong_gop = getattr(phieu_da_khoa, "member_contribution", None)
        if khoan_dong_gop is not None:
            khoan_dong_gop.status = ContributionStatus.CANCELLED
            khoan_dong_gop.save(update_fields=["status"])

        AuditLog.write(
            actor,
            "Từ chối phiếu tài chính",
            phieu_da_khoa.tx_code,
            f"REJECTED: {ly_do_sach}",
        )
        notify_on_commit(
            phieu_da_khoa.created_by,
            NotificationKind.FINANCE_TX,
            f"Phiếu {phieu_da_khoa.tx_code} bị từ chối",
            f"{actor.public_name} đã từ chối '{phieu_da_khoa.title}': {ly_do_sach}",
            url=reverse("finance:transaction_detail", kwargs={"pk": phieu_da_khoa.pk}),
        )
    return phieu_da_khoa


@transaction.atomic
def create_adjustment_transaction(
    actor: User,
    original_tx: FinancialTransaction,
    *,
    direction: str,
    amount: int,
    reason: str,
    receipt_file=None,
) -> FinancialTransaction:
    """
    Lập bút toán điều chỉnh / bù trừ (`ADJUSTMENT`) nối về giao dịch đã `CONFIRMED`.
    Bút toán điều chỉnh cũng đi qua quy trình Maker-Checker `PENDING_APPROVAL -> CONFIRMED`.
    """
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    PermissionEngine.require(actor, "club.finance.create_transaction")

    if original_tx.status != TransactionStatus.CONFIRMED:
        raise GovernanceError(
            "Chỉ lập bút toán ADJUSTMENT cho giao dịch đã được duyệt ghi sổ (CONFIRMED)."
        )
    if direction not in AdjustmentDirection.values:
        raise GovernanceError("Chiều điều chỉnh phải là CREDIT (cộng) hoặc DEBIT (trừ).")
    try:
        gia_tri_tien = int(amount)
    except (TypeError, ValueError) as exc:
        raise GovernanceError("Số tiền điều chỉnh không hợp lệ.") from exc
    if gia_tri_tien <= 0:
        raise GovernanceError("Số tiền điều chỉnh phải lớn hơn 0 VND.")
    ly_do_sach = (reason or "").strip()
    if not ly_do_sach:
        raise GovernanceError("Bắt buộc nhập lý do kế toán cho bút toán điều chỉnh.")

    bootstrap_finance_categories()
    hang_muc_dieu_chinh = FundCategory.objects.get(code="DIEU-CHINH")
    thong_tin_chung_tu = validate_receipt_file(receipt_file) if receipt_file is not None else None

    phieu_dieu_chinh = FinancialTransaction(
        tx_code=_generate_tx_code(),
        tx_type=TransactionType.ADJUSTMENT,
        status=TransactionStatus.PENDING_APPROVAL,
        category=hang_muc_dieu_chinh,
        department=original_tx.department,
        club_event=original_tx.club_event,
        title=f"Điều chỉnh {original_tx.tx_code}: {ly_do_sach[:130]}",
        description=f"Điều chỉnh cho phiếu gốc {original_tx.tx_code} ({original_tx.amount:,}đ). Lý do: {ly_do_sach}",
        amount=gia_tri_tien,
        adjustment_direction=direction,
        adjusted_from=original_tx,
        transaction_date=timezone.localdate(),
        created_by=actor,
    )
    if thong_tin_chung_tu:
        phieu_dieu_chinh.receipt = thong_tin_chung_tu["content_file"]
        phieu_dieu_chinh.receipt_original_name = thong_tin_chung_tu["original_name"]
        phieu_dieu_chinh.receipt_content_type = thong_tin_chung_tu["content_type"]
        phieu_dieu_chinh.receipt_checksum_sha256 = thong_tin_chung_tu["checksum_sha256"]
    phieu_dieu_chinh.save()

    AuditLog.write(
        actor,
        "Lập bút toán điều chỉnh (ADJUSTMENT)",
        phieu_dieu_chinh.tx_code,
        f"{direction} {gia_tri_tien:,}đ <- {original_tx.tx_code}",
    )
    _notify_finance_approvers(actor, phieu_dieu_chinh)
    return phieu_dieu_chinh


@transaction.atomic
def record_member_contribution(
    actor: User,
    *,
    member: User,
    period_label: str,
    title: str,
    amount: int,
    department: Department | None = None,
    paid_on: date | None = None,
    note: str = "",
    receipt_file=None,
    period: FundPeriod | None = None,
) -> MemberContribution:
    """Ghi nhận đóng góp quỹ thành viên và đồng bộ tạo phiếu thu `PENDING_APPROVAL` trên sổ cái.

    Tiền nộp cho một kỳ quỹ phải đi qua `finance.dues`, nơi kiểm tra kỳ còn mở và người nộp không được miễn.
    """
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    PermissionEngine.require(actor, "club.finance.create_transaction")

    bootstrap_finance_categories()
    hang_muc_quy = FundCategory.objects.get(code="THU-QUY")
    ky_sach = (period_label or "").strip() or f"{timezone.localdate():%Y}-Q{(timezone.localdate().month - 1)//3 + 1}"
    tieu_de_sach = (title or "").strip() or f"Đóng góp quỹ {ky_sach} · {member.public_name}"

    tx = create_financial_transaction(
        actor,
        tx_type=TransactionType.INCOME,
        category=hang_muc_quy,
        title=f"{tieu_de_sach} ({member.public_name})",
        amount=amount,
        transaction_date=paid_on or timezone.localdate(),
        department=department,
        description=note,
        receipt_file=receipt_file,
    )
    khoan_dong_gop = MemberContribution.objects.create(
        member=member,
        department=department,
        period=period,
        period_label=ky_sach[:60],
        title=tieu_de_sach[:200],
        amount=tx.amount,
        status=ContributionStatus.PENDING,
        ledger_transaction=tx,
        paid_on=paid_on or timezone.localdate(),
        note=(note or "")[:255],
        recorded_by=actor,
    )
    AuditLog.write(
        actor,
        "Ghi nhận đóng góp quỹ thành viên",
        member,
        f"{ky_sach} · {tx.amount:,}đ · {tx.tx_code}",
    )
    return khoan_dong_gop


@transaction.atomic
def sync_legacy_expense_to_ledger(
    actor: User,
    legacy_expense,
    *,
    department: Department | None = None,
) -> FinancialTransaction:
    """
    Cầu nối tương thích ngược `CM-03`: kết chuyển một `organizing.Expense` lên sổ cái chính thức.
    Sau khi phiếu này được Checker duyệt (`CONFIRMED`), khoản chi legacy bị khoá sửa/xoá hoàn toàn.
    """
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")

    co_quyen_lap_phieu_clb = PermissionEngine.authorize(actor, "club.finance.create_transaction")
    if not co_quyen_lap_phieu_clb:
        if not can_propose_dept_expense(actor, department):
            raise PermissionDenied("Bạn không có quyền kết chuyển khoản chi này lên sổ cái quỹ.")

    from organizing.models import Expense
    legacy_expense = Expense.objects.select_for_update().select_related("event").get(pk=legacy_expense.pk)
    phieu_lien_ket = FinancialTransaction.objects.filter(legacy_expense_id=legacy_expense.pk).first()
    if phieu_lien_ket is not None:
        raise GovernanceError(
            f"Khoản chi '{legacy_expense.title}' đã được liên kết với phiếu {phieu_lien_ket.tx_code}."
        )

    bootstrap_finance_categories()
    hang_muc_chi_su_kien = FundCategory.objects.get(code="CHI-SU-KIEN")
    tx = FinancialTransaction.objects.create(
        tx_code=_generate_tx_code(),
        tx_type=TransactionType.EXPENSE,
        status=TransactionStatus.PENDING_APPROVAL,
        category=hang_muc_chi_su_kien,
        department=department,
        title=f"[Quyết toán SK: {legacy_expense.event.name}] {legacy_expense.title}"[:200],
        description=legacy_expense.note or f"Đồng bộ từ ngân sách sự kiện {legacy_expense.event.name}",
        amount=int(legacy_expense.amount),
        transaction_date=legacy_expense.spent_on,
        legacy_expense=legacy_expense,
        created_by=actor,
    )
    AuditLog.write(
        actor,
        "Kết chuyển Expense sự kiện -> Sổ cái Quỹ (CM-03)",
        tx.tx_code,
        f"Expense#{legacy_expense.pk} · {legacy_expense.amount:,}đ",
    )
    _notify_finance_approvers(actor, tx)
    return tx


def compute_club_fund_summary() -> dict:
    """Tổng hợp số liệu Sổ cái Quỹ CLB (CONFIRMED) + Thống kê đối chiếu hệ thống vé/ngân sách sự kiện cũ (chỉ đọc)."""
    da_xac_nhan = FinancialTransaction.objects.filter(status=TransactionStatus.CONFIRMED)
    loc_khoan_thu = Q(tx_type=TransactionType.INCOME) | Q(
        tx_type=TransactionType.ADJUSTMENT, adjustment_direction=AdjustmentDirection.CREDIT
    )
    loc_khoan_chi = Q(tx_type=TransactionType.EXPENSE) | Q(
        tx_type=TransactionType.ADJUSTMENT, adjustment_direction=AdjustmentDirection.DEBIT
    )
    # Một lần quét sổ cái thay vì lặp tổng hợp theo từng loại trạng thái.
    cac_tong = FinancialTransaction.objects.aggregate(
        income=Sum("amount", filter=Q(status=TransactionStatus.CONFIRMED) & loc_khoan_thu, default=0),
        expense=Sum("amount", filter=Q(status=TransactionStatus.CONFIRMED) & loc_khoan_chi, default=0),
        pending=Count("pk", filter=Q(status=TransactionStatus.PENDING_APPROVAL)),
        rejected=Count("pk", filter=Q(status=TransactionStatus.REJECTED)),
        confirmed=Count("pk", filter=Q(status=TransactionStatus.CONFIRMED)),
        member_income=Sum("amount", default=0, filter=Q(
            status=TransactionStatus.CONFIRMED, tx_type=TransactionType.INCOME, category__code="THU-QUY")),
        expense_count=Count("pk", filter=Q(status=TransactionStatus.CONFIRMED, tx_type=TransactionType.EXPENSE)),
    )
    thu_da_ghi_so, chi_da_ghi_so = cac_tong["income"], cac_tong["expense"]
    so_dang_cho, so_bi_tu_choi = cac_tong["pending"], cac_tong["rejected"]

    # Gom ở SQL để số truy vấn không tăng theo số danh mục/Ban hay số giao dịch.
    tong_theo_hang_muc = {
        dong_du_lieu["category_id"]: dong_du_lieu
        for dong_du_lieu in da_xac_nhan.order_by().values("category_id").annotate(count=Count("pk"), total=Sum("amount"))
    }
    theo_hang_muc = [
        {"category": hang_muc, "count": tong_theo_hang_muc[hang_muc.pk]["count"], "total": int(tong_theo_hang_muc[hang_muc.pk]["total"])}
        for hang_muc in FundCategory.objects.filter(is_active=True)
        if hang_muc.pk in tong_theo_hang_muc
    ]
    tong_theo_ban = {
        dong_du_lieu["department_id"]: dong_du_lieu
        for dong_du_lieu in da_xac_nhan.order_by().values("department_id").annotate(
            income=Sum("amount", filter=loc_khoan_thu, default=0),
            expense=Sum("amount", filter=loc_khoan_chi, default=0),
        )
    }
    theo_ban = []
    for ban in Department.objects.filter(is_active=True):
        tong = tong_theo_ban.get(ban.pk, {})
        tong_thu_moi, tong_chi_moi = int(tong.get("income", 0)), int(tong.get("expense", 0))
        theo_ban.append({"department": ban, "income": tong_thu_moi, "expense": tong_chi_moi, "net": tong_thu_moi - tong_chi_moi})

    # Đối chiếu chỉ đọc sang hệ thống vé & Expense sự kiện legacy
    from organizing.models import Expense
    from registrations.models import Ticket, TicketStatus

    tien_ve_kieu_cu = (
        Ticket.objects.filter(
            status__in=[TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN],
            price__gt=0,
        ).aggregate(total=Sum("price"))["total"]
        or 0
    )
    tong_chi_kieu_cu = Expense.objects.aggregate(total=Sum("amount"))["total"] or 0
    so_khoan_chi_cu_da_khoa = Expense.objects.filter(
        ledger_transaction__status=TransactionStatus.CONFIRMED
    ).count()

    return {
        "confirmed_income": int(thu_da_ghi_so),
        "confirmed_expense": int(chi_da_ghi_so),
        "net_club_balance": int(thu_da_ghi_so) - int(chi_da_ghi_so),
        "member_income": int(cac_tong["member_income"]),
        "other_income": int(thu_da_ghi_so) - int(cac_tong["member_income"]),
        "expense_count": cac_tong["expense_count"],
        "pending_count": so_dang_cho,
        "rejected_count": so_bi_tu_choi,
        "confirmed_count": cac_tong["confirmed"],
        "by_category": theo_hang_muc,
        "by_department": theo_ban,
        "legacy_ticket_revenue": int(tien_ve_kieu_cu),
        "legacy_expense_total": int(tong_chi_kieu_cu),
        "legacy_expense_locked_count": so_khoan_chi_cu_da_khoa,
        "member_contributions_confirmed": (
            MemberContribution.objects.filter(
                status=ContributionStatus.CONFIRMED
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        ),
    }


def export_ledger_csv(actor: User) -> str:
    """Xuất Sổ cái Tài chính CLB ra chuỗi CSV chuẩn UTF-8 BOM + chống CSV Injection."""
    if not can_export_ledger(actor):
        raise PermissionDenied("Bạn không có quyền xuất báo cáo tài chính CLB.")

    bo_dem_tam = io.StringIO()
    bo_dem_tam.write("\ufeff")
    bo_ghi = csv.writer(bo_dem_tam)
    bo_ghi.writerow(
        [
            "Mã phiếu",
            "Ngày phát sinh",
            "Loại phiếu",
            "Danh mục",
            "Ban liên quan",
            "Nội dung",
            "Số tiền ký hiệu (VND)",
            "Trạng thái",
            "Người lập",
            "Người duyệt",
            "Phiếu gốc điều chỉnh",
            "Người phụ trách",
            "Có chứng từ",
        ]
    )
    ds_phieu = FinancialTransaction.objects.select_related(
        "category", "department", "created_by", "approved_by", "adjusted_from", "handled_by"
    ).order_by("-transaction_date", "-id")
    for tx in ds_phieu:
        bo_ghi.writerow(
            safe_csv_row(
                [
                    tx.tx_code,
                    tx.transaction_date.strftime("%d/%m/%Y"),
                    tx.get_tx_type_display(),
                    tx.category.name,
                    tx.department.name if tx.department_id else "Toàn CLB",
                    tx.title,
                    tx.signed_amount,
                    tx.get_status_display(),
                    tx.created_by.public_name if tx.created_by_id else "",
                    tx.approved_by.public_name if tx.approved_by_id else "",
                    tx.adjusted_from.tx_code if tx.adjusted_from_id else "",
                    tx.handled_by.public_name if tx.handled_by_id else "",
                    "Có" if tx.receipt else "",
                ]
            )
        )
    return bo_dem_tam.getvalue()
