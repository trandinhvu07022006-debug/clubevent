"""Yêu cầu chuyển Ban: thành viên gửi, Ban cũ bàn giao, Ban mới tiếp nhận, Ban Chủ nhiệm duyệt.

Chỉ bước duyệt cuối mới đổi tư cách sinh hoạt, và đổi bằng chính các service nhân sự hiện có để
quyền, tài liệu, nhóm chat và chức vụ cũ được thu hồi theo một cách duy nhất.
"""
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog
from notifications.models import NotificationKind
from notifications.services import notify_on_commit

from .models import (
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DepartmentTransferRequest,
    DeptMembershipStatus,
    TransferStatus,
)
from .permissions import PermissionEngine
from .services import (
    GovernanceError,
    add_member_to_department,
    set_primary_department,
    transfer_member_department,
)

APPROVE = "club.member.transfer_dept"
MANAGE = "dept.member.manage"
OPEN = (TransferStatus.SUBMITTED, TransferStatus.RELEASED, TransferStatus.ACCEPTED)
NEXT = {
    TransferStatus.SUBMITTED: TransferStatus.RELEASED,
    TransferStatus.RELEASED: TransferStatus.ACCEPTED,
    TransferStatus.ACCEPTED: TransferStatus.APPROVED,
}
STEP_LABELS = {
    TransferStatus.SUBMITTED: "Xác nhận đã bàn giao",
    TransferStatus.RELEASED: "Tiếp nhận vào Ban",
    TransferStatus.ACCEPTED: "Duyệt chuyển Ban",
}


def can_act(user, request, *, _preloaded=None) -> bool:
    """Người có quyền ở bước hiện tại. Không ai tự xử lý yêu cầu của mình."""
    if request.status not in OPEN or request.member_id == user.pk:
        return False
    if PermissionEngine.authorize(user, APPROVE, target_user=request.member, _preloaded=_preloaded):
        return True
    department = {TransferStatus.SUBMITTED: request.from_department,
                  TransferStatus.RELEASED: request.to_department}.get(request.status)
    return department is not None and PermissionEngine.authorize(
        user, MANAGE, department=department, _preloaded=_preloaded)


def _open_requests():
    return DepartmentTransferRequest.objects.filter(status__in=OPEN).select_related(
        "member", "from_department", "to_department").order_by("created_at")


def waiting_for(user, *, _preloaded=None) -> list[DepartmentTransferRequest]:
    return [t for t in _open_requests() if can_act(user, t, _preloaded=_preloaded)]


def handover(request) -> dict:
    """Những thứ Ban cũ cần nhận lại, đọc từ dữ liệu hiện hành."""
    from operations.worklist import my_work

    legacy = getattr(request.from_department, "legacy_department", None)
    names = {request.from_department.name, legacy.name if legacy else ""} - {""}
    tasks = [i for i in my_work(request.member) if i.department_name in names]
    positions = Appointment.objects.filter(
        user=request.member, department=request.from_department, is_active=True, ended_at__isnull=True,
    ).select_related("position")
    return {"tasks": tasks, "positions": list(positions)}


def _notify_reviewers(request):
    from accounts.models import User

    url = reverse("organization:transfer_requests")
    now = timezone.now()
    leaders = User.objects.filter(
        pk__in=Appointment.objects.filter(is_active=True, ended_at__isnull=True, started_at__lte=now).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gt=now)).values("user_id"), is_locked=False)
    for user in leaders:
        if can_act(user, request):
            notify_on_commit(user, NotificationKind.GOVERNANCE, "Yêu cầu chuyển Ban cần xử lý",
                             f"{request.member.public_name}: {request.from_department.name} sang "
                             f"{request.to_department.name}. {request.get_status_display()}.", url=url)


@transaction.atomic
def request_transfer(member, to_department, *, reason: str, keep_old: bool = False) -> DepartmentTransferRequest:
    reason = (reason or "").strip()
    if len(reason) < 10:
        raise GovernanceError("Hãy ghi lý do chuyển Ban, ít nhất 10 ký tự.")
    # Khoá hồ sơ thành viên để hai lần bấm cùng lúc không tạo hai yêu cầu.
    membership = ClubMembership.objects.select_for_update().select_related("primary_department").filter(user=member).first()
    if membership is None or membership.status != ClubMembershipStatus.ACTIVE:
        raise GovernanceError("Chỉ thành viên đang sinh hoạt mới gửi được yêu cầu chuyển Ban.")
    source = membership.primary_department
    if source is None or not DepartmentMembership.objects.filter(
            user=member, department=source, status=DeptMembershipStatus.ACTIVE).exists():
        raise GovernanceError("Bạn chưa có Ban chính. Hãy liên hệ Ban Chủ nhiệm.")
    if not to_department.is_active or to_department.pk == source.pk:
        raise GovernanceError("Hãy chọn một Ban khác Ban chính hiện tại.")
    if DepartmentTransferRequest.objects.filter(member=member, status__in=OPEN).exists():
        raise GovernanceError("Bạn đang có một yêu cầu chuyển Ban chưa xử lý xong.")
    request = DepartmentTransferRequest.objects.create(
        member=member, from_department=source, to_department=to_department, keep_old=keep_old, reason=reason[:500])
    AuditLog.write(member, "Gửi yêu cầu chuyển Ban", member.public_name, f"{source.name} -> {to_department.name}")
    _notify_reviewers(request)
    return request


@transaction.atomic
def withdraw_transfer(member, request) -> DepartmentTransferRequest:
    request = DepartmentTransferRequest.objects.select_for_update().get(pk=request.pk)
    if request.member_id != member.pk or request.status not in OPEN:
        raise GovernanceError("Không rút được yêu cầu này.")
    request.status, request.decided_at = TransferStatus.WITHDRAWN, timezone.now()
    request.save(update_fields=["status", "decided_at", "updated_at"])
    AuditLog.write(member, "Rút yêu cầu chuyển Ban", member.public_name, "")
    return request


@transaction.atomic
def advance_transfer(actor, request, *, expected: str, approve: bool, note: str = "") -> DepartmentTransferRequest:
    """`expected` là trạng thái người xử lý nhìn thấy; trạng thái đã đổi thì từ chối thay vì duyệt nhầm bước."""
    request = DepartmentTransferRequest.objects.select_for_update().select_related(
        "member", "from_department", "to_department").get(pk=request.pk)
    if request.status not in OPEN or request.status != expected:
        raise GovernanceError("Yêu cầu này đã được người khác xử lý. Hãy tải lại trang.")
    if not can_act(actor, request):
        raise PermissionDenied("Bạn không có quyền xử lý bước này.")
    note, now = (note or "").strip()[:255], timezone.now()
    if not approve and not note:
        raise GovernanceError("Hãy ghi lý do từ chối.")
    prefix = {TransferStatus.SUBMITTED: "released", TransferStatus.RELEASED: "accepted"}.get(request.status, "decided")
    if approve:
        request.status = NEXT[request.status]
    else:
        request.status, prefix = TransferStatus.REJECTED, "decided"
    setattr(request, f"{prefix}_by", actor)
    setattr(request, f"{prefix}_at", now)
    setattr(request, f"{prefix}_note", note)
    request.save()
    if request.status == TransferStatus.APPROVED:
        _apply(actor, request)
    AuditLog.write(actor, f"Chuyển Ban: {request.get_status_display()}", request.member.public_name,
                   f"{request.from_department.name} -> {request.to_department.name}")
    if request.status in OPEN:
        _notify_reviewers(request)
    notify_on_commit(request.member, NotificationKind.GOVERNANCE, "Yêu cầu chuyển Ban",
                     f"{request.get_status_display()}.{' ' + note if note else ''}",
                     url=reverse("organization:workspace_home") + "#chuyen-ban")
    return request


def _apply(actor, request):
    member, source, target = request.member, request.from_department, request.to_department
    if not PermissionEngine.authorize(actor, APPROVE, target_user=member):
        raise PermissionDenied("Chỉ Ban Chủ nhiệm phụ trách nhân sự được duyệt chuyển Ban.")
    if request.keep_old:
        add_member_to_department(actor, member, target, note=f"Giữ {source.name} là Ban kiêm nhiệm")
        set_primary_department(actor, member, target)
    else:
        transfer_member_department(actor, member, source, target, note=request.reason[:120])


def destinations(member) -> list[Department]:
    membership = member.club_membership_record
    return list(Department.objects.filter(is_active=True, is_demo=False).exclude(
        pk=membership.primary_department_id if membership else None))
