"""Tin liên hệ từ khách: lưu lại, báo cho người phụ trách và ghi nhận đã trả lời."""
from django.core.exceptions import PermissionDenied
from django.db import transaction

from accounts.models import AuditLog
from notifications.models import NotificationKind
from notifications.services import notify_on_commit
from organization.models import Department
from organization.permissions import PermissionEngine
from organization.services import in_office

from .models import ContactStatus, ContactSubmission


def can_answer(user, preloaded=None) -> bool:
    """Ban Chủ nhiệm phụ trách truyền thông và người phụ trách Ban Truyền thông sự kiện."""
    if PermissionEngine.authorize(user, "club.media.approve_public", _preloaded=preloaded):
        return True
    ban_truyen_thong = Department.objects.filter(code="MEDIA_EVENT", is_active=True).first()
    return bool(ban_truyen_thong) and PermissionEngine.authorize(
        user, "dept.event.manage_internal", department=ban_truyen_thong, _preloaded=preloaded)


@transaction.atomic
def receive(form, ip_hash) -> ContactSubmission:
    tin_nhan = form.save(commit=False)
    tin_nhan.ip_hash = ip_hash
    tin_nhan.save()
    for nguoi_dung in in_office():
        if can_answer(nguoi_dung):
            notify_on_commit(nguoi_dung, NotificationKind.ANNOUNCEMENT, f"Tin liên hệ mới từ {tin_nhan.full_name}"[:120],
                             f"{tin_nhan.get_topic_display()}: {tin_nhan.message}", url="/lien-he/hop-thu/")
    return tin_nhan


def resolve(actor, message: ContactSubmission) -> None:
    if not can_answer(actor):
        raise PermissionDenied("Bạn không phụ trách trả lời liên hệ.")
    if ContactSubmission.objects.filter(pk=message.pk).exclude(status=ContactStatus.RESOLVED).update(
            status=ContactStatus.RESOLVED):
        AuditLog.write(actor, "Đã trả lời liên hệ", message.full_name, message.get_topic_display())
