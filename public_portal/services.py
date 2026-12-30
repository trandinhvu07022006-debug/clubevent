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
    media = Department.objects.filter(code="MEDIA_EVENT", is_active=True).first()
    return bool(media) and PermissionEngine.authorize(
        user, "dept.event.manage_internal", department=media, _preloaded=preloaded)


@transaction.atomic
def receive(form, ip_hash) -> ContactSubmission:
    message = form.save(commit=False)
    message.ip_hash = ip_hash
    message.save()
    for user in in_office():
        if can_answer(user):
            notify_on_commit(user, NotificationKind.ANNOUNCEMENT, f"Tin liên hệ mới từ {message.full_name}"[:120],
                             f"{message.get_topic_display()}: {message.message}", url="/lien-he/hop-thu/")
    return message


def resolve(actor, message: ContactSubmission) -> None:
    if not can_answer(actor):
        raise PermissionDenied("Bạn không phụ trách trả lời liên hệ.")
    if ContactSubmission.objects.filter(pk=message.pk).exclude(status=ContactStatus.RESOLVED).update(
            status=ContactStatus.RESOLVED):
        AuditLog.write(actor, "Đã trả lời liên hệ", message.full_name, message.get_topic_display())
