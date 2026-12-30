"""
REST API `/api/v1/` — Phase 4 Internal Social, Encrypted Messaging & Music Playlists:
- Mạng xã hội Nội bộ (`/api/v1/social/posts/`, `react`, `comments`, `report`, `moderate`, `moderation/queue`, `attachments/download`).
- Nhắn tin Nội bộ Mã hóa AES-256-GCM (`/api/v1/messages/conversations/`, `messages`, `leave`, `recall`, `react`, `report`, `abuse-reports`).
- Playlist & Tặng nhạc (`/api/v1/music/playlists/`, `recipients/search/` [`BE-05`, `SEC-04`, `SEC-06`], `shares/`).
"""
from __future__ import annotations

from functools import wraps
from uuid import UUID
from django.views.decorators.cache import never_cache
import os

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import User
from operations.models import ClubEventProfile, ClubTask
from organization.api_views import _parse_json_body, api_error, api_ok
from organization.models import Department
from organization.permissions import PermissionEngine, api_login_required
from organization.services import GovernanceError
from programs.services import _is_active_club_actor, _is_pure_advisor

from .models import (
    AbuseReportStatus,
    ChatAttachment,
    ChatMessage,
    ChatReactionEmoji,
    Conversation,
    ConversationMember,
    MessageAbuseReport,
    MusicPlaylist,
    MusicShare,
    PlaylistItem,
    PlaylistVisibility,
    SocialModerationAction,
    SocialPost,
    SocialPostAttachment,
    SocialPostVisibility,
    SocialReactionType,
    SocialReport,
)
from .services import (
    add_social_comment,
    add_track_to_playlist,
    can_access_conversation,
    can_view_playlist,
    can_view_post,
    create_custom_conversation,
    create_playlist,
    create_social_post,
    ensure_club_conversation,
    ensure_department_conversation,
    ensure_event_conversation,
    ensure_task_conversation,
    get_moderation_queue,
    get_or_create_direct_conversation,
    leave_conversation,
    list_abuse_reports_for_reviewer,
    list_conversations_for_user,
    list_decrypted_messages,
    list_visible_posts,
    moderate_social_post,
    recall_chat_message,
    remove_track_from_playlist,
    report_message_abuse,
    report_social_post,
    review_message_abuse_report,
    save_shared_track_to_playlist,
    search_recipients_for_share,
    send_chat_message,
    send_music_share,
    serialize_post_for_viewer,
    soft_delete_social_post,
    toggle_chat_reaction,
    toggle_social_reaction,
    update_playlist,
)


def _api_guard(view_func):
    """Bọc API mạng xã hội: đổi lỗi thành JSON có mã lỗi.
    Trang đang mở của tài khoản cũ mà trình duyệt đã đăng nhập tài khoản khác thì bị từ chối, để không thao tác nhầm người.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.headers.get("X-KMG-Actor", str(request.user.pk)) != str(request.user.pk):
            return api_error("SESSION_CHANGED", "Tài khoản đã thay đổi.", status=403)
        try:
            return view_func(request, *args, **kwargs)
        except PermissionDenied as exc:
            return api_error("PERMISSION_DENIED", str(exc) or "Không đủ quyền.", status=403)
        except Http404:
            return api_error("NOT_FOUND", "Không tìm thấy tài nguyên.", status=404)
        except ValidationError as exc:
            return api_error("VALIDATION_ERROR", "; ".join(exc.messages), status=400)
        except GovernanceError as exc:
            ma_http = 429 if exc.code == "RATE_LIMITED" else 400
            return api_error(exc.code, str(exc), status=ma_http)

    return wrapper


def _post_to_json(serialized: dict) -> dict:
    """Đổi bài đăng đã xử lý theo người xem sang JSON, kèm cây bình luận."""
    def _cmt_to_json(c: dict) -> dict:
        return {
            "id": c["id"],
            "author_id": c["author_id"],
            "author_name": c["author_name"],
            "content": c["content"],
            "parent_id": c["parent_id"],
            "mentioned_usernames": c["mentioned_usernames"],
            "reaction_counts": c["reaction_counts"],
            "my_reaction": c["my_reaction"],
            "created_at": c["created_at"].isoformat(),
            "replies": [_cmt_to_json(r) for r in c["replies"]],
        }

    sp = serialized["shared_post_data"]
    if sp is not None:
        khoa_dang_ky_json = {
            "id": sp["id"],
            "author_id": sp["author_id"],
            "author_name": sp["author_name"],
            "visibility": sp["visibility"],
            "department_name": sp["department_name"],
            "content": sp["content"],
            "link_url": sp["link_url"],
            "attachments": sp["attachments"],
            "created_at": sp["created_at"].isoformat(),
        }
    else:
        khoa_dang_ky_json = None

    return {
        "id": serialized["id"],
        "author_id": serialized["author_id"],
        "author_name": serialized["author_name"],
        "visibility": serialized["visibility"],
        "department": serialized["department"],
        "content": serialized["content"],
        "link_url": serialized["link_url"],
        "moderation_status": serialized["moderation_status"],
        "attachments": serialized["attachments"],
        "reaction_counts": serialized["reaction_counts"],
        "reaction_total": serialized["reaction_total"],
        "my_reaction": serialized["my_reaction"],
        "comment_count": serialized["comment_count"],
        "comments": [_cmt_to_json(c) for c in serialized["comments"]],
        "shared_post_id": serialized["shared_post_id"],
        "shared_post_restricted": serialized["shared_post_restricted"],
        "shared_post_placeholder": serialized["shared_post_placeholder"],
        "shared_post_data": khoa_dang_ky_json,
        "can_delete": serialized["can_delete"],
        "can_moderate": serialized["can_moderate"],
        "created_at": serialized["created_at"].isoformat(),
    }


def _playlist_to_json(pl: MusicPlaylist) -> dict:
    """Đổi danh sách nhạc sang JSON, gồm các bài bên trong."""
    return {
        "id": pl.id,
        "owner_id": pl.owner_id,
        "owner_name": pl.owner.public_name,
        "title": pl.title,
        "description": pl.description,
        "visibility": pl.visibility,
        "items": [
            {
                "id": it.id,
                "source_provider": it.source_provider,
                "external_track_id": it.external_track_id,
                "track_url": it.track_url,
                "title": it.title,
                "artist_name": it.artist_name,
                "duration_seconds": it.duration_seconds,
            }
            for it in pl.items.all()
        ],
        "updated_at": pl.updated_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# 1. API mạng nội bộ (`/api/v1/social/...`)
# ---------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_social_posts(request):
    """API bảng tin: GET lấy bài người dùng được xem, POST đăng bài mới."""
    if request.method == "GET":
        pham_vi = (request.GET.get("scope") or "ALL").strip().upper()
        duong_dan_ban = (request.GET.get("dept") or "").strip()
        ban = Department.objects.filter(slug=duong_dan_ban, is_active=True).first() if duong_dan_ban else None
        ds_muc = list_visible_posts(request.user, scope=pham_vi, department=ban)
        return api_ok([_post_to_json(it) for it in ds_muc])

    if request.FILES:
        du_lieu = request.POST
        ds_tep = request.FILES.getlist("attachments")
        ma_nguoi_nhan_tin = [int(x) for x in request.POST.getlist("audience_user_ids") if x.isdigit()]
    else:
        du_lieu = _parse_json_body(request)
        ds_tep = []
        ma_nguoi_nhan_tin = [int(x) for x in (du_lieu.get("audience_user_ids") or []) if str(x).isdigit()]

    id_ban = du_lieu.get("department_id")
    ban = (
        Department.objects.filter(pk=id_ban, is_active=True).first()
        if str(id_ban or "").isdigit()
        else None
    )
    ma_chia_se = du_lieu.get("shared_post_id")
    bai_duoc_chia_se = (
        get_object_or_404(SocialPost, pk=ma_chia_se)
        if str(ma_chia_se or "").isdigit()
        else None
    )
    nguoi_nhan_tin = list(User.objects.filter(pk__in=ma_nguoi_nhan_tin)) if ma_nguoi_nhan_tin else []
    bai_dang = create_social_post(
        request.user,
        content=du_lieu.get("content", ""),
        visibility=du_lieu.get("visibility", SocialPostVisibility.CLUB),
        department=ban,
        audience_users=nguoi_nhan_tin,
        shared_post=bai_duoc_chia_se,
        link_url=du_lieu.get("link_url", ""),
        attachments=ds_tep,
    )
    return api_ok(_post_to_json(serialize_post_for_viewer(request.user, bai_dang)), status=201)


@require_http_methods(["GET", "DELETE"])
@api_login_required
@_api_guard
def api_social_post_detail(request, pk: int):
    bai_dang = get_object_or_404(SocialPost, pk=pk)
    if request.method == "DELETE":
        soft_delete_social_post(request.user, bai_dang)
        return api_ok({"id": bai_dang.id, "is_deleted": True})
    if not can_view_post(request.user, bai_dang):
        raise PermissionDenied("Bạn không có quyền xem bài viết này.")
    return api_ok(_post_to_json(serialize_post_for_viewer(request.user, bai_dang)))


@require_POST
@api_login_required
@_api_guard
def api_social_post_react(request, pk: int):
    bai_dang = get_object_or_404(SocialPost, pk=pk)
    du_lieu = _parse_json_body(request)
    ket_qua_goi = toggle_social_reaction(
        request.user,
        reaction_type=du_lieu.get("reaction_type", SocialReactionType.LIKE),
        post=bai_dang,
    )
    return api_ok(ket_qua_goi)


@require_POST
@api_login_required
@_api_guard
def api_social_post_comments(request, pk: int):
    """API thêm bình luận hoặc trả lời một bình luận."""
    bai_dang = get_object_or_404(SocialPost, pk=pk)
    du_lieu = _parse_json_body(request)
    ma_cap_cha = du_lieu.get("parent_id")
    cap_cha = (
        get_object_or_404(bai_dang.comments.model, pk=ma_cap_cha, post=bai_dang)
        if str(ma_cap_cha or "").isdigit()
        else None
    )
    binh_luan_moi = add_social_comment(
        request.user,
        bai_dang,
        content=du_lieu.get("content", ""),
        parent_comment=cap_cha,
    )
    return api_ok(
        {
            "id": binh_luan_moi.id,
            "post_id": bai_dang.id,
            "content": binh_luan_moi.content,
            "mentioned_usernames": [u.username for u in binh_luan_moi.mentioned_users.all()],
        },
        status=201,
    )


@require_POST
@api_login_required
@_api_guard
def api_social_post_report(request, pk: int):
    bai_dang = get_object_or_404(SocialPost, pk=pk)
    du_lieu = _parse_json_body(request)
    bao_cao = report_social_post(request.user, bai_dang, reason=du_lieu.get("reason", ""))
    return api_ok({"id": bao_cao.id, "status": bao_cao.status}, status=201)


@require_POST
@api_login_required
@_api_guard
def api_social_post_moderate(request, pk: int):
    """API kiểm duyệt bài đăng."""
    bai_dang = get_object_or_404(SocialPost, pk=pk)
    du_lieu = _parse_json_body(request)
    ma_bao_cao = du_lieu.get("report_id")
    bao_cao = (
        SocialReport.objects.filter(pk=ma_bao_cao, post=bai_dang).first()
        if str(ma_bao_cao or "").isdigit()
        else None
    )
    dong_nhat_ky = moderate_social_post(
        request.user,
        bai_dang,
        action=du_lieu.get("action", SocialModerationAction.HIDE),
        note=du_lieu.get("note", ""),
        report=bao_cao,
    )
    return api_ok(
        {
            "log_id": dong_nhat_ky.id,
            "post_id": bai_dang.id,
            "moderation_status": bai_dang.moderation_status,
            "action": dong_nhat_ky.action,
        }
    )


@require_GET
@api_login_required
@_api_guard
def api_social_moderation_queue(request):
    """API hàng chờ các bài bị báo cáo trong phạm vi người này được kiểm duyệt."""
    ds_bao_cao = get_moderation_queue(request.user)
    return api_ok(
        [
            {
                "id": r.id,
                "post_id": r.post_id,
                "post_visibility": r.post.visibility,
                "department": r.post.department.name if r.post.department_id else None,
                "post_excerpt": r.post.content[:140],
                "reporter_name": r.reporter.public_name,
                "reason": r.reason,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in ds_bao_cao
        ]
    )


@require_GET
@api_login_required
@_api_guard
def api_social_attachment_download(request, pk: int):
    """API tải tệp đính kèm của bài đăng; quyền xem bài được kiểm tra lại ở mỗi lần tải."""
    diem_danh = get_object_or_404(SocialPostAttachment.objects.select_related("post"), pk=pk)
    if not can_view_post(request.user, diem_danh.post):
        raise PermissionDenied("Bạn không có quyền tải tệp đính kèm này.")
    if not diem_danh.file:
        raise Http404("Tệp không tồn tại.")
    phan_hoi_ngan = FileResponse(
        diem_danh.file.open("rb"),
        as_attachment=True,
        filename=os.path.basename(diem_danh.original_filename or f"social_{diem_danh.pk}.bin"),
        content_type=diem_danh.content_type or "application/octet-stream",
    )
    phan_hoi_ngan["X-Content-Type-Options"] = "nosniff"
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan


# ---------------------------------------------------------------------------
# 2. API nhắn tin mã hóa (`/api/v1/messages/...`)
# ---------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_conversations(request):
    """API hội thoại: GET liệt kê, POST mở phòng chung, phòng Ban, nhóm riêng hoặc nhắn trực tiếp."""
    if request.method == "GET":
        ds_muc = list_conversations_for_user(request.user)
        return api_ok(
            [
                {
                    "id": it["id"],
                    "conv_type": it["conv_type"],
                    "display_title": it["display_title"],
                    "member_count": it["member_count"],
                    "has_unread": it["has_unread"],
                    "last_message_at": it["last_message_at"].isoformat()
                    if it["last_message_at"]
                    else None,
                }
                for it in ds_muc
            ]
        )

    du_lieu = _parse_json_body(request)
    kieu = (du_lieu.get("conv_type") or "DIRECT_1ON1").upper()
    if kieu == "DIRECT_1ON1":
        ban_tro_chuyen = get_object_or_404(User, pk=du_lieu.get("peer_user_id"))
        hoi_thoai = get_or_create_direct_conversation(request.user, ban_tro_chuyen)
    elif kieu == "CUSTOM_GROUP":
        ds_ma_tin = [int(x) for x in (du_lieu.get("member_user_ids") or []) if str(x).isdigit()]
        hoi_thoai = create_custom_conversation(
            request.user,
            title=du_lieu.get("title", ""),
            member_users=list(User.objects.filter(pk__in=ds_ma_tin)),
        )
    elif kieu == "CLUB_WIDE":
        if _is_pure_advisor(request.user):
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        if not _is_active_club_actor(request.user):
            raise PermissionDenied("Chỉ thành viên CLB mới được vào phòng chat chung.")
        hoi_thoai = ensure_club_conversation(created_by=request.user)
        ConversationMember.objects.update_or_create(
            conversation=hoi_thoai, user=request.user, defaults={"left_at": None}
        )
    elif kieu == "DEPARTMENT":
        if _is_pure_advisor(request.user):
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        ban = get_object_or_404(Department, pk=du_lieu.get("department_id"), is_active=True)
        if ban.id not in PermissionEngine.get_active_department_ids(request.user):
            raise PermissionDenied("Bạn không thuộc Ban này.")
        hoi_thoai = ensure_department_conversation(ban, created_by=request.user)
    elif kieu == "EVENT":
        ce = get_object_or_404(ClubEventProfile, pk=du_lieu.get("club_event_id"))
        hoi_thoai = ensure_event_conversation(request.user, ce)
    elif kieu == "TASK":
        viec = get_object_or_404(ClubTask, pk=du_lieu.get("task_id"))
        hoi_thoai = ensure_task_conversation(request.user, viec)
    else:
        raise GovernanceError("Loại hội thoại không hợp lệ.")
    return api_ok({"id": hoi_thoai.id, "conv_type": hoi_thoai.conv_type, "title": hoi_thoai.title}, status=201)


@require_http_methods(["GET", "POST"])
@api_login_required
@never_cache
@_api_guard
def api_conversation_messages(request, pk: int):
    """API tin nhắn: GET lấy tin đã giải mã, POST gửi tin.
    Mã client_nonce giúp gửi lại khi mạng chập chờn mà không bị trùng tin.
    """
    hoi_thoai = get_object_or_404(Conversation, pk=pk)
    if request.method == "GET":
        sau_tho = (request.GET.get("after_id") or "").strip()
        sau_ma = int(sau_tho) if sau_tho.isdigit() else None
        q = (request.GET.get("q") or "").strip()
        cac_tin = list_decrypted_messages(
            request.user, hoi_thoai, after_id=sau_ma, search_query=q
        )
        return api_ok(
            [
                {
                    "id": m["id"],
                    "sender_id": m["sender_id"],
                    "sender_name": m["sender_name"],
                    "is_mine": m["is_mine"],
                    "text": m["text"],
                    "is_recalled": m["is_recalled"],
                    "attachments": m["attachments"],
                    "reaction_counts": m["reaction_counts"],
                    "my_reaction": m["my_reaction"],
                    "can_recall": m["can_recall"],
                    "can_report": m["can_report"],
                    "created_at": m["created_at_iso"],
                }
                for m in cac_tin
            ]
        )

    if request.FILES:
        du_lieu = request.POST
        tep_dinh_kem = request.FILES.get("attachment")
    else:
        du_lieu = _parse_json_body(request)
        tep_dinh_kem = None

    ma_tra_loi = du_lieu.get("reply_to_id")
    tra_loi_cho = (
        ChatMessage.objects.filter(pk=ma_tra_loi, conversation=hoi_thoai).first()
        if str(ma_tra_loi or "").isdigit()
        else None
    )
    if ma_tra_loi and tra_loi_cho is None:
        raise GovernanceError("Tin nhắn được trả lời không thuộc cuộc trò chuyện này.")
    try:
        so_dung_mot_lan = UUID(str(du_lieu["client_nonce"])) if du_lieu.get("client_nonce") else None
    except ValueError:
        raise GovernanceError("Không thể xác nhận lượt gửi. Hãy thử lại.")
    tin = send_chat_message(
        request.user,
        hoi_thoai,
        client_nonce=so_dung_mot_lan,
        plaintext=du_lieu.get("plaintext", ""),
        attachment_file=tep_dinh_kem,
        reply_to=tra_loi_cho,
    )
    return api_ok({"id": tin.id, "conversation_id": hoi_thoai.id}, status=201)


@require_POST
@api_login_required
@_api_guard
def api_conversation_leave(request, pk: int):
    hoi_thoai = get_object_or_404(Conversation, pk=pk)
    cm = leave_conversation(request.user, hoi_thoai)
    return api_ok({"conversation_id": hoi_thoai.id, "left_at": cm.left_at.isoformat()})


@require_POST
@api_login_required
@_api_guard
def api_message_recall(request, pk: int):
    tin = get_object_or_404(ChatMessage, pk=pk)
    recall_chat_message(request.user, tin)
    return api_ok({"id": tin.id, "is_recalled": True})


@require_POST
@api_login_required
@_api_guard
def api_message_react(request, pk: int):
    tin = get_object_or_404(ChatMessage, pk=pk)
    du_lieu = _parse_json_body(request)
    ket_qua_goi = toggle_chat_reaction(
        request.user, tin, emoji=du_lieu.get("emoji", ChatReactionEmoji.LIKE)
    )
    return api_ok(ket_qua_goi)


@require_POST
@api_login_required
@_api_guard
def api_message_report(request, pk: int):
    tin = get_object_or_404(ChatMessage, pk=pk)
    du_lieu = _parse_json_body(request)
    bao_cao = report_message_abuse(request.user, tin, reason=du_lieu.get("reason", ""))
    return api_ok(
        {
            "id": bao_cao.id,
            "status": bao_cao.status,
            "hmac_proof": bao_cao.hmac_proof,
        },
        status=201,
    )


@require_GET
@api_login_required
@_api_guard
def api_abuse_reports(request):
    """API danh sách tố cáo tin nhắn cho người có quyền xử lý."""
    ds_muc = list_abuse_reports_for_reviewer(request.user)
    return api_ok(
        [
            {
                "id": it["report"].id,
                "reporter_id": it["report"].reporter_id,
                "reported_user_id": it["report"].reported_user_id,
                "reported_user_name": it["report"].reported_user.public_name,
                "conversation_id": it["report"].conversation_id,
                "message_id": it["report"].message_id,
                "reason": it["report"].reason,
                "verified_plaintext_snapshot": it["report"].verified_plaintext_snapshot,
                "hmac_valid": it["hmac_valid"],
                "status": it["report"].status,
                "can_adjudicate": it["can_adjudicate"],
            }
            for it in ds_muc
        ]
    )


@require_POST
@api_login_required
@_api_guard
def api_abuse_report_review(request, pk: int):
    bao_cao = get_object_or_404(MessageAbuseReport, pk=pk)
    du_lieu = _parse_json_body(request)
    review_message_abuse_report(
        request.user,
        bao_cao,
        status=du_lieu.get("status", AbuseReportStatus.ACTION_TAKEN),
        resolution_note=du_lieu.get("resolution_note", ""),
    )
    return api_ok({"id": bao_cao.id, "status": bao_cao.status})


@require_GET
@api_login_required
@_api_guard
def api_chat_attachment_download(request, pk: int):
    """API tải tệp trong tin nhắn; chỉ người đang ở trong hội thoại tải được."""
    diem_danh = get_object_or_404(ChatAttachment.objects.select_related("message__conversation"), pk=pk)
    if not can_access_conversation(request.user, diem_danh.message.conversation):
        raise PermissionDenied("Bạn không có quyền tải tệp đính kèm tin nhắn này.")
    if diem_danh.message.is_recalled or not diem_danh.file:
        raise Http404("Tệp không khả dụng.")
    phan_hoi_ngan = FileResponse(
        diem_danh.file.open("rb"),
        as_attachment=True,
        filename=os.path.basename(diem_danh.original_filename or f"chat_{diem_danh.pk}.bin"),
        content_type=diem_danh.content_type or "application/octet-stream",
    )
    phan_hoi_ngan["X-Content-Type-Options"] = "nosniff"
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan


# ---------------------------------------------------------------------------
# 3. API playlist và tặng nhạc (`/api/v1/music/...`)
# ---------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_playlists(request):
    """API danh sách nhạc: của mình và của CLB, kèm tạo mới."""
    if request.method == "GET":
        if not _is_active_club_actor(request.user):
            raise PermissionDenied("Chỉ thành viên CLB mới có quyền xem playlist.")
        rieng = list(MusicPlaylist.objects.filter(owner=request.user).select_related("owner").prefetch_related("items"))
        dung_chung = list(
            MusicPlaylist.objects.filter(visibility=PlaylistVisibility.CLUB_SHARED)
            .exclude(owner=request.user)
            .select_related("owner")
            .prefetch_related("items")
        )
        return api_ok(
            {
                "mine": [_playlist_to_json(p) for p in rieng],
                "club_shared": [_playlist_to_json(p) for p in dung_chung],
            }
        )

    du_lieu = _parse_json_body(request)
    pl = create_playlist(
        request.user,
        title=du_lieu.get("title", ""),
        description=du_lieu.get("description", ""),
        visibility=du_lieu.get("visibility", PlaylistVisibility.PRIVATE),
    )
    return api_ok(_playlist_to_json(pl), status=201)


@require_http_methods(["GET", "PATCH"])
@api_login_required
@_api_guard
def api_playlist_detail(request, pk: int):
    """API xem hoặc sửa một danh sách nhạc."""
    pl = get_object_or_404(MusicPlaylist.objects.select_related("owner").prefetch_related("items"), pk=pk)
    if request.method == "GET":
        if not can_view_playlist(request.user, pl):
            raise PermissionDenied("Bạn không có quyền truy cập Playlist riêng tư này.")
        return api_ok(_playlist_to_json(pl))

    du_lieu = _parse_json_body(request)
    pl = update_playlist(
        request.user,
        pl,
        title=du_lieu.get("title"),
        description=du_lieu.get("description"),
        visibility=du_lieu.get("visibility"),
    )
    return api_ok(_playlist_to_json(pl))


@require_POST
@api_login_required
@_api_guard
def api_playlist_add_item(request, pk: int):
    """API thêm bài vào danh sách nhạc từ đường dẫn YouTube, Spotify hoặc SoundCloud."""
    pl = get_object_or_404(MusicPlaylist, pk=pk)
    du_lieu = _parse_json_body(request)
    thoi_luong_tho = du_lieu.get("duration_seconds")
    thoi_luong = int(thoi_luong_tho) if str(thoi_luong_tho or "").isdigit() else None
    muc = add_track_to_playlist(
        request.user,
        pl,
        track_url=du_lieu.get("track_url", ""),
        title=du_lieu.get("title", ""),
        artist_name=du_lieu.get("artist_name", ""),
        duration_seconds=thoi_luong,
    )
    return api_ok(
        {
            "id": muc.id,
            "source_provider": muc.source_provider,
            "external_track_id": muc.external_track_id,
            "track_url": muc.track_url,
            "title": muc.title,
        },
        status=201,
    )


@require_http_methods(["DELETE"])
@api_login_required
@_api_guard
def api_playlist_remove_item(request, pk: int):
    muc = get_object_or_404(PlaylistItem, pk=pk)
    remove_track_from_playlist(request.user, muc)
    return api_ok({"deleted_id": pk})


@require_GET
@api_login_required
@_api_guard
def api_music_recipients_search(request):
    """Tìm thành viên nhận tặng nhạc (`BE-05` + `SEC-04` + `SEC-06`): ẩn Email/SĐT/MSSV, tối đa <= 10."""
    ds_ket_qua = search_recipients_for_share(request, request.user, request.GET.get("q", ""))
    return api_ok(ds_ket_qua)


@require_http_methods(["GET", "POST"])
@api_login_required
@_api_guard
def api_music_shares(request):
    """API tặng nhạc: xem quà đã nhận, đã gửi và gửi quà mới."""
    if request.method == "GET":
        if not _is_active_club_actor(request.user):
            raise PermissionDenied("Bạn không có quyền truy cập hộp quà nhạc.")
        ghi_nhan = MusicShare.objects.filter(recipient=request.user).select_related("sender")[:20]
        da_gui = MusicShare.objects.filter(sender=request.user).select_related("recipient")[:20]
        return api_ok(
            {
                "received": [
                    {
                        "id": s.id,
                        "sender_id": s.sender_id,
                        "sender_name": s.sender.public_name,
                        "title": s.title,
                        "artist_name": s.artist_name,
                        "track_url": s.track_url,
                        "personal_message": s.personal_message,
                        "is_saved_to_playlist": s.is_saved_to_playlist,
                    }
                    for s in ghi_nhan
                ],
                "sent": [
                    {
                        "id": s.id,
                        "recipient_id": s.recipient_id,
                        "recipient_name": s.recipient.public_name,
                        "title": s.title,
                    }
                    for s in da_gui
                ],
            }
        )

    du_lieu = _parse_json_body(request)
    nguoi_nhan = get_object_or_404(User, pk=du_lieu.get("recipient_user_id"))
    ma_nguon = du_lieu.get("source_item_id")
    muc_nguon = get_object_or_404(PlaylistItem, pk=ma_nguon) if str(ma_nguon or "").isdigit() else None
    sh = send_music_share(
        request.user,
        recipient=nguoi_nhan,
        track_url=du_lieu.get("track_url", ""),
        title=du_lieu.get("title", ""),
        artist_name=du_lieu.get("artist_name", ""),
        personal_message=du_lieu.get("personal_message", ""),
        source_item=muc_nguon,
    )
    return api_ok({"id": sh.id, "title": sh.title, "recipient_id": sh.recipient_id}, status=201)


@require_POST
@api_login_required
@_api_guard
def api_music_share_save(request, pk: int):
    sh = get_object_or_404(MusicShare, pk=pk)
    if request.content_type and "json" in request.content_type.lower():
        du_lieu = _parse_json_body(request)
    elif request.POST:
        du_lieu = request.POST
    else:
        du_lieu = {}
    ma_playlist = du_lieu.get("target_playlist_id")
    pl = get_object_or_404(MusicPlaylist, pk=ma_playlist) if str(ma_playlist or "").isdigit() else None
    muc = save_shared_track_to_playlist(request.user, sh, target_playlist=pl)
    return api_ok({"saved_item_id": muc.id, "playlist_id": muc.playlist_id})
