"""Kỳ quỹ thành viên: mở kỳ, mức phải nộp, miễn quỹ, ghi nhận nộp và bảng theo dõi.

Số đã nộp chỉ có một nguồn là sổ cái: phiếu thu đã duyệt cộng trừ bút toán điều chỉnh của phiếu đó.
Còn thiếu, tiến độ và trạng thái được tính khi đọc, không lưu lại ở đâu.
"""
from __future__ import annotations

import csv
import io
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import AuditLog, User
from core.security import safe_csv_row
from organization.departments import vn_slug
from organization.models import (
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    DepartmentMembership,
    DeptMembershipStatus,
    PositionCode,
    ScopeType,
)
from organization.permissions import PermissionEngine
from organization.services import GovernanceError
from programs.services import _is_pure_advisor

from .models import (
    FinancialTransaction,
    FundDue,
    FundPeriod,
    FundPeriodStatus,
    MemberContribution,
    TransactionStatus,
)
from .services import can_export_ledger, record_member_contribution

EXECUTIVE = (PositionCode.CHAIRMAN, PositionCode.VICE_CHAIRMAN)
PAID, PARTIAL, UNPAID, EXEMPT = "PAID", "PARTIAL", "UNPAID", "EXEMPT"
STATES = {PAID: "Đã nộp đủ", PARTIAL: "Nộp một phần", UNPAID: "Chưa nộp", EXEMPT: "Miễn quỹ"}


# --- Đọc ----------------------------------------------------------------------------------------------
@dataclass
class DueRow:
    """Một dòng trong bảng theo dõi."""

    due: FundDue
    paid: int = 0
    pending: int = 0
    last_paid_on: date | None = None

    @property
    def required(self) -> int:
        return 0 if self.due.is_exempt else self.due.amount

    @property
    def remaining(self) -> int:
        return max(self.required - self.paid, 0)

    @property
    def surplus(self) -> int:
        return max(self.paid - self.required, 0)

    @property
    def percent(self) -> int | None:
        return self.paid * 100 // self.required if self.required else None

    @property
    def state(self) -> str:
        if self.due.is_exempt:
            return EXEMPT
        if self.paid >= self.due.amount:
            return PAID
        return PARTIAL if self.paid > 0 else UNPAID

    @property
    def state_label(self) -> str:
        return STATES[self.state]


@dataclass
class Board:
    """Toàn bộ một kỳ quỹ. `rows` có thể đã lọc, còn các con số tổng luôn tính trên cả kỳ."""

    period: FundPeriod
    rows: list[DueRow]
    counts: Counter = field(init=False)

    def __post_init__(self):
        self.counts = Counter(dong_du_lieu.state for dong_du_lieu in self.rows)
        self.members = len(self.rows)
        self.paying = self.members - self.counts[EXEMPT]
        self.required = sum(dong_du_lieu.required for dong_du_lieu in self.rows)
        self.collected = sum(dong_du_lieu.paid for dong_du_lieu in self.rows)
        self.remaining = sum(dong_du_lieu.remaining for dong_du_lieu in self.rows)
        self.surplus = sum(dong_du_lieu.surplus for dong_du_lieu in self.rows)
        self.pending = sum(dong_du_lieu.pending for dong_du_lieu in self.rows)
        # Người nộp dư không bù cho người còn thiếu, nên tiến độ không vượt quá 100%.
        self.percent = (self.required - self.remaining) * 100 // self.required if self.required else 0

    @property
    def units(self) -> list[str]:
        return list(dict.fromkeys(dong_du_lieu.due.unit for dong_du_lieu in self.rows))

    def filtered(self, *, unit="", state="", query="") -> list[DueRow]:
        can_tim = vn_slug(query)
        return [
            dong_du_lieu for dong_du_lieu in self.rows
            if (not unit or dong_du_lieu.due.unit == unit)
            and (not state or dong_du_lieu.state == state)
            and (not can_tim or can_tim in vn_slug(f"{dong_du_lieu.due.member.public_name} {dong_du_lieu.due.member.full_name}"))
        ]


def _with_payments(dues, contributions) -> list[DueRow]:
    """Ghép khoản phải nộp với các phiếu thu để tính số đã nộp, số đang chờ duyệt và ngày nộp gần nhất.
    Bút toán điều chỉnh được cộng hoặc trừ vào đúng khoản gốc, kể cả khi điều chỉnh nhiều lần nối tiếp.
    """
    ds_dong_du_lieu = {(muc_phai_nop.period_id, muc_phai_nop.member_id): DueRow(muc_phai_nop) for muc_phai_nop in dues}
    dong_theo_khoan = {}
    ds_thanh_toan = contributions.filter(ledger_transaction__isnull=False).values_list(
        "period_id", "member_id", "ledger_transaction_id", "ledger_transaction__status",
        "ledger_transaction__amount", "ledger_transaction__transaction_date")
    for ma_ky, id_thanh_vien, id_phieu, trang_thai, so_tien, ngay_nop in ds_thanh_toan:
        dong_du_lieu = ds_dong_du_lieu.get((ma_ky, id_thanh_vien))
        if dong_du_lieu is None:
            continue
        if trang_thai == TransactionStatus.CONFIRMED:
            dong_du_lieu.paid += so_tien
            dong_du_lieu.last_paid_on = max(filter(None, (dong_du_lieu.last_paid_on, ngay_nop)))
            dong_theo_khoan[id_phieu] = dong_du_lieu
        elif trang_thai == TransactionStatus.PENDING_APPROVAL:
            dong_du_lieu.pending += so_tien
    # Bút toán điều chỉnh có thể nối tiếp nhau, nên đi theo từng lớp cho tới hết.
    while dong_theo_khoan:
        lop_dang_xet = {}
        for thay_doi in FinancialTransaction.objects.filter(
                status=TransactionStatus.CONFIRMED, adjusted_from__in=dong_theo_khoan):
            dong_du_lieu = lop_dang_xet[thay_doi.pk] = dong_theo_khoan[thay_doi.adjusted_from_id]
            dong_du_lieu.paid += thay_doi.signed_amount
        dong_theo_khoan = lop_dang_xet
    return list(ds_dong_du_lieu.values())


def board(period: FundPeriod) -> Board:
    ds_muc_phai_nop = period.dues.select_related("member", "department", "exempted_by")
    return Board(period, _with_payments(ds_muc_phai_nop, MemberContribution.objects.filter(period=period)))


def dues_of(member: User) -> list[DueRow]:
    ds_muc_phai_nop = member.fund_dues.select_related("period", "department").order_by("-period__starts_on", "-period_id")
    return _with_payments(ds_muc_phai_nop, member.member_contributions.filter(period__isnull=False))


def row_of(due: FundDue) -> DueRow:
    return _with_payments([due], MemberContribution.objects.filter(period=due.period_id, member=due.member_id))[0]


def current_period() -> FundPeriod | None:
    return FundPeriod.objects.filter(status=FundPeriodStatus.OPEN).first()


def missing_members(period: FundPeriod) -> int:
    da_biet = set(period.dues.values_list("member_id", flat=True))
    return sum(thanh_vien not in da_biet for thanh_vien in _roster())


def _roster() -> dict[int, dict]:
    """Thành viên chính thức đang sinh hoạt và Ban của họ. Cố vấn không thuộc diện đóng quỹ."""
    ds_dieu_hanh, ds_co_van = set(), set()
    for ma_nguoi_dung, ma in Appointment.objects.filter(
            Q(ends_at__isnull=True) | Q(ends_at__gt=timezone.now()),
            is_active=True, ended_at__isnull=True, scope_type=ScopeType.CLUB).values_list("user_id", "position__code"):
        if ma in EXECUTIVE:
            ds_dieu_hanh.add(ma_nguoi_dung)
        elif ma == PositionCode.ADVISOR:
            ds_co_van.add(ma_nguoi_dung)
    ds_phong_ban = {}
    for ma_nguoi_dung, ma_phong_ban in DepartmentMembership.objects.filter(
            status=DeptMembershipStatus.ACTIVE, department__is_active=True,
    ).order_by("joined_at", "pk").values_list("user_id", "department_id"):
        ds_phong_ban.setdefault(ma_nguoi_dung, []).append(ma_phong_ban)
    danh_sach_lop = {}
    for ma_nguoi_dung, chinh in ClubMembership.objects.filter(
            status=ClubMembershipStatus.ACTIVE).values_list("user_id", "primary_department_id"):
        dang_hoat_dong = ds_phong_ban.get(ma_nguoi_dung, [])
        if ma_nguoi_dung in ds_co_van and ma_nguoi_dung not in ds_dieu_hanh and not dang_hoat_dong:
            continue
        danh_sach_lop[ma_nguoi_dung] = {
            "department_id": chinh if chinh in dang_hoat_dong else next(iter(dang_hoat_dong), None),
            "is_executive": ma_nguoi_dung in ds_dieu_hanh,
        }
    return danh_sach_lop


# --- Ghi ----------------------------------------------------------------------------------------------
def can_collect(actor: User) -> bool:
    """Mở kỳ, cập nhật danh sách, ghi nhận tiền nộp."""
    return not _is_pure_advisor(actor) and PermissionEngine.authorize(actor, "club.finance.create_transaction")


def can_decide(actor: User, member: User | None = None) -> bool:
    """Miễn quỹ và đổi mức quỹ. Không ai tự quyết cho chính mình."""
    return not _is_pure_advisor(actor) and PermissionEngine.authorize(
        actor, "club.finance.approve_transaction", target_user=member)


def _require(allowed: bool, message: str) -> None:
    if not allowed:
        raise PermissionDenied(message)


def _amount(value) -> int:
    try:
        so_tien = int(value)
    except (TypeError, ValueError) as exc:
        raise GovernanceError("Số tiền không hợp lệ.") from exc
    if so_tien <= 0:
        raise GovernanceError("Mức quỹ phải lớn hơn 0đ. Nếu không thu, hãy dùng miễn quỹ kèm lý do.")
    return so_tien


def _lock_open(period_id: int) -> FundPeriod:
    """Khóa dòng kỳ quỹ để ghi nhận tiền, miễn quỹ và chốt kỳ không chen nhau."""
    ky = FundPeriod.objects.select_for_update().get(pk=period_id)
    if not ky.is_open:
        raise GovernanceError(f"Kỳ quỹ {ky.name} đã chốt. Hãy mở lại kỳ trước khi thay đổi.")
    return ky


def _locked(due: FundDue) -> FundDue:
    _lock_open(due.period_id)
    return FundDue.objects.select_related("period", "member", "department").get(pk=due.pk)


@transaction.atomic
def open_period(actor: User, *, name: str, standard_amount, starts_on: date | None = None,
                due_on: date | None = None, note: str = "") -> FundPeriod:
    """Mở kỳ quỹ và lập mức phải nộp cho mọi thành viên chính thức."""
    _require(can_collect(actor), "Bạn không có quyền mở kỳ quỹ.")
    name = " ".join((name or "").split())
    if not name or len(name) > 60:
        raise GovernanceError("Tên kỳ quỹ cần từ 1 đến 60 ký tự.")
    if FundPeriod.objects.filter(name__iexact=name).exists():
        raise GovernanceError(f"Đã có kỳ quỹ tên {name}.")
    starts_on = starts_on or timezone.localdate()
    if due_on and due_on < starts_on:
        raise GovernanceError("Hạn nộp phải sau ngày bắt đầu thu.")
    ky = FundPeriod.objects.create(
        name=name, standard_amount=_amount(standard_amount), starts_on=starts_on, due_on=due_on,
        note=(note or "").strip()[:255], created_by=actor)
    ds_muc_phai_nop = FundDue.objects.bulk_create(
        FundDue(period=ky, member_id=id_thanh_vien, amount=ky.standard_amount, **don_vi)
        for id_thanh_vien, don_vi in _roster().items())
    AuditLog.write(actor, "Mở kỳ quỹ thành viên", ky.name, f"{len(ds_muc_phai_nop)} người · {ky.standard_amount:,}đ/người")
    return ky


@transaction.atomic
def sync_members(actor: User, period: FundPeriod) -> tuple[int, int]:
    """Thêm người mới vào kỳ và cập nhật Ban hiện tại. Không bao giờ xóa ai khỏi kỳ."""
    _require(can_collect(actor), "Bạn không có quyền cập nhật kỳ quỹ.")
    period = _lock_open(period.pk)
    da_biet = {muc_phai_nop.member_id: muc_phai_nop for muc_phai_nop in period.dues.all()}
    da_them, da_chuyen = [], []
    for id_thanh_vien, don_vi in _roster().items():
        muc_phai_nop = da_biet.get(id_thanh_vien)
        if muc_phai_nop is None:
            da_them.append(FundDue(period=period, member_id=id_thanh_vien, amount=period.standard_amount, **don_vi))
        # Người tạm thời chưa có Ban vẫn giữ Ban đã ghi trong kỳ.
        elif any(don_vi.values()) and any(getattr(muc_phai_nop, khoa) != gia_tri for khoa, gia_tri in don_vi.items()):
            for khoa, gia_tri in don_vi.items():
                setattr(muc_phai_nop, khoa, gia_tri)
            da_chuyen.append(muc_phai_nop)
    FundDue.objects.bulk_create(da_them)
    FundDue.objects.bulk_update(da_chuyen, ["department", "is_executive"])
    if da_them or da_chuyen:
        AuditLog.write(actor, "Cập nhật danh sách kỳ quỹ", period.name, f"Thêm {len(da_them)}, đổi Ban {len(da_chuyen)}")
    return len(da_them), len(da_chuyen)


@transaction.atomic
def set_open(actor: User, period: FundPeriod, opened: bool) -> FundPeriod:
    """Chốt kỳ, hoặc mở lại kỳ đã chốt."""
    _require(can_collect(actor), "Bạn không có quyền chốt hoặc mở lại kỳ quỹ.")
    period = FundPeriod.objects.select_for_update().get(pk=period.pk)
    if period.is_open == opened:
        raise GovernanceError(f"Kỳ quỹ {period.name} đang ở trạng thái {period.get_status_display().lower()}.")
    so_phieu_cho_duyet = period.contributions.filter(ledger_transaction__status=TransactionStatus.PENDING_APPROVAL).count()
    if not opened and so_phieu_cho_duyet:
        raise GovernanceError(f"Còn {so_phieu_cho_duyet} phiếu thu của kỳ này chờ duyệt. Hãy duyệt hoặc từ chối trước khi chốt.")
    period.status = FundPeriodStatus.OPEN if opened else FundPeriodStatus.CLOSED
    period.save(update_fields=["status", "updated_at"])
    AuditLog.write(actor, "Mở lại kỳ quỹ" if opened else "Chốt kỳ quỹ", period.name)
    return period


@transaction.atomic
def set_amount(actor: User, due: FundDue, amount, note: str) -> FundDue:
    """Mức riêng cho một người, ví dụ thành viên vào giữa kỳ."""
    _require(can_decide(actor, due.member), "Bạn không có quyền đổi mức quỹ của người này.")
    due = _locked(due)
    if due.is_exempt:
        raise GovernanceError("Thành viên đang được miễn quỹ. Hãy bỏ miễn trước khi đổi mức.")
    note = (note or "").strip()
    if not note:
        raise GovernanceError("Hãy ghi lý do đổi mức quỹ.")
    truoc, due.amount, due.note = due.amount, _amount(amount), note[:255]
    due.save(update_fields=["amount", "note", "updated_at"])
    AuditLog.write(actor, "Đổi mức quỹ thành viên", due.member, f"{due.period} · {truoc:,}đ thành {due.amount:,}đ · {note[:120]}")
    return due


@transaction.atomic
def set_exemption(actor: User, due: FundDue, exempt: bool, reason: str = "") -> FundDue:
    """Miễn quỹ hoặc bỏ miễn. Người đã nộp hoặc có phiếu chờ duyệt thì không miễn được."""
    _require(can_decide(actor, due.member), "Bạn không có quyền miễn quỹ cho người này.")
    due = _locked(due)
    if due.is_exempt == exempt:
        raise GovernanceError("Thành viên đã được miễn quỹ." if exempt else "Thành viên không ở diện miễn quỹ.")
    reason = (reason or "").strip()[:255]
    if exempt:
        if not reason:
            raise GovernanceError("Hãy ghi lý do miễn quỹ.")
        dong_du_lieu = row_of(due)
        if dong_du_lieu.paid or dong_du_lieu.pending:
            raise GovernanceError(
                "Thành viên đã nộp hoặc có phiếu thu chờ duyệt trong kỳ này. "
                "Hãy từ chối phiếu hoặc lập bút toán hoàn lại trước khi miễn.")
    due.is_exempt, due.exempt_reason, due.exempted_by = exempt, reason if exempt else "", actor if exempt else None
    due.save(update_fields=["is_exempt", "exempt_reason", "exempted_by", "updated_at"])
    AuditLog.write(actor, "Miễn quỹ thành viên" if exempt else "Bỏ miễn quỹ thành viên", due.member, f"{due.period} · {reason}")
    return due


@transaction.atomic
def record_payment(actor: User, *, member: User, period: FundPeriod, **payment) -> MemberContribution:
    """Ghi nhận tiền nộp cho một kỳ quỹ. Tiền chỉ được tính sau khi người khác duyệt phiếu thu.

    Ban của người nộp nằm ở `FundDue`, không gắn vào phiếu thu: phiếu có Ban thì cán bộ Ban đó cũng xem được.
    """
    _require(can_collect(actor), "Bạn không có quyền ghi nhận đóng góp quỹ.")
    period = _lock_open(period.pk)
    muc_phai_nop = period.dues.filter(member=member).first()
    if muc_phai_nop is None:
        don_vi = _roster().get(member.pk)
        if don_vi is None:
            raise GovernanceError(f"{member.public_name} không phải thành viên chính thức đang sinh hoạt.")
        muc_phai_nop = FundDue.objects.create(period=period, member=member, amount=period.standard_amount, **don_vi)
    if muc_phai_nop.is_exempt:
        raise GovernanceError(f"{member.public_name} đang được miễn quỹ kỳ {period.name}. Hãy bỏ miễn trước khi ghi nhận tiền.")
    return record_member_contribution(actor, member=member, period=period, period_label=period.name, **payment)


def record_contribution(actor: User, *, member: User, period_label: str, **payment) -> MemberContribution:
    """Khoản có tên trùng kỳ quỹ thì tính vào kỳ đó; tên khác là khoản đóng góp ngoài kỳ."""
    ten = " ".join((period_label or "").split())
    ky = FundPeriod.objects.filter(name__iexact=ten).first() if ten else None
    if ky:
        return record_payment(actor, member=member, period=ky, **payment)
    return record_member_contribution(actor, member=member, period_label=period_label, **payment)


def export_board_csv(actor: User, period: FundPeriod) -> str:
    """Bảng theo dõi ra CSV, cùng thứ tự cột với bảng tính CLB đang dùng."""
    _require(can_export_ledger(actor), "Bạn không có quyền xuất bảng theo dõi quỹ.")
    dau_ra = io.StringIO()
    dau_ra.write("\ufeff")
    bo_ghi = csv.writer(dau_ra)
    bo_ghi.writerow(["STT", "Họ và tên", "Ban / Bộ phận", "Mức quỹ quy định", "Số tiền đã nộp", "Còn thiếu", "Tiến độ (%)",
                     "Trạng thái", "Ngày nộp gần nhất", "Ghi chú", "Miễn quỹ"])
    for so, dong_du_lieu in enumerate(board(period).rows, 1):
        muc_phai_nop = dong_du_lieu.due
        bo_ghi.writerow(safe_csv_row([
            so, muc_phai_nop.member.full_name or muc_phai_nop.member.public_name, muc_phai_nop.unit, muc_phai_nop.amount, dong_du_lieu.paid, dong_du_lieu.remaining,
            "" if dong_du_lieu.percent is None else dong_du_lieu.percent, dong_du_lieu.state_label,
            f"{dong_du_lieu.last_paid_on:%d/%m/%Y}" if dong_du_lieu.last_paid_on else "", muc_phai_nop.exempt_reason or muc_phai_nop.note,
            "Có" if muc_phai_nop.is_exempt else "",
        ]))
    AuditLog.write(actor, "Xuất bảng theo dõi quỹ", period.name)
    return dau_ra.getvalue()
