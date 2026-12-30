"""Cập nhật tin nhắn riêng tư, có giới hạn, cho hộp thư, khung nổi và cửa sổ đang mở."""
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
    """Tóm tắt từng hội thoại cho danh sách bên trái: tên, thành viên, câu xem trước đã giải mã và số tin chưa đọc.
    Tin không giải mã được chỉ hiện lời báo, không làm hỏng cả danh sách.
    """
    ds_ban_tro_chuyen = {}
    for dong_du_lieu in ConversationMember.objects.filter(
        conversation_id__in=rooms, left_at=None
    ).exclude(user=actor).select_related("user"):
        ds_ban_tro_chuyen.setdefault(dong_du_lieu.conversation_id, []).append(dong_du_lieu.user)
    cuoi_cung = ChatMessage.objects.in_bulk([m.latest for m in rooms.values() if m.latest])
    ket_qua = []
    for khoa, thanh_vien in rooms.items():
        hoi_thoai = thanh_vien.conversation
        nguoi_khac = ds_ban_tro_chuyen.get(khoa, [])
        ban_tro_chuyen = nguoi_khac[0] if hoi_thoai.conv_type == ConversationType.DIRECT_1ON1 and nguoi_khac else None
        tieu_de = ban_tro_chuyen.public_name if ban_tro_chuyen else hoi_thoai.title or hoi_thoai.get_conv_type_display()
        xem_truoc = ""
        tin = cuoi_cung.get(thanh_vien.latest)
        if tin and tin.is_recalled:
            xem_truoc = "Tin nhắn đã thu hồi"
        elif tin:
            try:
                xem_truoc = decrypt_message_text(
                    dek=unwrap_dek(hoi_thoai.encrypted_dek), iv_nonce=tin.iv_nonce,
                    ciphertext=tin.ciphertext, conversation_id=khoa, sender_id=tin.sender_id,
                )[:100] or "Tệp đính kèm"
                if tin.sender_id == actor.pk:
                    xem_truoc = "Bạn: " + xem_truoc
            except (ValueError, InvalidTag):
                xem_truoc = "Không đọc được tin nhắn"
        ket_qua.append({
            "id": khoa, "type": hoi_thoai.conv_type, "title": tieu_de,
            "avatar": ban_tro_chuyen.avatar.url if ban_tro_chuyen and ban_tro_chuyen.avatar else "",
            "members": [actor.public_name, *(u.public_name for u in nguoi_khac)],
            "preview": xem_truoc, "unread": thanh_vien.unread, "muted": thanh_vien.is_muted,
            "time": (tin.created_at if tin else hoi_thoai.created_at).isoformat(),
        })
    return ket_qua


def _page(actor, room, state, now):
    """Lấy một trang tin cho một cửa sổ chat: tin mới hơn, tin cũ hơn và các tin vừa bị sửa hoặc thu hồi.
    Mỗi lần chỉ trả tối đa một trang; phần còn lại được đánh dấu để lần hỏi sau lấy tiếp.
    """
    sau = _number(state.get("after"))
    truoc = _number(state.get("before"))
    goc = ChatMessage.objects.filter(conversation_id=room.conversation_id)
    cu_hon = bool(truoc or not sau)
    if truoc:
        goc = goc.filter(id__lt=truoc)
    elif sau:
        goc = goc.filter(id__gt=sau)
    ds_id = list(goc.order_by("-id" if cu_hon else "id").values_list("id", flat=True)[:PAGE + 1])
    con_nua = len(ds_id) > PAGE
    ds_id = ds_id[:PAGE]
    cursor = None
    if sau and not truoc:
        try:
            ngay_thang = parse_datetime(str(state.get("since") or "")[:40])
        except ValueError:
            ngay_thang = None
        if ngay_thang and timezone.is_aware(ngay_thang) and ngay_thang.year > 1970:
            # Lấy chồng lên lần hỏi trước để không sót thay đổi đang ghi dở lúc đó.
            cac_thay_doi = ChatMessage.objects.filter(
                conversation_id=room.conversation_id, id__lte=sau,
                edited_at__gte=ngay_thang - timedelta(seconds=3),
            ).order_by("edited_at", "id")
            # Chuỗi sửa liên tiếp được lấy tiếp mà không mất thay đổi nằm ngoài trang.
            tiep_tuc_tu = _number(state.get("resume"))
            if tiep_tuc_tu:
                cac_thay_doi = cac_thay_doi.filter(Q(edited_at__gt=ngay_thang) | Q(edited_at=ngay_thang, pk__gt=tiep_tuc_tu))
            ds_chinh_sua = list(cac_thay_doi.values_list("pk", "edited_at")[:151])
            if len(ds_chinh_sua) > 150:
                cursor, now = ds_chinh_sua[149]
            ds_id += [pk for pk, _ in ds_chinh_sua[:150]]
    ds_muc = list_decrypted_messages(
        actor, room.conversation, message_ids=ds_id, mark_read=False
    ) if ds_id else []
    trang = {"items": ds_muc, "history": cu_hon, "more": con_nua, "resume": cursor, "since": now.isoformat()}
    ma_tra_loi = _number(state.get("reply"))
    if ma_tra_loi:
        # Bản nháp có thể trỏ ra ngoài trang này, nên không bao giờ dùng nó để đẩy mốc lịch sử.
        ds_khop = [muc for muc in ds_muc if muc["id"] == ma_tra_loi]
        if not ds_khop:
            ds_khop = list_decrypted_messages(
                actor, room.conversation, message_ids=[ma_tra_loi], mark_read=False
            )
        trang["reply"] = None
        if ds_khop and not ds_khop[0]["is_recalled"]:
            trang["reply"] = {khoa: ds_khop[0][khoa] for khoa in ("id", "sender_name", "text")}
    return trang


@require_POST
@never_cache
@api_login_required
@_api_guard
def sync(request):
    """Một lần hỏi duy nhất cập nhật cả danh sách hội thoại lẫn tối đa ba cửa sổ chat đang mở.
    Đánh dấu đã đọc trước rồi mới đếm tin chưa đọc; phòng không còn quyền thì trả ROOM_CLOSED cho riêng phòng đó.
    """
    nguoi_thuc_hien = request.user
    if not _is_active_club_actor(nguoi_thuc_hien):
        raise PermissionDenied("Bạn không có quyền xem tin nhắn.")
    du_lieu = _parse_json_body(request)
    ds_khung_thoi_gian = du_lieu.get("windows", [])
    if not isinstance(ds_khung_thoi_gian, list) or len(ds_khung_thoi_gian) > 3 or not all(isinstance(w, dict) for w in ds_khung_thoi_gian):
        return api_error("INVALID_WINDOWS", "Danh sách không hợp lệ.", status=400)
    bay_gio = timezone.now()
    dang_hoat_dong = ConversationMember.objects.filter(user=nguoi_thuc_hien, left_at=None)
    da_mo = {w["id"]: w for w in ds_khung_thoi_gian if _number(w.get("id"))}
    if len(da_mo) != len(ds_khung_thoi_gian):
        return api_error("INVALID_ROOM", "Cuộc trò chuyện không hợp lệ.", status=400)
    for khoa, tinh_trang in da_mo.items():
        da_gap = _number(tinh_trang.get("seen"))
        if da_gap and not tinh_trang.get("before") and dang_hoat_dong.filter(conversation_id=khoa).exists() and (
            ChatMessage.objects.filter(conversation_id=khoa, pk=da_gap).exists()
        ):
            dang_hoat_dong.filter(conversation_id=khoa).filter(
                Q(last_read_message_id=None) | Q(last_read_message_id__lt=da_gap)
            ).update(last_read_message_id=da_gap, last_read_at=bay_gio)
    # Chỉ quét phần đuôi chưa đọc của từng hội thoại đã đánh chỉ mục.
    messages = ChatMessage.objects.filter(conversation_id=OuterRef("conversation_id"))
    chua_gap = messages.filter(pk__gt=Coalesce(
        OuterRef("last_read_message_id"), 0, output_field=BigIntegerField()
    )).exclude(sender=nguoi_thuc_hien).order_by().values("conversation_id").annotate(total=Count("pk"))
    ds_dong_du_lieu = dang_hoat_dong.annotate(
        latest=Subquery(messages.order_by("-pk").values("pk")[:1]),
        unread=Coalesce(Subquery(chua_gap.values("total")[:1]), 0),
    )
    if not du_lieu.get("list") and not da_mo:
        return api_ok({"counts": dict(ds_dong_du_lieu.values_list("conversation_id", "unread"))})
    ds_phong = {m.conversation_id: m for m in ds_dong_du_lieu.select_related("conversation").order_by(
        "-conversation__last_message_at", "-conversation__created_at"
    )}
    ket_qua = {"counts": {khoa: m.unread for khoa, m in ds_phong.items()}, "windows": {}}
    for khoa, tinh_trang in da_mo.items():
        try:
            if khoa not in ds_phong:
                raise PermissionDenied
            ket_qua["windows"][khoa] = _page(nguoi_thuc_hien, ds_phong[khoa], tinh_trang, bay_gio)
        except PermissionDenied:
            # Tư cách tham gia cũng có thể đổi giữa lúc đọc tóm tắt và lúc giải mã.
            ds_phong.pop(khoa, None)
            ket_qua["counts"].pop(khoa, None)
            ket_qua["windows"][khoa] = {"code": "ROOM_CLOSED"}
        except (ValueError, InvalidTag):
            ket_qua["windows"][khoa] = {
                "code": "DECRYPT_FAILED", "error": "Không giải mã được tin nhắn. Hãy báo quản trị viên."
            }
    if da_mo and ds_phong.keys().isdisjoint(da_mo):
        return api_error("ROOM_CLOSED", "Cuộc trò chuyện không còn khả dụng.", status=403)
    if du_lieu.get("list"):
        ket_qua.update(rooms=_summary(nguoi_thuc_hien, ds_phong), readonly=_is_pure_advisor(nguoi_thuc_hien))
    return api_ok(ket_qua)
