"""Private, bounded updates for the inbox, popover and open windows."""
from datetime import timedelta

from cryptography.exceptions import InvalidTag
from django.core.exceptions import PermissionDenied
from django.db.models import BigIntegerField, Count, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from organization.api_views import _parse_json_body, api_error, api_ok
from organization.permissions import api_login_required
from programs.services import _is_active_club_actor, _is_pure_advisor

from .api_views import _api_guard
from .crypto import decrypt_message_text, unwrap_dek
from .models import ChatMessage, ConversationMember, ConversationType
from .services import list_decrypted_messages

PAGE = 50


def _number(value):
    return value if type(value) is int and 0 < value < 2**63 else 0


def _summary(actor, rooms):
    peers = {}
    for row in ConversationMember.objects.filter(
        conversation_id__in=rooms, left_at=None
    ).exclude(user=actor).select_related("user"):
        peers.setdefault(row.conversation_id, []).append(row.user)
    last = ChatMessage.objects.in_bulk([m.latest for m in rooms.values() if m.latest])
    result = []
    for key, member in rooms.items():
        conv = member.conversation
        others = peers.get(key, [])
        peer = others[0] if conv.conv_type == ConversationType.DIRECT_1ON1 and others else None
        title = peer.public_name if peer else conv.title or conv.get_conv_type_display()
        preview = ""
        msg = last.get(member.latest)
        if msg and msg.is_recalled:
            preview = "Tin nhắn đã thu hồi"
        elif msg:
            try:
                preview = decrypt_message_text(
                    dek=unwrap_dek(conv.encrypted_dek), iv_nonce=msg.iv_nonce,
                    ciphertext=msg.ciphertext, conversation_id=key, sender_id=msg.sender_id,
                )[:100] or "Tệp đính kèm"
                if msg.sender_id == actor.pk:
                    preview = "Bạn: " + preview
            except (ValueError, InvalidTag):
                preview = "Không đọc được tin nhắn"
        result.append({
            "id": key, "type": conv.conv_type, "title": title,
            "avatar": peer.avatar.url if peer and peer.avatar else "",
            "members": [actor.public_name, *(u.public_name for u in others)],
            "preview": preview, "unread": member.unread, "muted": member.is_muted,
            "time": (msg.created_at if msg else conv.created_at).isoformat(),
        })
    return result


def _page(actor, room, state, now):
    after = _number(state.get("after"))
    before = _number(state.get("before"))
    base = ChatMessage.objects.filter(conversation_id=room.conversation_id)
    older = bool(before or not after)
    if before:
        base = base.filter(id__lt=before)
    elif after:
        base = base.filter(id__gt=after)
    ids = list(base.order_by("-id" if older else "id").values_list("id", flat=True)[:PAGE + 1])
    more = len(ids) > PAGE
    ids = ids[:PAGE]
    cursor = None
    if after and not before:
        try:
            date = parse_datetime(str(state.get("since") or "")[:40])
        except ValueError:
            date = None
        if date and timezone.is_aware(date) and date.year > 1970:
            # Overlap a poll to tolerate mutations in flight when the previous read started.
            changes = ChatMessage.objects.filter(
                conversation_id=room.conversation_id, id__lte=after,
                edited_at__gte=date - timedelta(seconds=3),
            ).order_by("edited_at", "id")
            # Continue a burst of edits without losing updates outside a page.
            resume = _number(state.get("resume"))
            if resume:
                changes = changes.filter(Q(edited_at__gt=date) | Q(edited_at=date, pk__gt=resume))
            edits = list(changes.values_list("pk", "edited_at")[:151])
            if len(edits) > 150:
                cursor, now = edits[149]
            ids += [pk for pk, _ in edits[:150]]
    items = list_decrypted_messages(
        actor, room.conversation, message_ids=ids, mark_read=False
    ) if ids else []
    page = {"items": items, "history": older, "more": more, "resume": cursor, "since": now.isoformat()}
    reply_id = _number(state.get("reply"))
    if reply_id:
        # A draft may point outside this page. Never advance the history cursor for it.
        matches = [item for item in items if item["id"] == reply_id]
        if not matches:
            matches = list_decrypted_messages(
                actor, room.conversation, message_ids=[reply_id], mark_read=False
            )
        page["reply"] = None
        if matches and not matches[0]["is_recalled"]:
            page["reply"] = {key: matches[0][key] for key in ("id", "sender_name", "text")}
    return page


@require_POST
@never_cache
@api_login_required
@_api_guard
def sync(request):
    actor = request.user
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền xem tin nhắn.")
    data = _parse_json_body(request)
    windows = data.get("windows", [])
    if not isinstance(windows, list) or len(windows) > 3 or not all(isinstance(w, dict) for w in windows):
        return api_error("INVALID_WINDOWS", "Danh sách không hợp lệ.", status=400)
    now = timezone.now()
    active = ConversationMember.objects.filter(user=actor, left_at=None)
    opened = {w["id"]: w for w in windows if _number(w.get("id"))}
    if len(opened) != len(windows):
        return api_error("INVALID_ROOM", "Cuộc trò chuyện không hợp lệ.", status=400)
    for key, state in opened.items():
        seen = _number(state.get("seen"))
        if seen and not state.get("before") and active.filter(conversation_id=key).exists() and (
            ChatMessage.objects.filter(conversation_id=key, pk=seen).exists()
        ):
            active.filter(conversation_id=key).filter(
                Q(last_read_message_id=None) | Q(last_read_message_id__lt=seen)
            ).update(last_read_message_id=seen, last_read_at=now)
    # Bound the unread scan to the unread tail of each indexed conversation.
    messages = ChatMessage.objects.filter(conversation_id=OuterRef("conversation_id"))
    unseen = messages.filter(pk__gt=Coalesce(
        OuterRef("last_read_message_id"), 0, output_field=BigIntegerField()
    )).exclude(sender=actor).order_by().values("conversation_id").annotate(total=Count("pk"))
    rows = active.annotate(
        latest=Subquery(messages.order_by("-pk").values("pk")[:1]),
        unread=Coalesce(Subquery(unseen.values("total")[:1]), 0),
    )
    if not data.get("list") and not opened:
        return api_ok({"counts": dict(rows.values_list("conversation_id", "unread"))})
    rooms = {m.conversation_id: m for m in rows.select_related("conversation").order_by(
        "-conversation__last_message_at", "-conversation__created_at"
    )}
    result = {"counts": {key: m.unread for key, m in rooms.items()}, "windows": {}}
    for key, state in opened.items():
        try:
            if key not in rooms:
                raise PermissionDenied
            result["windows"][key] = _page(actor, rooms[key], state, now)
        except PermissionDenied:
            # Membership can also change between the summary query and decryption.
            rooms.pop(key, None)
            result["counts"].pop(key, None)
            result["windows"][key] = {"code": "ROOM_CLOSED"}
        except (ValueError, InvalidTag):
            result["windows"][key] = {
                "code": "DECRYPT_FAILED", "error": "Không giải mã được tin nhắn. Hãy báo quản trị viên."
            }
    if opened and rooms.keys().isdisjoint(opened):
        return api_error("ROOM_CLOSED", "Cuộc trò chuyện không còn khả dụng.", status=403)
    if data.get("list"):
        result.update(rooms=_summary(actor, rooms), readonly=_is_pure_advisor(actor))
    return api_ok(result)
