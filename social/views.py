"""
Giao diện Web Phase 4 (`social.views`):
- Mạng xã hội Nội bộ (`/workspace/mang-xa-hoi/`, `/workspace/mang-xa-hoi/bai/<pk>/`, tải tệp bảo mật `SEC-01`).
- Nhắn tin Nội bộ Bảo mật AES-256-GCM (`/workspace/tin-nhan/`, `/workspace/tin-nhan/<pk>/`, tố cáo `BE-07` `/workspace/tin-nhan/bao-cao/`).
- Playlist Âm nhạc Cá nhân & Tặng nhạc (`/workspace/nhac/`, `/workspace/nhac/playlist/<pk>/`).
"""
from __future__ import annotations

import os

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, Http404
from django.views.decorators.cache import never_cache
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import AccountStatus, Role, User
from operations.models import ClubEventProfile, ClubTask, ClubTaskAssignee, EventAttendance
from organization.models import (
    Appointment,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    PositionCode,
)
from organization.permissions import PermissionEngine, club_member_required
from organization.services import GovernanceError
from programs.services import _is_active_club_actor, _is_pure_advisor

from .models import (
    AbuseReportStatus,
    ChatAttachment,
    ChatMessage,
    ChatReactionEmoji,
    Conversation,
    ConversationMember,
    ConversationType,
    MessageAbuseReport,
    MusicPlaylist,
    MusicShare,
    PlaylistItem,
    PlaylistVisibility,
    SocialAttachmentType,
    SocialComment,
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
    build_safe_embed_info,
    can_access_conversation,
    can_review_abuse_reports,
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
    list_decrypted_messages,
    list_visible_posts,
    moderate_social_post,
    recall_chat_message,
    remove_track_from_playlist,
    report_message_abuse,
    report_social_post,
    review_message_abuse_report,
    save_shared_track_to_playlist,
    send_chat_message,
    send_music_share,
    serialize_post_for_viewer,
    soft_delete_social_post,
    toggle_chat_reaction,
    toggle_social_reaction,
    update_playlist,
)


def _active_non_advisor_peers(actor: User) -> list[User]:
    """Thành viên đang sinh hoạt trong ít nhất một Ban hoặc đang giữ chức vụ, không tính Cố vấn thuần túy."""
    bay_gio = timezone.now()
    thuoc_phong_ban = DepartmentMembership.objects.filter(
        status=DeptMembershipStatus.ACTIVE, department__is_active=True).values("user_id")
    dang_giu_chuc = (
        Appointment.objects.filter(is_active=True, ended_at__isnull=True, started_at__lte=bay_gio)
        .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=bay_gio))
        .exclude(position__code=PositionCode.ADVISOR).values("user_id")
    )
    return list(
        User.objects.filter(club_membership__status=ClubMembershipStatus.ACTIVE, is_locked=False)
        .filter(Q(pk__in=thuoc_phong_ban) | Q(pk__in=dang_giu_chuc) | Q(role=Role.ADMIN) | Q(is_superuser=True))
        .exclude(pk=actor.pk).exclude(account_status=AccountStatus.LOCKED)
        .order_by("full_name", "username")
    )


def _handle_social_post_action(request, actor: User, redirect_to: str):
    """Nơi xử lý chung các thao tác trên bài đăng: đăng, xóa, bình luận, cảm xúc và báo cáo."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không được tương tác hoặc chỉnh sửa.")
    hanh_dong = request.POST.get("action", "")
    if hanh_dong == "create_post":
        muc_hien_thi = request.POST.get("visibility", SocialPostVisibility.CLUB)
        id_ban = (request.POST.get("department_id") or "").strip()
        ban = (
            Department.objects.filter(pk=id_ban, is_active=True).first()
            if id_ban.isdigit()
            else None
        )
        ma_nguoi_nhan_tin = [int(x) for x in request.POST.getlist("audience_user_ids") if x.isdigit()]
        nhom_nguoi_nhan = list(User.objects.filter(pk__in=ma_nguoi_nhan_tin)) if ma_nguoi_nhan_tin else []
        bai_dang = create_social_post(
            actor,
            content=request.POST.get("content", ""),
            visibility=muc_hien_thi,
            department=ban,
            audience_users=nhom_nguoi_nhan,
            link_url=request.POST.get("link_url", ""),
            attachments=request.FILES.getlist("attachments"),
        )
        messages.success(request, f"Đã đăng bài viết #{bai_dang.id} ({bai_dang.get_visibility_display()}).")
        return redirect(redirect_to)

    if hanh_dong == "share_post":
        ban_goc = get_object_or_404(SocialPost, pk=request.POST.get("shared_post_id"))
        muc_hien_thi = request.POST.get("visibility", SocialPostVisibility.CLUB)
        id_ban = (request.POST.get("department_id") or "").strip()
        ban = (
            Department.objects.filter(pk=id_ban, is_active=True).first()
            if id_ban.isdigit()
            else None
        )
        ma_nguoi_nhan_tin = [int(x) for x in request.POST.getlist("audience_user_ids") if x.isdigit()]
        nhom_nguoi_nhan = list(User.objects.filter(pk__in=ma_nguoi_nhan_tin)) if ma_nguoi_nhan_tin else []
        dang_lai = create_social_post(
            actor,
            content=request.POST.get("content", ""),
            visibility=muc_hien_thi,
            department=ban,
            audience_users=nhom_nguoi_nhan,
            shared_post=ban_goc,
        )
        messages.success(request, f"Đã chia sẻ bài viết thành bài mới #{dang_lai.id}.")
        return redirect("social:post_detail", pk=dang_lai.pk)

    if hanh_dong == "delete_post":
        bai_dang = get_object_or_404(SocialPost, pk=request.POST.get("post_id"))
        soft_delete_social_post(actor, bai_dang)
        messages.success(request, f"Đã xoá bài viết #{bai_dang.id}.")
        return redirect("social:feed")

    if hanh_dong == "add_comment":
        bai_dang = get_object_or_404(SocialPost, pk=request.POST.get("post_id"))
        ma_cap_cha = (request.POST.get("parent_id") or "").strip()
        cap_cha = (
            get_object_or_404(SocialComment, pk=ma_cap_cha, post=bai_dang)
            if ma_cap_cha.isdigit()
            else None
        )
        add_social_comment(
            actor,
            bai_dang,
            content=request.POST.get("content", ""),
            parent_comment=cap_cha,
        )
        messages.success(request, "Đã gửi bình luận.")
        return redirect(redirect_to)

    if hanh_dong == "react_post":
        bai_dang = get_object_or_404(SocialPost, pk=request.POST.get("post_id"))
        loai_ghi_nhan = request.POST.get("reaction_type", SocialReactionType.LIKE)
        toggle_social_reaction(actor, reaction_type=loai_ghi_nhan, post=bai_dang)
        return redirect(redirect_to)

    if hanh_dong == "react_comment":
        binh_luan_moi = get_object_or_404(SocialComment, pk=request.POST.get("comment_id"))
        loai_ghi_nhan = request.POST.get("reaction_type", SocialReactionType.LIKE)
        toggle_social_reaction(actor, reaction_type=loai_ghi_nhan, comment=binh_luan_moi)
        return redirect(redirect_to)

    if hanh_dong == "report_post":
        bai_dang = get_object_or_404(SocialPost, pk=request.POST.get("post_id"))
        report_social_post(actor, bai_dang, request.POST.get("reason", ""))
        messages.info(request, "Đã gửi báo cáo vi phạm tới cán bộ kiểm duyệt phạm vi phù hợp.")
        return redirect(redirect_to)

    if hanh_dong == "moderate_post":
        bai_dang = get_object_or_404(SocialPost, pk=request.POST.get("post_id"))
        ma_bao_cao = (request.POST.get("report_id") or "").strip()
        bao_cao = (
            SocialReport.objects.filter(pk=ma_bao_cao, post=bai_dang).first()
            if ma_bao_cao.isdigit()
            else None
        )
        nhat_ky_kiem_duyet = moderate_social_post(
            actor,
            bai_dang,
            action=request.POST.get("mod_action", SocialModerationAction.HIDE),
            note=request.POST.get("note", ""),
            report=bao_cao,
        )
        messages.success(request, f"Đã cập nhật kiểm duyệt: {nhat_ky_kiem_duyet.get_action_display()}.")
        return redirect(redirect_to)

    return None


# ---------------------------------------------------------------------------
# 1. MẠNG XÃ HỘI NỘI BỘ
# ---------------------------------------------------------------------------
@club_member_required
def social_feed(request):
    """Trang bảng tin nội bộ, kèm hàng chờ kiểm duyệt cho người có quyền."""
    nguoi_thuc_hien = request.user
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    pham_vi = (request.GET.get("scope") or "ALL").strip().upper()
    duong_dan_ban = (request.GET.get("dept") or "").strip()
    ban_duoc_chon = (
        Department.objects.filter(slug=duong_dan_ban, is_active=True).first()
        if duong_dan_ban
        else None
    )

    if request.method == "POST":
        try:
            phan_hoi_ngan = _handle_social_post_action(request, nguoi_thuc_hien, request.get_full_path())
            if phan_hoi_ngan is not None:
                return phan_hoi_ngan
        except GovernanceError as exc:
            messages.error(request, str(exc))

    tat_ca_ban = list(Department.objects.filter(is_active=True))
    ma_ban_cua_toi = PermissionEngine.get_active_department_ids(nguoi_thuc_hien)
    ban_dang_bai_duoc = [
        d
        for d in tat_ca_ban
        if (d.id in ma_ban_cua_toi)
        or PermissionEngine.authorize(nguoi_thuc_hien, "dept.post.moderate", department=d)
    ]

    duoc_kiem_duyet_bat_ky = (not la_co_van) and (
        PermissionEngine.authorize(nguoi_thuc_hien, "club.social.moderate")
        or any(
            PermissionEngine.authorize(nguoi_thuc_hien, "dept.post.moderate", department=d)
            for d in tat_ca_ban
        )
    )
    hang_cho_kiem_duyet = []
    if duoc_kiem_duyet_bat_ky:
        try:
            hang_cho_kiem_duyet = get_moderation_queue(nguoi_thuc_hien)
        except PermissionDenied:
            hang_cho_kiem_duyet = []

    if pham_vi == "MODERATION" and not duoc_kiem_duyet_bat_ky:
        raise PermissionDenied("Bạn không có quyền xem hàng đợi kiểm duyệt MXH.")

    ds_bai_dang = [] if pham_vi == "MODERATION" else list_visible_posts(
        nguoi_thuc_hien, scope=pham_vi, department=ban_duoc_chon
    )

    ma_bam_ai, ma_bam_ai_da_dung = None, False
    if request.GET.get("digest") == "1" and pham_vi != "MODERATION":
        from aiassist.services import summarize_social_feed
        from core.security import is_rate_limited
        if not is_rate_limited(request, scope="kmg_ai_assist", limit=20, window_seconds=300):
            ma_bam_ai, ma_bam_ai_da_dung, _ = summarize_social_feed(
                [p["content"] for p in ds_bai_dang[:12]],
                names=tuple(p["post"].author.full_name for p in ds_bai_dang[:12]),
            )

    return render(
        request,
        "social/feed.html",
        {
            "posts": ds_bai_dang,
            "ai_digest": ma_bam_ai,
            "ai_digest_used": ma_bam_ai_da_dung,
            "scope": pham_vi,
            "selected_dept": ban_duoc_chon,
            "postable_depts": ban_dang_bai_duoc,
            "all_depts": tat_ca_ban,
            "peer_members": _active_non_advisor_peers(nguoi_thuc_hien) if not la_co_van else [],
            "is_advisor": la_co_van,
            "can_moderate_any": duoc_kiem_duyet_bat_ky,
            "moderation_queue": hang_cho_kiem_duyet,
            "visibility_choices": SocialPostVisibility.choices,
            "reaction_choices": SocialReactionType.choices,
            "mod_action_choices": SocialModerationAction.choices,
        },
    )


@club_member_required
def social_post_detail(request, pk: int):
    """Trang một bài đăng cùng bình luận."""
    nguoi_thuc_hien = request.user
    bai_dang = get_object_or_404(
        SocialPost.objects.select_related(
            "author", "department", "shared_post__author", "shared_post__department"
        ),
        pk=pk,
    )
    if not can_view_post(nguoi_thuc_hien, bai_dang):
        raise PermissionDenied("Bạn không có quyền xem bài viết này.")

    if request.method == "POST":
        try:
            phan_hoi_ngan = _handle_social_post_action(
                request, nguoi_thuc_hien, request.get_full_path()
            )
            if phan_hoi_ngan is not None:
                return phan_hoi_ngan
        except GovernanceError as exc:
            messages.error(request, str(exc))
        bai_dang.refresh_from_db()
        if not can_view_post(nguoi_thuc_hien, bai_dang):
            return redirect("social:feed")

    ma_ban_cua_toi = PermissionEngine.get_active_department_ids(nguoi_thuc_hien)
    ban_dang_bai_duoc = [
        d
        for d in Department.objects.filter(is_active=True)
        if (d.id in ma_ban_cua_toi)
        or PermissionEngine.authorize(nguoi_thuc_hien, "dept.post.moderate", department=d)
    ]
    return render(
        request,
        "social/post_detail.html",
        {
            "item": serialize_post_for_viewer(nguoi_thuc_hien, bai_dang),
            "postable_depts": ban_dang_bai_duoc,
            "peer_members": _active_non_advisor_peers(nguoi_thuc_hien)
            if not _is_pure_advisor(nguoi_thuc_hien)
            else [],
            "is_advisor": _is_pure_advisor(nguoi_thuc_hien),
            "visibility_choices": SocialPostVisibility.choices,
            "reaction_choices": SocialReactionType.choices,
            "mod_action_choices": SocialModerationAction.choices,
        },
    )


_SAFE_INLINE_IMAGE_TYPES = frozenset({
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/gif",
})


@club_member_required
def social_attachment_download(request, pk: int):
    """Tải / xem tệp đính kèm MXH từ PrivateVaultStorage — kiểm tra `can_view_post` (`SEC-01`, `PA-05`)."""
    diem_danh = get_object_or_404(SocialPostAttachment.objects.select_related("post"), pk=pk)
    if not can_view_post(request.user, diem_danh.post):
        raise PermissionDenied("Bạn không có quyền truy cập tệp đính kèm này.")
    if not diem_danh.file:
        raise Http404("Tệp đính kèm không tồn tại.")

    mo_truc_tiep_an_toan = (
        diem_danh.attachment_type == SocialAttachmentType.IMAGE
        and (diem_danh.content_type or "").lower() in _SAFE_INLINE_IMAGE_TYPES
    )
    tai_ve = not mo_truc_tiep_an_toan
    phan_hoi_ngan = FileResponse(
        diem_danh.file.open("rb"),
        as_attachment=tai_ve,
        filename=os.path.basename(diem_danh.original_filename or f"social_{diem_danh.pk}.bin"),
        content_type=diem_danh.content_type or "application/octet-stream",
    )
    phan_hoi_ngan["X-Content-Type-Options"] = "nosniff"
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan


# ---------------------------------------------------------------------------
# 2. NHẮN TIN NỘI BỘ BẢO MẬT AES-256-GCM
# ---------------------------------------------------------------------------
def _handle_messaging_action(request, actor: User, active_conv: Conversation | None):
    """Nơi xử lý chung các thao tác nhắn tin: mở phòng, gửi, thu hồi và tố cáo."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không thể nhắn tin hoặc tạo hội thoại.")
    hanh_dong = request.POST.get("action", "")
    if hanh_dong == "start_direct":
        ban_tro_chuyen = get_object_or_404(User, pk=request.POST.get("peer_user_id"))
        hoi_thoai = get_or_create_direct_conversation(actor, ban_tro_chuyen)
        return redirect("social:conversation_detail", pk=hoi_thoai.pk)

    if hanh_dong == "create_group":
        ds_ma_tin = [int(x) for x in request.POST.getlist("member_user_ids") if x.isdigit()]
        ds_thanh_vien = list(User.objects.filter(pk__in=ds_ma_tin))
        hoi_thoai = create_custom_conversation(
            actor,
            title=request.POST.get("title", ""),
            member_users=ds_thanh_vien,
        )
        messages.success(request, f"Đã tạo nhóm trò chuyện '{hoi_thoai.title}'.")
        return redirect("social:conversation_detail", pk=hoi_thoai.pk)

    if hanh_dong == "open_club_room":
        if _is_pure_advisor(actor):
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        if not _is_active_club_actor(actor):
            raise PermissionDenied("Chỉ thành viên CLB mới được vào phòng chat chung.")
        hoi_thoai = ensure_club_conversation(created_by=actor)
        ConversationMember.objects.update_or_create(
            conversation=hoi_thoai, user=actor, defaults={"left_at": None}
        )
        return redirect("social:conversation_detail", pk=hoi_thoai.pk)

    if hanh_dong == "open_dept_room":
        if _is_pure_advisor(actor):
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        ban = get_object_or_404(
            Department, pk=request.POST.get("department_id"), is_active=True
        )
        if ban.id not in PermissionEngine.get_active_department_ids(actor):
            raise PermissionDenied(f"Bạn phải đang là thành viên của {ban.name} mới được vào phòng chat Ban.")
        hoi_thoai = ensure_department_conversation(ban, created_by=actor)
        return redirect("social:conversation_detail", pk=hoi_thoai.pk)

    if hanh_dong == "open_event_room":
        ce = get_object_or_404(ClubEventProfile, pk=request.POST.get("club_event_id"))
        hoi_thoai = ensure_event_conversation(actor, ce)
        return redirect("social:conversation_detail", pk=hoi_thoai.pk)

    if hanh_dong == "open_task_room":
        viec = get_object_or_404(ClubTask, pk=request.POST.get("task_id"))
        hoi_thoai = ensure_task_conversation(actor, viec)
        return redirect("social:conversation_detail", pk=hoi_thoai.pk)

    if active_conv is None:
        return None

    if hanh_dong == "send_message":
        ma_tra_loi = (request.POST.get("reply_to_id") or "").strip()
        tra_loi_cho = (
            ChatMessage.objects.filter(pk=ma_tra_loi, conversation=active_conv).first()
            if ma_tra_loi.isdigit()
            else None
        )
        send_chat_message(
            actor,
            active_conv,
            plaintext=request.POST.get("plaintext", ""),
            attachment_file=request.FILES.get("attachment"),
            reply_to=tra_loi_cho,
        )
        return redirect("social:conversation_detail", pk=active_conv.pk)

    if hanh_dong == "recall_message":
        tin = get_object_or_404(
            ChatMessage, pk=request.POST.get("message_id"), conversation=active_conv
        )
        recall_chat_message(actor, tin)
        messages.info(request, "Đã thu hồi và xoá mật mã nội dung tin nhắn.")
        return redirect("social:conversation_detail", pk=active_conv.pk)

    if hanh_dong == "react_message":
        tin = get_object_or_404(
            ChatMessage, pk=request.POST.get("message_id"), conversation=active_conv
        )
        toggle_chat_reaction(
            actor, tin, emoji=request.POST.get("emoji", ChatReactionEmoji.LIKE)
        )
        return redirect("social:conversation_detail", pk=active_conv.pk)

    if hanh_dong == "report_abuse":
        tin = get_object_or_404(
            ChatMessage, pk=request.POST.get("message_id"), conversation=active_conv
        )
        bao_cao = report_message_abuse(
            actor, tin, reason=request.POST.get("reason", "")
        )
        messages.success(
            request,
            f"Đã gửi tố cáo #{bao_cao.id} kèm bằng chứng HMAC tới Ban Chủ nhiệm Nhân sự (vẫn giữ bí mật các tin nhắn khác).",
        )
        return redirect("social:conversation_detail", pk=active_conv.pk)

    if hanh_dong == "leave_room":
        leave_conversation(actor, active_conv)
        messages.info(request, "Bạn đã rời khỏi hội thoại này.")
        return redirect("social:messaging_inbox")

    return None


def _messaging_sidebar_context(actor: User) -> dict:
    """Dữ liệu cho cột bên của trang nhắn tin: người có thể nhắn, Ban, sự kiện và công việc của người dùng."""
    ma_ban_cua_toi = PermissionEngine.get_active_department_ids(actor)
    ban_cua_toi = list(Department.objects.filter(pk__in=ma_ban_cua_toi, is_active=True))
    su_kien_cua_toi = list(
        ClubEventProfile.objects.select_related("event")
        .filter(
            Q(attendances__user=actor) | Q(lead_department_id__in=ma_ban_cua_toi)
        )
        .distinct()
        .order_by("-id")[:10]
    )
    viec_cua_toi = list(
        ClubTask.objects.select_related("department")
        .filter(
            Q(assignees__user=actor, assignees__is_active=True)
            | Q(created_by=actor)
        )
        .distinct()
        .order_by("-id")[:10]
    )
    return {

        "peer_members": _active_non_advisor_peers(actor) if not _is_pure_advisor(actor) else [],
        "my_depts": ban_cua_toi,
        "my_events": su_kien_cua_toi,
        "my_tasks": viec_cua_toi,
        "is_advisor": _is_pure_advisor(actor),
        "can_review_abuse": can_review_abuse_reports(actor),
        "emoji_choices": ChatReactionEmoji.choices,
    }


@never_cache
@club_member_required
def messaging_inbox(request):
    """Trang hộp thư khi chưa chọn hội thoại nào."""
    nguoi_thuc_hien = request.user
    if request.method == "POST":
        try:
            phan_hoi_ngan = _handle_messaging_action(request, nguoi_thuc_hien, None)
            if phan_hoi_ngan is not None:
                return phan_hoi_ngan
        except GovernanceError as exc:
            messages.error(request, str(exc))

    boi_canh = {
        "is_advisor": _is_pure_advisor(nguoi_thuc_hien),
        "can_review_abuse": can_review_abuse_reports(nguoi_thuc_hien),
    }
    if request.GET.get("new") == "1" and not boi_canh["is_advisor"]:
        boi_canh.update(_messaging_sidebar_context(nguoi_thuc_hien))
    boi_canh["active_id"] = None
    boi_canh["search_query"] = request.GET.get("q", "").strip()
    return render(request, "social/messaging.html", boi_canh)


@never_cache
@club_member_required
def conversation_detail(request, pk: int):
    """Trang một hội thoại; chỉ thành viên đang ở trong hội thoại mới mở được."""
    nguoi_thuc_hien = request.user
    hoi_thoai = get_object_or_404(Conversation, pk=pk)
    if not can_access_conversation(nguoi_thuc_hien, hoi_thoai):
        raise PermissionDenied("Bạn không phải thành viên hoạt động của hội thoại này.")

    if request.method == "POST":
        try:
            phan_hoi_ngan = _handle_messaging_action(request, nguoi_thuc_hien, hoi_thoai)
            if phan_hoi_ngan is not None:
                return phan_hoi_ngan
        except GovernanceError as exc:
            messages.error(request, str(exc))

    q = (request.GET.get("q") or "").strip()
    boi_canh = {
        "is_advisor": _is_pure_advisor(nguoi_thuc_hien),
        "can_review_abuse": can_review_abuse_reports(nguoi_thuc_hien),
    }
    if request.GET.get("new") == "1" and not boi_canh["is_advisor"]:
        boi_canh.update(_messaging_sidebar_context(nguoi_thuc_hien))
    boi_canh["active_id"] = hoi_thoai.pk
    boi_canh["search_query"] = request.GET.get("q", "").strip()
    return render(request, "social/messaging.html", boi_canh)


@club_member_required
def chat_attachment_download(request, pk: int):
    """Tải tệp trong tin nhắn; kiểm tra quyền ở mỗi lần tải và không cho lưu bản sao."""
    diem_danh = get_object_or_404(
        ChatAttachment.objects.select_related("message__conversation"), pk=pk
    )
    if not can_access_conversation(request.user, diem_danh.message.conversation):
        raise PermissionDenied("Bạn không có quyền tải tệp đính kèm tin nhắn này.")
    if diem_danh.message.is_recalled or not diem_danh.file:
        raise Http404("Tệp không còn khả dụng.")

    tai_ve = (diem_danh.content_type or "").lower() not in _SAFE_INLINE_IMAGE_TYPES
    phan_hoi_ngan = FileResponse(
        diem_danh.file.open("rb"),
        as_attachment=tai_ve,
        filename=os.path.basename(diem_danh.original_filename or f"chat_{diem_danh.pk}.bin"),
        content_type=diem_danh.content_type or "application/octet-stream",
    )
    phan_hoi_ngan["X-Content-Type-Options"] = "nosniff"
    phan_hoi_ngan["Cache-Control"] = "private, no-store"
    return phan_hoi_ngan


@club_member_required
def message_abuse_reports_view(request):
    """Trang xử lý các tố cáo tin nhắn."""
    nguoi_thuc_hien = request.user
    if request.method == "POST":
        bao_cao = get_object_or_404(MessageAbuseReport, pk=request.POST.get("report_id"))
        try:
            review_message_abuse_report(
                nguoi_thuc_hien,
                bao_cao,
                status=request.POST.get("status", AbuseReportStatus.ACTION_TAKEN),
                resolution_note=request.POST.get("resolution_note", ""),
            )
            messages.success(request, f"Đã xử lý báo cáo vi phạm #{bao_cao.id}.")
            return redirect("social:abuse_reports")
        except GovernanceError as exc:
            messages.error(request, str(exc))

    ds_bao_cao = list_abuse_reports_for_reviewer(nguoi_thuc_hien)
    return render(
        request,
        "social/abuse_reports.html",
        {
            "reports": ds_bao_cao,
            "status_choices": [
                (AbuseReportStatus.UNDER_REVIEW, "Đang xác minh"),
                (AbuseReportStatus.ACTION_TAKEN, "Đã xử lý kỷ luật"),
                (AbuseReportStatus.DISMISSED, "Bác bỏ tố cáo"),
            ],
        },
    )


# ---------------------------------------------------------------------------
# 3. PLAYLIST ÂM NHẠC CÁ NHÂN & TẶNG NHẠC
# ---------------------------------------------------------------------------
@club_member_required
def music_hub(request):
    """Trang nhạc: danh sách của mình, của CLB và quà nhạc."""
    nguoi_thuc_hien = request.user
    la_co_van = _is_pure_advisor(nguoi_thuc_hien)

    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem, không được tạo playlist hoặc tặng nhạc.")
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "create_playlist":
                pl = create_playlist(
                    nguoi_thuc_hien,
                    title=request.POST.get("title", ""),
                    description=request.POST.get("description", ""),
                    visibility=request.POST.get("visibility", PlaylistVisibility.PRIVATE),
                )
                messages.success(request, f"Đã tạo playlist '{pl.title}'.")
                return redirect("social:playlist_detail", pk=pl.pk)
            if hanh_dong == "send_share":
                nguoi_nhan = get_object_or_404(
                    User, pk=request.POST.get("recipient_user_id")
                )
                ma_nguon = (request.POST.get("source_item_id") or "").strip()
                muc_nguon = (
                    get_object_or_404(PlaylistItem, pk=ma_nguon)
                    if ma_nguon.isdigit()
                    else None
                )
                sh = send_music_share(
                    nguoi_thuc_hien,
                    recipient=nguoi_nhan,
                    track_url=request.POST.get("track_url", ""),
                    title=request.POST.get("title", ""),
                    artist_name=request.POST.get("artist_name", ""),
                    personal_message=request.POST.get("personal_message", ""),
                    source_item=muc_nguon,
                )
                messages.success(
                    request, f"Đã gửi tặng '{sh.title}' tới {nguoi_nhan.public_name}."
                )
                return redirect("social:music_hub")
            if hanh_dong == "save_share":
                sh = get_object_or_404(MusicShare, pk=request.POST.get("share_id"))
                ma_playlist = (request.POST.get("target_playlist_id") or "").strip()
                pl = (
                    MusicPlaylist.objects.filter(pk=ma_playlist, owner=nguoi_thuc_hien).first()
                    if ma_playlist.isdigit()
                    else None
                )
                da_luu = save_shared_track_to_playlist(nguoi_thuc_hien, sh, target_playlist=pl)
                messages.success(
                    request,
                    f"Đã lưu '{da_luu.title}' vào playlist '{da_luu.playlist.title}'.",
                )
                return redirect("social:music_hub")
        except GovernanceError as exc:
            messages.error(request, str(exc))

    playlist_cua_toi = list(
        MusicPlaylist.objects.filter(owner=nguoi_thuc_hien).prefetch_related("items")
    )
    playlist_chung_clb = list(
        MusicPlaylist.objects.filter(visibility=PlaylistVisibility.CLUB_SHARED)
        .exclude(owner=nguoi_thuc_hien)
        .select_related("owner")
        .prefetch_related("items")[:24]
    )
    muc_duoc_chia_se = list(
        MusicShare.objects.filter(recipient=nguoi_thuc_hien).select_related("sender", "saved_item")[:20]
    )
    muc_da_chia_se = list(
        MusicShare.objects.filter(sender=nguoi_thuc_hien).select_related("recipient")[:20]
    )
    return render(
        request,
        "social/music_hub.html",
        {
            "my_playlists": playlist_cua_toi,
            "club_shared_playlists": playlist_chung_clb,
            "received_shares": muc_duoc_chia_se,
            "sent_shares": muc_da_chia_se,
            "visibility_choices": PlaylistVisibility.choices,
            "is_advisor": la_co_van,
        },
    )


@club_member_required
def playlist_detail(request, pk: int):
    """Trang một danh sách nhạc: nghe nhúng, thêm và bỏ bài."""
    nguoi_thuc_hien = request.user
    playlist = get_object_or_404(
        MusicPlaylist.objects.select_related("owner").prefetch_related("items"), pk=pk
    )
    if not can_view_playlist(nguoi_thuc_hien, playlist):
        raise PermissionDenied("Bạn không có quyền xem Playlist riêng tư này.")

    la_co_van = _is_pure_advisor(nguoi_thuc_hien)
    la_chu_so_huu = (playlist.owner_id == nguoi_thuc_hien.id) and (not la_co_van)
    if request.method == "POST":
        if la_co_van:
            raise PermissionDenied("Cố vấn chỉ có quyền xem, không được tạo playlist hoặc tặng nhạc.")
        hanh_dong = request.POST.get("action", "")
        try:
            if hanh_dong == "add_track":
                thoi_luong_tho = (request.POST.get("duration_seconds") or "").strip()
                add_track_to_playlist(
                    nguoi_thuc_hien,
                    playlist,
                    track_url=request.POST.get("track_url", ""),
                    title=request.POST.get("title", ""),
                    artist_name=request.POST.get("artist_name", ""),
                    duration_seconds=int(thoi_luong_tho) if thoi_luong_tho.isdigit() else None,
                )
                messages.success(request, "Đã thêm bài hát vào playlist.")
                return redirect("social:playlist_detail", pk=playlist.pk)
            if hanh_dong == "remove_track":
                muc = get_object_or_404(
                    PlaylistItem, pk=request.POST.get("item_id"), playlist=playlist
                )
                remove_track_from_playlist(nguoi_thuc_hien, muc)
                messages.info(request, "Đã gỡ bài hát khỏi playlist.")
                return redirect("social:playlist_detail", pk=playlist.pk)
            if hanh_dong == "update_playlist":
                update_playlist(
                    nguoi_thuc_hien,
                    playlist,
                    title=request.POST.get("title"),
                    description=request.POST.get("description"),
                    visibility=request.POST.get("visibility"),
                )
                messages.success(request, "Đã cập nhật thông tin playlist.")
                return redirect("social:playlist_detail", pk=playlist.pk)
        except GovernanceError as exc:
            messages.error(request, str(exc))

    ds_bai_nhac = [
        {
            "item": it,
            "embed": build_safe_embed_info(it.source_provider, it.external_track_id),
        }
        for it in playlist.items.all()
    ]
    return render(
        request,
        "social/playlist_detail.html",
        {
            "playlist": playlist,
            "tracks": ds_bai_nhac,
            "is_owner": la_chu_so_huu,
            "is_advisor": la_co_van,
            "visibility_choices": PlaylistVisibility.choices,
        },
    )
