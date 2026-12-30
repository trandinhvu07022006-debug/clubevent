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
        self.counts = Counter(row.state for row in self.rows)
        self.members = len(self.rows)
        self.paying = self.members - self.counts[EXEMPT]
        self.required = sum(row.required for row in self.rows)
        self.collected = sum(row.paid for row in self.rows)
        self.remaining = sum(row.remaining for row in self.rows)
        self.surplus = sum(row.surplus for row in self.rows)
        self.pending = sum(row.pending for row in self.rows)
        # Người nộp dư không bù cho người còn thiếu, nên tiến độ không vượt quá 100%.
        self.percent = (self.required - self.remaining) * 100 // self.required if self.required else 0

    @property
    def units(self) -> list[str]:
        return list(dict.fromkeys(row.due.unit for row in self.rows))

    def filtered(self, *, unit="", state="", query="") -> list[DueRow]:
        wanted = vn_slug(query)
        return [
            row for row in self.rows
            if (not unit or row.due.unit == unit)
            and (not state or row.state == state)
            and (not wanted or wanted in vn_slug(f"{row.due.member.public_name} {row.due.member.full_name}"))
        ]


def _with_payments(dues, contributions) -> list[DueRow]:
    rows = {(due.period_id, due.member_id): DueRow(due) for due in dues}
    owner = {}
    payments = contributions.filter(ledger_transaction__isnull=False).values_list(
        "period_id", "member_id", "ledger_transaction_id", "ledger_transaction__status",
        "ledger_transaction__amount", "ledger_transaction__transaction_date")
    for period_id, member_id, tx_id, status, amount, paid_on in payments:
        row = rows.get((period_id, member_id))
        if row is None:
            continue
        if status == TransactionStatus.CONFIRMED:
            row.paid += amount
            row.last_paid_on = max(filter(None, (row.last_paid_on, paid_on)))
            owner[tx_id] = row
        elif status == TransactionStatus.PENDING_APPROVAL:
            row.pending += amount
    # Bút toán điều chỉnh có thể nối tiếp nhau, nên đi theo từng lớp cho tới hết.
    while owner:
        layer = {}
        for change in FinancialTransaction.objects.filter(
                status=TransactionStatus.CONFIRMED, adjusted_from__in=owner):
            row = layer[change.pk] = owner[change.adjusted_from_id]
            row.paid += change.signed_amount
        owner = layer
    return list(rows.values())


def board(period: FundPeriod) -> Board:
    dues = period.dues.select_related("member", "department", "exempted_by")
    return Board(period, _with_payments(dues, MemberContribution.objects.filter(period=period)))


def dues_of(member: User) -> list[DueRow]:
    dues = member.fund_dues.select_related("period", "department").order_by("-period__starts_on", "-period_id")
    return _with_payments(dues, member.member_contributions.filter(period__isnull=False))


def row_of(due: FundDue) -> DueRow:
    return _with_payments([due], MemberContribution.objects.filter(period=due.period_id, member=due.member_id))[0]


def current_period() -> FundPeriod | None:
    return FundPeriod.objects.filter(status=FundPeriodStatus.OPEN).first()


def missing_members(period: FundPeriod) -> int:
    known = set(period.dues.values_list("member_id", flat=True))
    return sum(member not in known for member in _roster())


def _roster() -> dict[int, dict]:
    """Thành viên chính thức đang sinh hoạt và Ban của họ. Cố vấn không thuộc diện đóng quỹ."""
    executives, advisors = set(), set()
    for user_id, code in Appointment.objects.filter(
            Q(ends_at__isnull=True) | Q(ends_at__gt=timezone.now()),
            is_active=True, ended_at__isnull=True, scope_type=ScopeType.CLUB).values_list("user_id", "position__code"):
        if code in EXECUTIVE:
            executives.add(user_id)
        elif code == PositionCode.ADVISOR:
            advisors.add(user_id)
    departments = {}
    for user_id, department_id in DepartmentMembership.objects.filter(
            status=DeptMembershipStatus.ACTIVE, department__is_active=True,
    ).order_by("joined_at", "pk").values_list("user_id", "department_id"):
        departments.setdefault(user_id, []).append(department_id)
    roster = {}
    for user_id, primary in ClubMembership.objects.filter(
            status=ClubMembershipStatus.ACTIVE).values_list("user_id", "primary_department_id"):
        active = departments.get(user_id, [])
        if user_id in advisors and user_id not in executives and not active:
            continue
        roster[user_id] = {
            "department_id": primary if primary in active else next(iter(active), None),
            "is_executive": user_id in executives,
        }
    return roster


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
        amount = int(value)
    except (TypeError, ValueError) as exc:
        raise GovernanceError("Số tiền không hợp lệ.") from exc
    if amount <= 0:
        raise GovernanceError("Mức quỹ phải lớn hơn 0đ. Nếu không thu, hãy dùng miễn quỹ kèm lý do.")
    return amount


def _lock_open(period_id: int) -> FundPeriod:
    """Khóa dòng kỳ quỹ để ghi nhận tiền, miễn quỹ và chốt kỳ không chen nhau."""
    period = FundPeriod.objects.select_for_update().get(pk=period_id)
    if not period.is_open:
        raise GovernanceError(f"Kỳ quỹ {period.name} đã chốt. Hãy mở lại kỳ trước khi thay đổi.")
    return period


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
    period = FundPeriod.objects.create(
        name=name, standard_amount=_amount(standard_amount), starts_on=starts_on, due_on=due_on,
        note=(note or "").strip()[:255], created_by=actor)
    dues = FundDue.objects.bulk_create(
        FundDue(period=period, member_id=member_id, amount=period.standard_amount, **unit)
        for member_id, unit in _roster().items())
    AuditLog.write(actor, "Mở kỳ quỹ thành viên", period.name, f"{len(dues)} người · {period.standard_amount:,}đ/người")
    return period


@transaction.atomic
def sync_members(actor: User, period: FundPeriod) -> tuple[int, int]:
    """Thêm người mới vào kỳ và cập nhật Ban hiện tại. Không bao giờ xóa ai khỏi kỳ."""
    _require(can_collect(actor), "Bạn không có quyền cập nhật kỳ quỹ.")
    period = _lock_open(period.pk)
    known = {due.member_id: due for due in period.dues.all()}
    added, moved = [], []
    for member_id, unit in _roster().items():
        due = known.get(member_id)
        if due is None:
            added.append(FundDue(period=period, member_id=member_id, amount=period.standard_amount, **unit))
        # Người tạm thời chưa có Ban vẫn giữ Ban đã ghi trong kỳ.
        elif any(unit.values()) and any(getattr(due, key) != value for key, value in unit.items()):
            for key, value in unit.items():
                setattr(due, key, value)
            moved.append(due)
    FundDue.objects.bulk_create(added)
    FundDue.objects.bulk_update(moved, ["department", "is_executive"])
    if added or moved:
        AuditLog.write(actor, "Cập nhật danh sách kỳ quỹ", period.name, f"Thêm {len(added)}, đổi Ban {len(moved)}")
    return len(added), len(moved)


@transaction.atomic
def set_open(actor: User, period: FundPeriod, opened: bool) -> FundPeriod:
    """Chốt kỳ, hoặc mở lại kỳ đã chốt."""
    _require(can_collect(actor), "Bạn không có quyền chốt hoặc mở lại kỳ quỹ.")
    period = FundPeriod.objects.select_for_update().get(pk=period.pk)
    if period.is_open == opened:
        raise GovernanceError(f"Kỳ quỹ {period.name} đang ở trạng thái {period.get_status_display().lower()}.")
    waiting = period.contributions.filter(ledger_transaction__status=TransactionStatus.PENDING_APPROVAL).count()
    if not opened and waiting:
        raise GovernanceError(f"Còn {waiting} phiếu thu của kỳ này chờ duyệt. Hãy duyệt hoặc từ chối trước khi chốt.")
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
    before, due.amount, due.note = due.amount, _amount(amount), note[:255]
    due.save(update_fields=["amount", "note", "updated_at"])
    AuditLog.write(actor, "Đổi mức quỹ thành viên", due.member, f"{due.period} · {before:,}đ thành {due.amount:,}đ · {note[:120]}")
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
        row = row_of(due)
        if row.paid or row.pending:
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
    due = period.dues.filter(member=member).first()
    if due is None:
        unit = _roster().get(member.pk)
        if unit is None:
            raise GovernanceError(f"{member.public_name} không phải thành viên chính thức đang sinh hoạt.")
        due = FundDue.objects.create(period=period, member=member, amount=period.standard_amount, **unit)
    if due.is_exempt:
        raise GovernanceError(f"{member.public_name} đang được miễn quỹ kỳ {period.name}. Hãy bỏ miễn trước khi ghi nhận tiền.")
    return record_member_contribution(actor, member=member, period=period, period_label=period.name, **payment)


def record_contribution(actor: User, *, member: User, period_label: str, **payment) -> MemberContribution:
    """Khoản có tên trùng kỳ quỹ thì tính vào kỳ đó; tên khác là khoản đóng góp ngoài kỳ."""
    name = " ".join((period_label or "").split())
    period = FundPeriod.objects.filter(name__iexact=name).first() if name else None
    if period:
        return record_payment(actor, member=member, period=period, **payment)
    return record_member_contribution(actor, member=member, period_label=period_label, **payment)


def export_board_csv(actor: User, period: FundPeriod) -> str:
    """Bảng theo dõi ra CSV, cùng thứ tự cột với bảng tính CLB đang dùng."""
    _require(can_export_ledger(actor), "Bạn không có quyền xuất bảng theo dõi quỹ.")
    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(["STT", "Họ và tên", "Ban / Bộ phận", "Mức quỹ quy định", "Số tiền đã nộp", "Còn thiếu", "Tiến độ (%)",
                     "Trạng thái", "Ngày nộp gần nhất", "Ghi chú", "Miễn quỹ"])
    for number, row in enumerate(board(period).rows, 1):
        due = row.due
        writer.writerow(safe_csv_row([
            number, due.member.full_name or due.member.public_name, due.unit, due.amount, row.paid, row.remaining,
            "" if row.percent is None else row.percent, row.state_label,
            f"{row.last_paid_on:%d/%m/%Y}" if row.last_paid_on else "", due.exempt_reason or due.note,
            "Có" if due.is_exempt else "",
        ]))
    AuditLog.write(actor, "Xuất bảng theo dõi quỹ", period.name)
    return output.getvalue()
