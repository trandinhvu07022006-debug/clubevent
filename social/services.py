"""
Tầng Nghiệp vụ Phase 4 (`social.services`):

1. Mạng xã hội Nội bộ (`WF19`, `PA-05`, `INV-04`, `SEC-01`):
   - Bài viết đa phạm vi (`PERSONAL`, `CLUB`, `DEPARTMENT`, `CUSTOM_GROUP`), bình luận phân cấp + `@mention`,
     cảm xúc 1 lần/người, chia sẻ (`shared_post`) áp dụng kiểm tra kép `PA-05` nghiêm ngặt.
   - Tải tệp/ảnh đính kèm qua `PrivateVaultStorage` & tái mã hoá Pillow loại bỏ EXIF/script.
   - Kiểm duyệt theo đúng phạm vi (`DEPARTMENT` chỉ thuộc về Trưởng/Phó ban có `dept.post.moderate` tại đúng Ban đó;
     `CLUB` thuộc về `club.social.moderate`; `PERSONAL` & `CUSTOM_GROUP` không bao giờ lọt vào hàng đợi Ban khác).
   - Lưu sổ cái bất biến `SocialModerationLog` (`INV-04` Cố vấn chỉ đọc, cấm mọi thao tác xã hội).

2. Nhắn tin Nội bộ Mã hóa AES-256-GCM (`WF21`, `INV-05`, `BE-07`, `PA-02`, `R03`):
   - `ConversationMember(left_at IS NULL)` là chân lý duy nhất cho `INV-05` (`Zero-Admin-Read`):
     Chủ nhiệm, Phó CN, Trưởng ban, Admin Server không thuộc hội thoại đều bị chặn `403`.
   - Hook vòng đời `PA-02`: tự động rời phòng chat Ban cũ khi Chuyển Ban / Tạm khoá / Rời CLB.
   - Thu hồi tin nhắn trong 15 phút kèm xoá mật mã bản gốc; báo cáo quấy rối kèm chữ ký bằng chứng
     `HMAC-SHA256` (`BE-07`) gửi BCN Nhân sự mà không mở cửa sau đọc toàn bộ hộp thư.
   - Không bao giờ ghi plaintext tin nhắn vào `AuditLog` hay `Notification.message`.

3. Playlist Âm nhạc Cá nhân & Tặng nhạc (`BE-05`, `SEC-04`, `SEC-05`, `R07`, `INV-05`):
   - Playlist `PRIVATE` tuân thủ `INV-05` (tuyệt đối chỉ chủ sở hữu xem/sửa được).
   - Kiểm tra URL nhạc an toàn hoàn toàn ngoại tuyến (whitelist domain/scheme, chặn IP nội bộ chống SSRF `SEC-05`).
   - Tìm người nhận tặng nhạc chống trùng tên (`BE-05`), giới hạn <= 10 kết quả, ẩn Email/SĐT/MSSV & áp Rate Limit (`SEC-04`, `SEC-06`).
"""
from __future__ import annotations

from datetime import timedelta
import hashlib
import io
import ipaddress
import os
import re
from urllib.parse import parse_qs, urlparse
import uuid

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.core.validators import URLValidator
from django.db import IntegrityError, transaction
from django.db.models import Max, Prefetch, Q
from django.utils import timezone
from PIL import Image, UnidentifiedImageError

from accounts.models import AccountStatus, AuditLog, User
from core.security import is_rate_limited
from notifications.models import Notification, NotificationKind
from operations.models import (
    ClubEventApprovalStatus,
    ClubEventProfile,
    ClubTask,
    ClubTaskAssignee,
    EventAttendance,
)
from organization.models import (
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    PositionCode,
    ScopeType,
)
from organization.permissions import PermissionEngine
from organization.services import GovernanceError
from programs.services import (
    _is_active_club_actor,
    _is_pure_advisor,
    validate_and_prepare_vault_file,
)

from .crypto import (
    decrypt_message_text,
    encrypt_message_text,
    generate_wrapped_dek,
    sign_abuse_report_snapshot,
    unwrap_dek,
    verify_abuse_report_snapshot,
)
from .models import (
    AbuseReportStatus,
    ChatAttachment,
    ChatMessage,
    ChatReaction,
    ChatReactionEmoji,
    Conversation,
    ConversationMember,
    ConversationMemberRole,
    ConversationType,
    MessageAbuseReport,
    MusicPlaylist,
    MusicProvider,
    MusicShare,
    PlaylistItem,
    PlaylistVisibility,
    SocialAttachmentType,
    SocialComment,
    SocialModerationAction,
    SocialModerationLog,
    SocialModerationStatus,
    SocialPost,
    SocialPostAttachment,
    SocialPostAudienceMember,
    SocialPostVisibility,
    SocialReaction,
    SocialReactionType,
    SocialReport,
    SocialReportStatus,
)

_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
_MENTION_RE = re.compile(r"(?<!\w)@([A-Za-z0-9_.]{2,50})")
_HTTP_VALIDATOR = URLValidator(schemes=["http", "https"])
_RECALL_WINDOW = timedelta(minutes=15)
_SAFE_YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")
_SAFE_SPOTIFY_ID_RE = re.compile(r"^[A-Za-z0-9]{10,40}$")


# ---------------------------------------------------------------------------
# TIỆN ÍCH BẢO MẬT TỆP & URL (`SEC-01`, `SEC-05`)
# ---------------------------------------------------------------------------
def _validate_safe_external_url(raw_url: str, *, field_label: str = "Liên kết") -> str:
    """Chỉ nhận đường dẫn http hoặc https ra ngoài Internet.
    Chặn localhost và địa chỉ IP nội bộ để không ai dùng liên kết dò vào mạng bên trong.
    """
    url = (raw_url or "").strip()
    if not url:
        return ""
    try:
        _HTTP_VALIDATOR(url)
    except ValidationError as exc:
        raise GovernanceError(f"{field_label} phải là URL http:// hoặc https:// hợp lệ.") from exc

    da_phan_tich = urlparse(url)
    may_chu = (da_phan_tich.hostname or "").strip().lower()
    if not may_chu:
        raise GovernanceError(f"{field_label} thiếu tên miền hợp lệ.")
    if (
        may_chu == "localhost"
        or may_chu.endswith(".local")
        or may_chu.endswith(".internal")
        or may_chu.endswith(".localhost")
    ):
        raise GovernanceError(f"{field_label} không được trỏ tới máy chủ nội bộ.")

    try:
        doi_tuong_ip = ipaddress.ip_address(may_chu)
        if (
            doi_tuong_ip.is_private
            or doi_tuong_ip.is_loopback
            or doi_tuong_ip.is_link_local
            or doi_tuong_ip.is_multicast
            or doi_tuong_ip.is_reserved
            or doi_tuong_ip.is_unspecified
        ):
            raise GovernanceError(f"{field_label} không được trỏ tới địa chỉ IP nội bộ.")
    except ValueError:
        pass
    return url


def validate_and_prepare_social_attachment(uploaded_file) -> dict:
    """
    Kiểm tra tệp tải lên cho MXH / Tin nhắn (`SEC-01`):
    - Áp dụng bộ lọc đuôi cấm, dung lượng <= 20MB và magic bytes từ `programs.services`.
    - Nếu là ảnh (`.png/.jpg/.jpeg/.webp`): xác thực cấu trúc raster & lưu lại qua Pillow
      để bóc tách sạch metadata EXIF / script ẩn.
    """
    thong_tin_kem = validate_and_prepare_vault_file(uploaded_file)
    _, duoi_tep = os.path.splitext(thong_tin_kem["original_filename"])
    duoi_tep = duoi_tep.lower()
    if duoi_tep in _IMAGE_EXTENSIONS:
        thong_tin_kem["content_file"].seek(0)
        byte_tho = thong_tin_kem["content_file"].read()
        try:
            phep_thu = Image.open(io.BytesIO(byte_tho))
            phep_thu.verify()
            anh = Image.open(io.BytesIO(byte_tho))
            bang_dinh_dang = {
                ".png": ("PNG", "image/png"),
                ".jpg": ("JPEG", "image/jpeg"),
                ".jpeg": ("JPEG", "image/jpeg"),
                ".webp": ("WEBP", "image/webp"),
            }
            dinh_dang_anh, loai_tep_chuan = bang_dinh_dang[duoi_tep]
            if dinh_dang_anh == "JPEG" and anh.mode not in ("RGB", "L"):
                anh = anh.convert("RGB")
            elif dinh_dang_anh in ("PNG", "WEBP") and anh.mode == "P":
                anh = anh.convert("RGBA")

            vung_dem_ra = io.BytesIO()
            anh.save(vung_dem_ra, format=dinh_dang_anh)
            du_lieu_sach = vung_dem_ra.getvalue()
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise GovernanceError(
                "Hình ảnh đính kèm bị hỏng hoặc không đúng định dạng ảnh thực tế."
            ) from exc

        ten_an_toan = f"{uuid.uuid4().hex}{duoi_tep}"
        thong_tin_kem["storage_name"] = ten_an_toan
        thong_tin_kem["content_file"] = ContentFile(du_lieu_sach, name=ten_an_toan)
        thong_tin_kem["content_type"] = loai_tep_chuan
        thong_tin_kem["file_size"] = len(du_lieu_sach)
        thong_tin_kem["checksum_sha256"] = hashlib.sha256(du_lieu_sach).hexdigest()
        thong_tin_kem["attachment_type"] = SocialAttachmentType.IMAGE
    else:
        thong_tin_kem["attachment_type"] = SocialAttachmentType.FILE
    return thong_tin_kem


def parse_music_track_url(raw_url: str) -> tuple[str, str, str]:
    """
    Phân tích URL âm nhạc hoàn toàn ngoại tuyến (`SEC-05` — zero outbound HTTP fetch!).
    Trả về `(clean_url, provider, external_track_id)`.
    """
    dia_chi_sach = _validate_safe_external_url(raw_url, field_label="Đường dẫn bài hát")
    if not dia_chi_sach:
        raise GovernanceError("Vui lòng nhập đường dẫn bài hát hợp lệ.")

    da_phan_tich = urlparse(dia_chi_sach)
    may_chu = (da_phan_tich.hostname or "").lower()
    duong_dan = da_phan_tich.path or ""

    # 1. YouTube và YouTube Music
    if may_chu in (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
    ):
        ma_video = ""
        if may_chu == "youtu.be":
            doan = duong_dan.strip("/").split("/")[0] if duong_dan.strip("/") else ""
            ma_video = doan
        else:
            qs = parse_qs(da_phan_tich.query)
            if qs.get("v"):
                ma_video = qs["v"][0]
            elif duong_dan.startswith("/shorts/") or duong_dan.startswith("/embed/"):
                ds_phan = [p for p in duong_dan.split("/") if p]
                if len(ds_phan) >= 2:
                    ma_video = ds_phan[1]
        if not _SAFE_YT_ID_RE.fullmatch(ma_video):
            ma_video = ""
        return dia_chi_sach, MusicProvider.YOUTUBE, ma_video

    # 2. Spotify
    if may_chu in ("open.spotify.com", "spotify.link"):
        id_loai_ve = ""
        ds_phan = [p for p in duong_dan.split("/") if p]
        if "track" in ds_phan:
            chi_so = ds_phan.index("track")
            if chi_so + 1 < len(ds_phan):
                ung_vien = ds_phan[chi_so + 1]
                if _SAFE_SPOTIFY_ID_RE.fullmatch(ung_vien):
                    id_loai_ve = ung_vien
        return dia_chi_sach, MusicProvider.SPOTIFY, id_loai_ve

    # 3. SoundCloud
    if may_chu in ("soundcloud.com", "www.soundcloud.com", "m.soundcloud.com", "on.soundcloud.com"):
        duong_dan_ngan = duong_dan.strip("/")[:80]
        return dia_chi_sach, MusicProvider.SOUNDCLOUD, duong_dan_ngan

    return dia_chi_sach, MusicProvider.EXTERNAL, ""


def build_safe_embed_info(provider: str, external_track_id: str) -> dict:
    """Sinh dữ liệu nhúng an toàn (chỉ cho YouTube/Spotify ID đã khớp regex chuẩn)."""
    if provider == MusicProvider.YOUTUBE and _SAFE_YT_ID_RE.fullmatch(external_track_id or ""):
        return {
            "can_embed": True,
            "kind": "YOUTUBE",
            "embed_url": f"https://www.youtube-nocookie.com/embed/{external_track_id}",
        }
    if provider == MusicProvider.SPOTIFY and _SAFE_SPOTIFY_ID_RE.fullmatch(external_track_id or ""):
        return {
            "can_embed": True,
            "kind": "SPOTIFY",
            "embed_url": f"https://open.spotify.com/embed/track/{external_track_id}",
        }
    return {"can_embed": False, "kind": provider, "embed_url": ""}


def _assert_not_advisor(actor: User, msg: str = "Cố vấn chỉ có quyền Xem giám sát."):
    if _is_pure_advisor(actor):
        raise PermissionDenied(msg)


# ---------------------------------------------------------------------------
# 1. MẠNG XÃ HỘI NỘI BỘ (`WF19`, `PA-05`, `INV-04`)
# ---------------------------------------------------------------------------
def can_moderate_post(actor: User, post: SocialPost, *, _preloaded=None) -> bool:
    """
    Phân quyền kiểm duyệt MXH theo đúng phạm vi (`WF19`):
    - Cố vấn (`INV-04`): False.
    - Bài `PERSONAL` hoặc `CUSTOM_GROUP`: False đối với MỌI cán bộ / Admin Server.
    - Bài `DEPARTMENT`: chỉ người có quyền `dept.post.moderate` tại ĐÚNG `post.department`.
    - Bài `CLUB`: chỉ người có quyền `club.social.moderate` (Chủ nhiệm, Admin Server, Phó CN mảng Sự kiện/Truyền thông).
    """
    if not _is_active_club_actor(actor, _preloaded=_preloaded) or _is_pure_advisor(actor, _preloaded=_preloaded):
        return False
    if post.is_deleted:
        return False
    if post.visibility in (SocialPostVisibility.PERSONAL, SocialPostVisibility.CUSTOM_GROUP):
        return False
    if post.visibility == SocialPostVisibility.DEPARTMENT:
        if post.department_id is None:
            return False
        return PermissionEngine.authorize(
            actor, "dept.post.moderate", department=post.department, _preloaded=_preloaded
        )
    if post.visibility == SocialPostVisibility.CLUB:
        return PermissionEngine.authorize(actor, "club.social.moderate", _preloaded=_preloaded)
    return False


def can_view_post(actor: User, post: SocialPost, *, _preloaded=None) -> bool:
    """
    Kiểm tra quyền xem một bài viết MXH (`WF19`, `PA-05`):
    - Chỉ Thành viên chính thức `ACTIVE`, Ban Điều hành hoặc Cố vấn (`INV-04`) mới được truy cập.
    - Bài `PERSONAL`: DUY NHẤT tác giả.
    - Bài `CUSTOM_GROUP`: tác giả hoặc người nằm trong danh sách `SocialPostAudienceMember`.
    - Bài `DEPARTMENT`: tác giả, thành viên đang `ACTIVE` của Ban đó, hoặc kiểm duyệt viên Ban đó
      (chặn thành viên/Trưởng ban của Ban khác không sinh hoạt tại Ban sở hữu).
    - Bài `CLUB`: toàn thể thành viên/cán bộ/cố vấn CLB đang hoạt động.
    - Nếu `moderation_status != PUBLISHED`: chỉ tác giả hoặc kiểm duyệt viên hợp lệ của phạm vi đó thấy được.
    """
    if not _is_active_club_actor(actor, _preloaded=_preloaded):
        return False
    if post.is_deleted:
        return False

    dung_pham_vi = False
    if post.visibility == SocialPostVisibility.PERSONAL:
        dung_pham_vi = post.author_id == actor.id
    elif post.visibility == SocialPostVisibility.CUSTOM_GROUP:
        if post.author_id == actor.id:
            dung_pham_vi = True
        else:
            dung_pham_vi = SocialPostAudienceMember.objects.filter(
                post=post, user=actor
            ).exists()
    elif post.visibility == SocialPostVisibility.DEPARTMENT:
        if post.department_id is None:
            dung_pham_vi = False
        elif post.author_id == actor.id:
            dung_pham_vi = True
        elif post.department_id in (_preloaded["active_dept_ids"] if _preloaded is not None else PermissionEngine.get_active_department_ids(actor)):
            dung_pham_vi = True
        elif can_moderate_post(actor, post, _preloaded=_preloaded):
            dung_pham_vi = True
    elif post.visibility == SocialPostVisibility.CLUB:
        dung_pham_vi = True

    if not dung_pham_vi:
        return False

    if post.moderation_status != SocialModerationStatus.PUBLISHED:
        return post.author_id == actor.id or can_moderate_post(actor, post, _preloaded=_preloaded)
    return True


def serialize_post_for_viewer(actor: User, post: SocialPost, *, _preloaded=None) -> dict:
    """
    Chuẩn hoá dữ liệu bài đăng cho UI / REST API, thực thi nghiêm ngặt `PA-05`:
    Khi bài viết có `shared_post`, đánh giá `can_view_post(actor, post.shared_post)` độc lập.
    Nếu người xem không có quyền xem bài gốc -> che hoàn toàn nội dung & tệp gốc!
    """
    truy_van_cam_xuc = list(post.reactions.all())
    so_cam_xuc: dict[str, int] = {}
    cam_xuc_cua_toi = None
    for rx in truy_van_cam_xuc:
        so_cam_xuc[rx.reaction_type] = so_cam_xuc.get(rx.reaction_type, 0) + 1
        if rx.user_id == actor.id:
            cam_xuc_cua_toi = rx.reaction_type

    ds_binh_luan = getattr(post, "visible_comments", None)
    if ds_binh_luan is None:
        ds_binh_luan = list(
            post.comments.filter(is_deleted=False).select_related("author")
            .prefetch_related("mentioned_users", "reactions")
        )
    bang_binh_luan: dict[int, dict] = {}
    binh_luan_goc: list[dict] = []
    for c in ds_binh_luan:
        cam_xuc_binh_luan: dict[str, int] = {}
        cam_xuc_binh_luan_cua_toi = None
        for rx in c.reactions.all():
            cam_xuc_binh_luan[rx.reaction_type] = cam_xuc_binh_luan.get(rx.reaction_type, 0) + 1
            if rx.user_id == actor.id:
                cam_xuc_binh_luan_cua_toi = rx.reaction_type
        nut = {
            "id": c.id,
            "author_id": c.author_id,
            "author_name": c.author.public_name,
            "author_avatar": c.author.avatar.url if c.author.avatar else "",
            "content": c.content,
            "parent_id": c.parent_id,
            "mentioned_usernames": [u.username for u in c.mentioned_users.all()],
            "reaction_counts": cam_xuc_binh_luan,
            "my_reaction": cam_xuc_binh_luan_cua_toi,
            "created_at": c.created_at,
            "replies": [],
        }
        bang_binh_luan[c.id] = nut

    for c in ds_binh_luan:
        nut = bang_binh_luan[c.id]
        if c.parent_id and c.parent_id in bang_binh_luan:
            bang_binh_luan[c.parent_id]["replies"].append(nut)
        else:
            binh_luan_goc.append(nut)

    ds_dinh_kem = [
        {
            "id": diem_danh.id,
            "attachment_type": diem_danh.attachment_type,
            "original_filename": diem_danh.original_filename,
            "content_type": diem_danh.content_type,
            "file_size": diem_danh.file_size,
        }
        for diem_danh in post.attachments.all()
    ]

    # PA-05: Kiểm tra kép bài gốc được chia sẻ!
    du_lieu_bai_chia_se = None
    bai_chia_se_bi_han_che = False
    cho_trong_bai_chia_se = ""
    if post.shared_post_id is not None:
        ban_goc = post.shared_post
        if ban_goc is not None and can_view_post(actor, ban_goc, _preloaded=_preloaded):
            du_lieu_bai_chia_se = {
                "id": ban_goc.id,
                "author_id": ban_goc.author_id,
                "author_name": ban_goc.author.public_name,
                "visibility": ban_goc.visibility,
                "visibility_label": ban_goc.get_visibility_display(),
                "department_name": ban_goc.department.name if ban_goc.department_id else None,
                "content": ban_goc.content,
                "link_url": ban_goc.link_url,
                "created_at": ban_goc.created_at,
                "attachments": [
                    {
                        "id": diem_danh.id,
                        "attachment_type": diem_danh.attachment_type,
                        "original_filename": diem_danh.original_filename,
                        "file_size": diem_danh.file_size,
                    }
                    for diem_danh in ban_goc.attachments.all()
                ],
            }
        else:
            bai_chia_se_bi_han_che = True
            cho_trong_bai_chia_se = "Nội dung gốc thuộc phạm vi giới hạn hoặc không còn tồn tại."

    la_co_van_mau = _is_pure_advisor(actor, _preloaded=_preloaded)
    duoc_kiem_duyet = can_moderate_post(actor, post, _preloaded=_preloaded)
    return {
        "post": post,
        "id": post.id,
        "author_id": post.author_id,
        "author_name": post.author.public_name,
        "author_username": post.author.username,
        "author_avatar": post.author.avatar.url if post.author.avatar else "",
        "visibility": post.visibility,
        "visibility_label": post.get_visibility_display(),
        "department": {
            "id": post.department_id,
            "name": post.department.name,
            "slug": post.department.slug,
        }
        if post.department_id
        else None,
        "content": post.content,
        "link_url": post.link_url,
        "moderation_status": post.moderation_status,
        "moderation_status_label": post.get_moderation_status_display(),
        "attachments": ds_dinh_kem,
        "reaction_counts": so_cam_xuc,
        "reaction_total": len(truy_van_cam_xuc),
        "my_reaction": cam_xuc_cua_toi,
        "comments": binh_luan_goc,
        "comment_count": len(ds_binh_luan),
        "shared_post_id": post.shared_post_id,
        "shared_post_data": du_lieu_bai_chia_se,
        "shared_post_restricted": bai_chia_se_bi_han_che,
        "shared_post_placeholder": cho_trong_bai_chia_se,
        "can_interact": not la_co_van_mau,
        "can_delete": (not la_co_van_mau) and (post.author_id == actor.id or duoc_kiem_duyet),
        "can_moderate": duoc_kiem_duyet,
        "can_report": (
            (not la_co_van_mau)
            and (post.author_id != actor.id)
            and post.visibility in (SocialPostVisibility.CLUB, SocialPostVisibility.DEPARTMENT)
            and post.moderation_status == SocialModerationStatus.PUBLISHED
        ),
        "can_share": (not la_co_van_mau) and post.visibility != SocialPostVisibility.PERSONAL,
        "created_at": post.created_at,
    }


def list_visible_posts(
    actor: User,
    *,
    scope: str = "ALL",
    department: Department | None = None,
    limit: int = 50,
    _preloaded=None,
) -> list[dict]:
    """Two-phase feed: truy vấn ứng viên thô rồi lọc tuyệt đối qua `can_view_post` tại Backend."""
    if _preloaded is None:
        _preloaded = PermissionEngine.preload_actor_permissions(actor)
    if not _is_active_club_actor(actor, _preloaded=_preloaded):
        raise PermissionDenied("Bạn không có quyền truy cập Mạng xã hội nội bộ CLB.")

    qs = (
        SocialPost.objects.filter(is_deleted=False)
        .select_related("author", "department", "shared_post__author", "shared_post__department")
        .prefetch_related(
            "attachments",
            "reactions",
            Prefetch(
                "comments",
                queryset=SocialComment.objects.filter(is_deleted=False).select_related("author")
                .prefetch_related("mentioned_users", "reactions"),
                to_attr="visible_comments",
            ),
            "audience_members",
            "shared_post__attachments",
        )
    )
    if scope == "CLUB":
        qs = qs.filter(visibility=SocialPostVisibility.CLUB)
    elif scope == "PERSONAL":
        qs = qs.filter(visibility=SocialPostVisibility.PERSONAL, author=actor)
    elif scope == "CUSTOM":
        qs = qs.filter(visibility=SocialPostVisibility.CUSTOM_GROUP)
    elif scope == "DEPARTMENT" and department is not None:
        qs = qs.filter(visibility=SocialPostVisibility.DEPARTMENT, department=department)
    elif scope == "MY_DEPTS":
        ds_ma_cua_toi = _preloaded["active_dept_ids"]
        qs = qs.filter(visibility=SocialPostVisibility.DEPARTMENT, department_id__in=ds_ma_cua_toi)

    nhin_thay: list[dict] = []
    for p in qs.order_by("-created_at", "-id")[:200]:
        if can_view_post(actor, p, _preloaded=_preloaded):
            nhin_thay.append(serialize_post_for_viewer(actor, p, _preloaded=_preloaded))
            if len(nhin_thay) >= limit:
                break
    return nhin_thay


@transaction.atomic
def create_social_post(
    actor: User,
    *,
    content: str = "",
    visibility: str = SocialPostVisibility.CLUB,
    department: Department | None = None,
    audience_users: list[User] | None = None,
    shared_post: SocialPost | None = None,
    link_url: str = "",
    attachments: list | None = None,
) -> SocialPost:
    """Đăng bài: kiểm tra tư cách, phạm vi hiển thị, liên kết và tệp trước khi lưu.
    Muốn đăng trong Ban thì phải thuộc Ban đó; bài đang để riêng tư thì không chia sẻ lại được.
    """
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Chỉ thành viên chính thức CLB KMG mới được đăng bài.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể đăng bài.")

    pham_vi_hien_thi_hop_le = {c[0] for c in SocialPostVisibility.choices}
    if visibility not in pham_vi_hien_thi_hop_le:
        raise GovernanceError("Phạm vi hiển thị bài viết không hợp lệ.")

    noi_dung_sach = (content or "").strip()
    lien_ket_sach = _validate_safe_external_url(link_url, field_label="Liên kết tham khảo")
    ds_tep_tai_len = [f for f in (attachments or []) if f is not None]

    if shared_post is not None:
        if not can_view_post(actor, shared_post):
            raise PermissionDenied("Bạn không có quyền xem hoặc chia sẻ bài viết gốc này.")
        if shared_post.visibility == SocialPostVisibility.PERSONAL:
            raise GovernanceError("Không thể chia sẻ bài viết đang ở chế độ Riêng tư cá nhân.")

    if not noi_dung_sach and not ds_tep_tai_len and not lien_ket_sach and shared_post is None:
        raise GovernanceError("Bài viết phải có nội dung, tệp đính kèm, liên kết hoặc bài chia sẻ.")

    ban_cua_bai_dang = None
    if visibility == SocialPostVisibility.DEPARTMENT:
        if department is None:
            raise GovernanceError("Bài viết phạm vi Nội bộ Ban bắt buộc phải chọn Ban.")
        ban_dang_hoat_dong = PermissionEngine.get_active_department_ids(actor)
        if not (
            department.id in ban_dang_hoat_dong
            or PermissionEngine.authorize(actor, "dept.post.moderate", department=department)
        ):
            raise PermissionDenied(f"Bạn không thuộc {department.name} để đăng bài vào Ban này.")
        ban_cua_bai_dang = department

    tep_da_chuan_bi = [validate_and_prepare_social_attachment(f) for f in ds_tep_tai_len]

    bai_dang = SocialPost.objects.create(
        author=actor,
        department=ban_cua_bai_dang,
        visibility=visibility,
        content=noi_dung_sach[:5000],
        shared_post=shared_post,
        link_url=lien_ket_sach[:300],
        moderation_status=SocialModerationStatus.PUBLISHED,
    )

    if visibility == SocialPostVisibility.CUSTOM_GROUP:
        thanh_vien_can_them = [
            u
            for u in (audience_users or [])
            if u.pk != actor.pk and _is_active_club_actor(u)
        ]
        SocialPostAudienceMember.objects.bulk_create(
            [SocialPostAudienceMember(post=bai_dang, user=u) for u in thanh_vien_can_them],
            ignore_conflicts=True,
        )

    for pf in tep_da_chuan_bi:
        SocialPostAttachment.objects.create(
            post=bai_dang,
            attachment_type=pf["attachment_type"],
            file=pf["content_file"],
            original_filename=pf["original_filename"],
            content_type=pf["content_type"],
            file_size=pf["file_size"],
            checksum_sha256=pf["checksum_sha256"],
        )

    if shared_post is not None and shared_post.author_id != actor.id:
        Notification.objects.create(
            user=shared_post.author,
            kind=NotificationKind.SOCIAL_INTERACTION,
            title=f"{actor.public_name} đã chia sẻ bài viết của bạn"[:120],
            message=f"Bài viết #{shared_post.id} vừa được chia sẻ ở phạm vi {bai_dang.get_visibility_display()}."[:255],
            url=f"/workspace/mang-xa-hoi/bai/{bai_dang.id}/"[:255],
        )
    return bai_dang


@transaction.atomic
def soft_delete_social_post(actor: User, post: SocialPost) -> SocialPost:
    """Xóa mềm bài đăng: bài biến mất với người dùng nhưng còn trong cơ sở dữ liệu để kiểm tra khi cần."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền truy cập Mạng xã hội.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if post.is_deleted:
        raise GovernanceError("Bài viết này đã bị xoá trước đó.")
    if post.author_id != actor.id and not can_moderate_post(actor, post):
        raise PermissionDenied("Bạn không có quyền xoá bài viết này.")

    post.is_deleted = True
    post.deleted_at = timezone.now()
    post.save(update_fields=["is_deleted", "deleted_at", "updated_at"])
    AuditLog.write(actor, "Xoá bài viết MXH nội bộ", f"Bài viết {post.id}, {post.get_visibility_display()}")
    return post


@transaction.atomic
def add_social_comment(
    actor: User,
    post: SocialPost,
    *,
    content: str,
    parent_comment: SocialComment | None = None,
) -> SocialComment:
    """Thêm bình luận và báo cho tác giả cùng người được nhắc tên.
    Người được nhắc chỉ nhận thông báo khi họ thật sự xem được bài.
    """
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Chỉ thành viên CLB đang hoạt động mới được bình luận.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể bình luận.")
    if not can_view_post(actor, post):
        raise PermissionDenied("Bạn không có quyền xem hoặc bình luận bài viết này.")

    van_ban_sach = (content or "").strip()
    if not van_ban_sach:
        raise GovernanceError("Vui lòng nhập nội dung bình luận.")

    if parent_comment is not None and (parent_comment.post_id != post.id or parent_comment.is_deleted):
        raise GovernanceError("Bình luận gốc được trả lời không hợp lệ.")

    binh_luan = SocialComment.objects.create(
        post=post,
        author=actor,
        parent=parent_comment,
        content=van_ban_sach[:2000],
    )

    ten_duoc_nhac = {m.lower() for m in _MENTION_RE.findall(van_ban_sach)}
    nguoi_duoc_nhac = []
    if ten_duoc_nhac:
        for ung_vien in User.objects.filter(username__in=ten_duoc_nhac, is_locked=False):
            if ung_vien.pk != actor.id and _is_active_club_actor(ung_vien):
                # Chỉ nhắc @mention nếu người được nhắc thực sự xem được bài viết
                if can_view_post(ung_vien, post):
                    nguoi_duoc_nhac.append(ung_vien)
        if nguoi_duoc_nhac:
            binh_luan.mentioned_users.set(nguoi_duoc_nhac)

    ma_da_bao = {actor.id}
    if post.author_id != actor.id and post.author_id not in ma_da_bao:
        Notification.objects.create(
            user=post.author,
            kind=NotificationKind.SOCIAL_INTERACTION,
            title=f"{actor.public_name} đã bình luận bài viết của bạn"[:120],
            message=van_ban_sach[:180],
            url=f"/workspace/mang-xa-hoi/bai/{post.id}/"[:255],
        )
        ma_da_bao.add(post.author_id)

    for mu in nguoi_duoc_nhac:
        if mu.id not in ma_da_bao:
            Notification.objects.create(
                user=mu,
                kind=NotificationKind.SOCIAL_INTERACTION,
                title=f"{actor.public_name} đã nhắc tới bạn trong bình luận"[:120],
                message=van_ban_sach[:180],
                url=f"/workspace/mang-xa-hoi/bai/{post.id}/"[:255],
            )
            ma_da_bao.add(mu.id)

    return binh_luan


@transaction.atomic
def toggle_social_reaction(
    actor: User,
    *,
    reaction_type: str = SocialReactionType.LIKE,
    post: SocialPost | None = None,
    comment: SocialComment | None = None,
) -> dict:
    """Bật, đổi hoặc bỏ cảm xúc trên đúng một bài hoặc một bình luận."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Chỉ thành viên CLB đang hoạt động mới được thả cảm xúc.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể thả cảm xúc.")
    if (post is None) == (comment is None):
        raise GovernanceError("Cần chỉ định đúng 1 bài viết HOẶC 1 bình luận.")
    if reaction_type not in {c[0] for c in SocialReactionType.choices}:
        raise GovernanceError("Loại cảm xúc không hợp lệ.")

    bai_dich = post if post is not None else comment.post
    if not can_view_post(actor, bai_dich):
        raise PermissionDenied("Bạn không có quyền truy cập bài viết này.")

    tham_so_loc = {"user": actor, "post": post} if post is not None else {"user": actor, "comment": comment}
    da_co = SocialReaction.objects.filter(**tham_so_loc).first()
    if da_co is not None:
        if da_co.reaction_type == reaction_type:
            da_co.delete()
            return {"active": False, "reaction_type": None}
        da_co.reaction_type = reaction_type
        da_co.save(update_fields=["reaction_type"])
        return {"active": True, "reaction_type": reaction_type}

    SocialReaction.objects.create(
        post=post,
        comment=comment,
        user=actor,
        reaction_type=reaction_type,
    )
    return {"active": True, "reaction_type": reaction_type}


@transaction.atomic
def report_social_post(actor: User, post: SocialPost, reason: str) -> SocialReport:
    """Báo cáo bài vi phạm; mỗi người chỉ có một báo cáo đang chờ cho mỗi bài và không báo cáo bài của mình."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Chỉ thành viên CLB mới có quyền gửi báo cáo.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể báo cáo.")
    if not can_view_post(actor, post):
        raise PermissionDenied("Bạn không có quyền xem bài viết này.")
    if post.visibility not in (SocialPostVisibility.CLUB, SocialPostVisibility.DEPARTMENT):
        raise GovernanceError("Chỉ có thể báo cáo bài viết thuộc phạm vi Ban hoặc Toàn CLB.")
    if post.author_id == actor.id:
        raise GovernanceError("Bạn không thể tự báo cáo bài viết của chính mình.")

    ly_do_sach = (reason or "").strip()
    if not ly_do_sach:
        raise GovernanceError("Vui lòng nêu rõ lý do báo cáo bài viết.")

    if SocialReport.objects.filter(
        post=post, reporter=actor, status=SocialReportStatus.OPEN
    ).exists():
        raise GovernanceError("Bạn đã gửi báo cáo cho bài viết này và đang chờ xử lý.")

    bao_cao_bai_dang = SocialReport.objects.create(
        post=post,
        reporter=actor,
        reason=ly_do_sach[:1000],
    )
    AuditLog.write(actor, "Báo cáo bài viết MXH", f"Bài viết {post.id}", ly_do_sach[:120])
    return bao_cao_bai_dang


def get_moderation_queue(actor: User) -> list[SocialReport]:
    """
    Hàng đợi kiểm duyệt theo đúng phạm vi (`WF19`):
    - Cố vấn (`INV-04`) bị chặn `403`.
    - Chỉ trả về các báo cáo mà `can_moderate_post(actor, report.post)` là `True`.
    - Bài `PERSONAL`, `CUSTOM_GROUP`, hoặc của Ban khác TUYỆT ĐỐI KHÔNG bao giờ xuất hiện!
    """
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền truy cập hàng đợi kiểm duyệt.")

    duoc_kiem_duyet_noi_nao_do = PermissionEngine.authorize(actor, "club.social.moderate") or any(
        PermissionEngine.authorize(actor, "dept.post.moderate", department=d)
        for d in Department.objects.filter(is_active=True)
    )
    if not duoc_kiem_duyet_noi_nao_do:
        raise PermissionDenied("Bạn không có quyền kiểm duyệt bài viết MXH.")

    ds_ung_vien = (
        SocialReport.objects.select_related("post__author", "post__department", "reporter")
        .filter(status=SocialReportStatus.OPEN, post__is_deleted=False)
        .order_by("-created_at", "-id")
    )
    return [r for r in ds_ung_vien if can_moderate_post(actor, r.post)]


@transaction.atomic
def moderate_social_post(
    actor: User,
    post: SocialPost,
    *,
    action: str,
    note: str = "",
    report: SocialReport | None = None,
) -> SocialModerationLog:
    """Kiểm duyệt: ẩn, khôi phục, giữ lại hoặc bác báo cáo, đồng thời đóng các báo cáo liên quan.
    Người kiểm duyệt không được tự gỡ báo cáo trên bài của chính mình.
    """
    if not can_moderate_post(actor, post):
        raise PermissionDenied("Bạn không có quyền kiểm duyệt bài viết trong phạm vi này.")
    if action not in {c[0] for c in SocialModerationAction.choices}:
        raise GovernanceError("Hành động kiểm duyệt không hợp lệ.")
    if post.author_id == actor.id and action in (
        SocialModerationAction.KEEP,
        SocialModerationAction.DISMISS,
        SocialModerationAction.RESTORE,
    ):
        raise PermissionDenied("Không thể tự bác bỏ báo cáo hoặc tự khôi phục bài viết của chính mình.")

    ghi_chu_sach = (note or "").strip()[:255]
    bay_gio = timezone.now()

    if action == SocialModerationAction.HIDE:
        post.moderation_status = SocialModerationStatus.HIDDEN
        post.save(update_fields=["moderation_status", "updated_at"])
        trang_thai_bao_cao = SocialReportStatus.RESOLVED_HIDDEN
    elif action == SocialModerationAction.RESTORE:
        post.moderation_status = SocialModerationStatus.PUBLISHED
        post.save(update_fields=["moderation_status", "updated_at"])
        trang_thai_bao_cao = SocialReportStatus.RESOLVED_KEPT
    elif action == SocialModerationAction.KEEP:
        post.moderation_status = SocialModerationStatus.PUBLISHED
        post.save(update_fields=["moderation_status", "updated_at"])
        trang_thai_bao_cao = SocialReportStatus.RESOLVED_KEPT
    else:  # DISMISS: bỏ qua báo cáo
        trang_thai_bao_cao = SocialReportStatus.DISMISSED

    if report is not None and report.post_id != post.id:
        raise GovernanceError("Báo cáo không thuộc bài viết này.")

    bao_cao_ve_muc = (
        SocialReport.objects.filter(pk=report.pk, status=SocialReportStatus.OPEN)
        if report is not None
        else SocialReport.objects.filter(post=post, status=SocialReportStatus.OPEN)
    )
    bao_cao_ve_muc.update(
        status=trang_thai_bao_cao,
        handled_by=actor,
        resolution_note=ghi_chu_sach,
        resolved_at=bay_gio,
    )

    dong_nhat_ky = SocialModerationLog.objects.create(
        post=post,
        report=report,
        actor=actor,
        action=action,
        note=ghi_chu_sach,
    )
    AuditLog.write(
        actor,
        f"Kiểm duyệt MXH: {dong_nhat_ky.get_action_display()}",
        f"Bài viết {post.id}, {post.get_visibility_display()}",
        ghi_chu_sach,
    )
    if post.author_id != actor.id and action in (SocialModerationAction.HIDE, SocialModerationAction.RESTORE):
        Notification.objects.create(
            user=post.author,
            kind=NotificationKind.SOCIAL_INTERACTION,
            title=f"Bài viết #{post.id} đã được {dong_nhat_ky.get_action_display().lower()}"[:120],
            message=(ghi_chu_sach or "Ban quản trị nội bộ vừa xử lý bài viết của bạn.")[:255],
            url=f"/workspace/mang-xa-hoi/bai/{post.id}/"[:255],
        )
    return dong_nhat_ky


# ---------------------------------------------------------------------------
# 2. NHẮN TIN NỘI BỘ BẢO MẬT AES-256-GCM (`WF21`, `INV-05`, `BE-07`, `PA-02`)
# ---------------------------------------------------------------------------
def can_access_conversation(actor: User, conversation: Conversation) -> bool:
    """
    Kiểm tra bất biến `INV-05` (`Zero-Admin-Read`):
    Chỉ người dùng ĐANG là `ConversationMember(left_at IS NULL)` và có tư cách hoạt động hợp lệ
    mới được truy cập. Chủ nhiệm, Phó CN, Trưởng ban, Cố vấn, Admin Server ĐỀU bị `403` nếu
    không phải thành viên phòng chat!
    """
    if not _is_active_club_actor(actor):
        return False
    return ConversationMember.objects.filter(
        conversation=conversation,
        user=actor,
        left_at__isnull=True,
    ).exists()


def _sync_member_into_conversation(
    conv: Conversation,
    user: User,
    *,
    role: str = ConversationMemberRole.MEMBER,
) -> ConversationMember:
    """Đưa người dùng vào hội thoại; người từng rời đi thì mở lại tư cách cũ thay vì tạo dòng mới."""
    cm, moi_tao = ConversationMember.objects.get_or_create(
        conversation=conv,
        user=user,
        defaults={"member_role": role},
    )
    if not moi_tao and cm.left_at is not None:
        cm.left_at = None
        cm.save(update_fields=["left_at"])
    return cm


@transaction.atomic
def ensure_club_conversation(created_by: User | None = None) -> Conversation:
    """Bảo đảm có phòng chung toàn CLB và mọi thành viên đang sinh hoạt đều ở trong phòng."""
    hoi_thoai = Conversation.objects.select_for_update().filter(
        channel_scope_key="CLUB_WIDE"
    ).first()
    if hoi_thoai is None:
        hoi_thoai = Conversation.objects.create(
            conv_type=ConversationType.CLUB_WIDE,
            title="Kênh chung Toàn CLB KMG",
            channel_scope_key="CLUB_WIDE",
            encrypted_dek=generate_wrapped_dek(),
            created_by=created_by,
        )
    nguoi_dung_dang_sinh_hoat = User.objects.filter(
        club_membership__status=ClubMembershipStatus.ACTIVE,
        is_locked=False,
    ).filter(
        department_memberships__status=DeptMembershipStatus.ACTIVE
    ).distinct()
    for u in nguoi_dung_dang_sinh_hoat:
        if not _is_pure_advisor(u):
            _sync_member_into_conversation(hoi_thoai, u)
    return hoi_thoai


@transaction.atomic
def ensure_department_conversation(
    department: Department,
    *,
    created_by: User | None = None,
) -> Conversation:
    """Bảo đảm mỗi Ban có một phòng riêng gồm các thành viên đang sinh hoạt của Ban."""
    khoa_pham_vi = f"DEPT:{department.id}"
    hoi_thoai = Conversation.objects.select_for_update().filter(
        channel_scope_key=khoa_pham_vi
    ).first()
    if hoi_thoai is None:
        hoi_thoai = Conversation.objects.create(
            conv_type=ConversationType.DEPARTMENT,
            title=f"Kênh nội bộ {department.name}",
            department=department,
            channel_scope_key=khoa_pham_vi,
            encrypted_dek=generate_wrapped_dek(),
            created_by=created_by,
        )
    nguoi_dang_o_ban = User.objects.filter(
        department_memberships__department=department,
        department_memberships__status=DeptMembershipStatus.ACTIVE,
        club_membership__status=ClubMembershipStatus.ACTIVE,
        is_locked=False,
    ).distinct()
    for u in nguoi_dang_o_ban:
        if not _is_pure_advisor(u):
            _sync_member_into_conversation(hoi_thoai, u)
    return hoi_thoai


@transaction.atomic
def get_or_create_direct_conversation(actor: User, other_user: User) -> Conversation:
    """Lấy hoặc tạo hội thoại riêng giữa hai người.
    Khóa cặp luôn xếp theo mã nhỏ trước, nên hai người cùng bấm một lúc vẫn chỉ có một phòng.
    """
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền sử dụng Nhắn tin nội bộ.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể nhắn tin.")
    if actor.id == other_user.id:
        raise GovernanceError("Không thể tạo hội thoại 1-1 với chính bản thân mình.")
    if not _is_active_club_actor(other_user) or _is_pure_advisor(other_user):
        raise GovernanceError("Người nhận hiện không ở trạng thái thành viên hoạt động của CLB.")

    lo, hi = sorted([actor.id, other_user.id])
    khoa_cap = f"{lo}:{hi}"
    hoi_thoai = Conversation.objects.filter(direct_pair_key=khoa_cap).first()
    if hoi_thoai is None:
        try:
            with transaction.atomic():
                hoi_thoai = Conversation.objects.create(
                    conv_type=ConversationType.DIRECT_1ON1,
                    title="",
                    direct_pair_key=khoa_cap,
                    encrypted_dek=generate_wrapped_dek(),
                    created_by=actor,
                )
        except IntegrityError:
            hoi_thoai = Conversation.objects.get(direct_pair_key=khoa_cap)

    _sync_member_into_conversation(hoi_thoai, actor)
    _sync_member_into_conversation(hoi_thoai, other_user)
    return hoi_thoai


@transaction.atomic
def ensure_event_conversation(actor: User, club_event: ClubEventProfile) -> Conversation:
    """Phòng chat của sự kiện, dành cho người tham gia, người đề xuất và người quản lý sự kiện."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền truy cập phòng chat Sự kiện.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")

    la_nguoi_tham_gia = EventAttendance.objects.filter(
        club_event=club_event, user=actor
    ).exists()
    la_quan_ly = (
        club_event.lead_department_id is not None
        and PermissionEngine.authorize(
            actor, "dept.event.manage_internal", department=club_event.lead_department
        )
    ) or PermissionEngine.authorize(actor, "club.event.approve")
    if not (la_nguoi_tham_gia or la_quan_ly or club_event.proposed_by_id == actor.id):
        raise PermissionDenied("Bạn không thuộc danh sách tham gia hoặc điều phối sự kiện này.")

    khoa_pham_vi = f"EVENT:{club_event.id}"
    hoi_thoai = Conversation.objects.filter(channel_scope_key=khoa_pham_vi).first()
    if hoi_thoai is None:
        hoi_thoai = Conversation.objects.create(
            conv_type=ConversationType.EVENT,
            title=f"Sự kiện: {club_event.event.name}"[:140],
            club_event=club_event,
            department=club_event.lead_department,
            channel_scope_key=khoa_pham_vi,
            encrypted_dek=generate_wrapped_dek(),
            created_by=actor,
        )
    _sync_member_into_conversation(hoi_thoai, actor, role=ConversationMemberRole.OWNER if la_quan_ly else ConversationMemberRole.MEMBER)
    for diem_danh in EventAttendance.objects.select_related("user").filter(club_event=club_event):
        if _is_active_club_actor(diem_danh.user) and not _is_pure_advisor(diem_danh.user):
            _sync_member_into_conversation(hoi_thoai, diem_danh.user)
    return hoi_thoai


@transaction.atomic
def ensure_task_conversation(actor: User, task: ClubTask) -> Conversation:
    """Phòng chat của công việc, dành cho người giao, người nhận và người quản lý Ban."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền truy cập phòng chat Công việc.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")

    la_nguoi_nhan_viec = ClubTaskAssignee.objects.filter(
        task=task, user=actor, is_active=True
    ).exists()
    la_quan_ly_ban = PermissionEngine.authorize(
        actor, "dept.task.assign", department=task.department
    )
    if not (la_nguoi_nhan_viec or task.created_by_id == actor.id or la_quan_ly_ban):
        raise PermissionDenied("Bạn không tham gia hoặc phụ trách công việc này.")

    khoa_pham_vi = f"TASK:{task.id}"
    hoi_thoai = Conversation.objects.filter(channel_scope_key=khoa_pham_vi).first()
    if hoi_thoai is None:
        hoi_thoai = Conversation.objects.create(
            conv_type=ConversationType.TASK,
            title=f"Công việc: {task.title}"[:140],
            task=task,
            department=task.department,
            channel_scope_key=khoa_pham_vi,
            encrypted_dek=generate_wrapped_dek(),
            created_by=actor,
        )
    _sync_member_into_conversation(hoi_thoai, actor)
    if task.created_by and _is_active_club_actor(task.created_by) and not _is_pure_advisor(task.created_by):
        _sync_member_into_conversation(hoi_thoai, task.created_by, role=ConversationMemberRole.OWNER)
    for phan_cong in ClubTaskAssignee.objects.select_related("user").filter(task=task, is_active=True):
        if _is_active_club_actor(phan_cong.user) and not _is_pure_advisor(phan_cong.user):
            _sync_member_into_conversation(hoi_thoai, phan_cong.user)
    return hoi_thoai


@transaction.atomic
def create_custom_conversation(
    actor: User,
    *,
    title: str,
    member_users: list[User],
) -> Conversation:
    """Tạo nhóm chat tự chọn thành viên; người tạo là chủ nhóm, người không còn sinh hoạt bị bỏ qua."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Chỉ thành viên CLB đang hoạt động mới được tạo nhóm chat.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể tạo nhóm chat.")

    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Vui lòng nhập tên nhóm trò chuyện.")

    hoi_thoai = Conversation.objects.create(
        conv_type=ConversationType.CUSTOM_GROUP,
        title=tieu_de_sach[:140],
        encrypted_dek=generate_wrapped_dek(),
        created_by=actor,
    )
    _sync_member_into_conversation(hoi_thoai, actor, role=ConversationMemberRole.OWNER)
    for u in member_users:
        if u.pk != actor.id and _is_active_club_actor(u) and not _is_pure_advisor(u):
            _sync_member_into_conversation(hoi_thoai, u, role=ConversationMemberRole.MEMBER)
    AuditLog.write(actor, "Tạo nhóm chat nội bộ", tieu_de_sach[:120])
    return hoi_thoai


@transaction.atomic
def leave_conversation(actor: User, conversation: Conversation) -> ConversationMember:
    if not can_access_conversation(actor, conversation):
        raise PermissionDenied("Bạn hiện không phải thành viên của hội thoại này.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    cm = ConversationMember.objects.select_for_update().get(
        conversation=conversation, user=actor, left_at__isnull=True
    )
    cm.left_at = timezone.now()
    cm.save(update_fields=["left_at"])
    AuditLog.write(actor, "Rời hội thoại nội bộ", f"Hội thoại {conversation.id}")
    return cm


# ---------------------------------------------------------------------------
# HOOK VÒNG ĐỜI `PA-02` (Tự động rời phòng chat khi Chuyển Ban / Tạm khoá / Rời CLB)
# ---------------------------------------------------------------------------
@transaction.atomic
def sync_user_department_chat_membership(
    user: User,
    department: Department,
    *,
    joined: bool,
) -> None:
    """
    Hook `PA-02`:
    - `joined=False` (Chuyển Ban / Rời Ban): đặt `left_at = NOW()` cho user ở phòng chat Ban cũ.
    - `joined=True` (Gia nhập / Chuyển tới Ban mới): kích hoạt/nối lại tư cách phòng chat Ban mới (nếu phòng đã tồn tại hoặc tạo nếu cần).
    """
    if joined:
        if not _is_pure_advisor(user):
            hoi_thoai = ensure_department_conversation(department)
            _sync_member_into_conversation(hoi_thoai, user)
    else:
        ConversationMember.objects.filter(
            user=user,
            conversation__conv_type=ConversationType.DEPARTMENT,
            conversation__department=department,
            left_at__isnull=True,
        ).update(left_at=timezone.now())


@transaction.atomic
def sync_user_club_wide_membership(user: User, *, active: bool) -> None:
    if active:
        if not _is_pure_advisor(user):
            hoi_thoai = ensure_club_conversation()
            _sync_member_into_conversation(hoi_thoai, user)
    else:
        ConversationMember.objects.filter(
            user=user,
            conversation__conv_type=ConversationType.CLUB_WIDE,
            left_at__isnull=True,
        ).update(left_at=timezone.now())


@transaction.atomic
def leave_all_club_chats(user: User, *, include_direct: bool = False) -> int:
    """Hook `PA-02`: Tạm khoá hoặc Rời CLB -> thu hồi toàn bộ phòng chat đang tham gia."""
    qs = ConversationMember.objects.filter(user=user, left_at__isnull=True)
    if not include_direct:
        qs = qs.exclude(conversation__conv_type=ConversationType.DIRECT_1ON1)
    return qs.update(left_at=timezone.now())


@transaction.atomic
def send_chat_message(
    actor: User,
    conversation: Conversation,
    *,
    plaintext: str = "",
    attachment_file=None,
    reply_to: ChatMessage | None = None,
    client_nonce=None,
) -> ChatMessage:
    """Gửi tin nhắn: mã hóa nội dung bằng khóa riêng của phòng rồi mới lưu.
    Cùng một client_nonce thì trả lại tin đã gửi trước đó thay vì tạo tin mới.
    """
    if not can_access_conversation(actor, conversation):
        raise PermissionDenied("Bạn không phải thành viên hoạt động của hội thoại này.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể gửi tin nhắn.")

    if client_nonce:
        # Xếp hàng các lần gửi lại cùng lúc trước khi lưu tệp đính kèm hoặc báo cho người nhận.
        if not ConversationMember.objects.select_for_update().filter(
            conversation=conversation, user=actor, left_at__isnull=True
        ).first():
            raise PermissionDenied("Bạn đã rời cuộc trò chuyện.")
        truoc_day = ChatMessage.objects.filter(
            conversation=conversation, sender=actor, client_nonce=client_nonce
        ).first()
        if truoc_day:
            return truoc_day

    van_ban_sach = (plaintext or "").strip()
    da_chuan_bi = None
    if attachment_file is not None:
        da_chuan_bi = validate_and_prepare_social_attachment(attachment_file)
    if not van_ban_sach and da_chuan_bi is None:
        raise GovernanceError("Vui lòng nhập nội dung tin nhắn hoặc chọn tệp đính kèm.")

    if reply_to is not None and reply_to.conversation_id != conversation.id:
        raise GovernanceError("Tin nhắn được trả lời không thuộc hội thoại này.")

    dek = unwrap_dek(conversation.encrypted_dek)
    so_ngau_nhien_iv, ban_ma = encrypt_message_text(
        dek=dek,
        plaintext=van_ban_sach,
        conversation_id=conversation.id,
        sender_id=actor.id,
    )

    tin = ChatMessage.objects.create(
        client_nonce=client_nonce,
        conversation=conversation,
        sender=actor,
        reply_to=reply_to,
        ciphertext=ban_ma,
        iv_nonce=so_ngau_nhien_iv,
        has_attachment=da_chuan_bi is not None,
    )
    if da_chuan_bi is not None:
        ChatAttachment.objects.create(
            message=tin,
            file=da_chuan_bi["content_file"],
            original_filename=da_chuan_bi["original_filename"],
            content_type=da_chuan_bi["content_type"],
            file_size=da_chuan_bi["file_size"],
            checksum_sha256=da_chuan_bi["checksum_sha256"],
        )

    conversation.last_message_at = tin.created_at
    conversation.save(update_fields=["last_message_at"])

    ConversationMember.objects.filter(
        conversation=conversation, user=actor, left_at__isnull=True
    ).update(last_read_message_id=tin.id, last_read_at=timezone.now())

    # WF21: Thông báo ngắn gọn KHÔNG BAO GIỜ kèm nội dung plaintext tin nhắn và KHÔNG ghi AuditLog!
    ten_phong = conversation.title or conversation.get_conv_type_display()
    if conversation.conv_type == ConversationType.DIRECT_1ON1:
        ten_phong = "cuộc trò chuyện riêng"
    thanh_vien_khac = ConversationMember.objects.select_related("user").filter(
        conversation=conversation,
        left_at__isnull=True,
        is_muted=False,
    ).exclude(user=actor)
    cac_thong_bao = [
        Notification(
            user=cm.user,
            kind=NotificationKind.CHAT_MESSAGE,
            title=f"Tin nhắn mới từ {actor.public_name}"[:120],
            message=f"Bạn có tin nhắn mới trong {ten_phong}."[:255],
            url=f"/workspace/tin-nhan/{conversation.id}/"[:255],
        )
        for cm in thanh_vien_khac
        if _is_active_club_actor(cm.user)
    ]
    if cac_thong_bao:
        Notification.objects.bulk_create(cac_thong_bao)
    return tin


def list_conversations_for_user(actor: User) -> list[dict]:
    """Danh sách hội thoại của người dùng, kèm tin mới nhất, người trò chuyện và dấu chưa đọc."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền truy cập Nhắn tin nội bộ.")

    ds_tu_cach = list(
        ConversationMember.objects.select_related(
            "conversation", "conversation__department"
        )
        .filter(user=actor, left_at__isnull=True)
        .order_by("-conversation__last_message_at", "-conversation__created_at")
    )
    ds_ma_hoi_thoai = [m.conversation_id for m in ds_tu_cach]
    ma_tin_moi_nhat = list(
        ChatMessage.objects.filter(conversation_id__in=ds_ma_hoi_thoai).order_by()
        .values("conversation_id").annotate(latest_id=Max("id")).values_list("latest_id", flat=True)
    )
    tin_moi_theo_hoi_thoai = {
        ma_hoi_thoai: (ma_tin_nhan, ma_nguoi_gui)
        for ma_hoi_thoai, ma_tin_nhan, ma_nguoi_gui in ChatMessage.objects.filter(pk__in=ma_tin_moi_nhat)
        .values_list("conversation_id", "id", "sender_id")
    }
    tat_ca_ban_tro_chuyen = (
        ConversationMember.objects.select_related("user")
        .filter(conversation_id__in=ds_ma_hoi_thoai, left_at__isnull=True)
        .exclude(user=actor)
    )
    nguoi_theo_hoi_thoai: dict[int, list[User]] = {}
    for p in tat_ca_ban_tro_chuyen:
        nguoi_theo_hoi_thoai.setdefault(p.conversation_id, []).append(p.user)

    ds_muc = []
    for m in ds_tu_cach:
        c = m.conversation
        ds_ban_tro_chuyen = nguoi_theo_hoi_thoai.get(c.id, [])
        if c.conv_type == ConversationType.DIRECT_1ON1 and ds_ban_tro_chuyen:
            tieu_de_hien_thi = ds_ban_tro_chuyen[0].public_name
            nguoi_tro_chuyen = ds_ban_tro_chuyen[0]
        else:
            tieu_de_hien_thi = c.title or c.get_conv_type_display()
            nguoi_tro_chuyen = ds_ban_tro_chuyen[0] if len(ds_ban_tro_chuyen) == 1 else None

        moi_nhat = tin_moi_theo_hoi_thoai.get(c.id)
        co_tin_chua_doc = bool(
            moi_nhat
            and (m.last_read_message_id is None or moi_nhat[0] > m.last_read_message_id)
            and moi_nhat[1] != actor.id
        )
        ds_muc.append(
            {
                "conversation": c,
                "id": c.id,
                "conv_type": c.conv_type,
                "conv_type_label": c.get_conv_type_display(),
                "display_title": tieu_de_hien_thi,
                "peer_user": nguoi_tro_chuyen,
                "member_count": 1 + len(ds_ban_tro_chuyen),
                "has_unread": co_tin_chua_doc,
                "last_message_at": c.last_message_at or c.created_at,
            }
        )
    return ds_muc


def list_decrypted_messages(
    actor: User,
    conversation: Conversation,
    *,
    after_id: int | None = None,
    search_query: str = "",
    mark_read: bool = True,
    message_ids: list[int] | None = None,
) -> list[dict]:
    """Giải mã tin nhắn AES-256-GCM trong RAM CHỈ khi `can_access_conversation` == True."""
    if not can_access_conversation(actor, conversation):
        raise PermissionDenied("Bạn không có quyền đọc hội thoại này.")

    dek = unwrap_dek(conversation.encrypted_dek)
    qs = (
        ChatMessage.objects.filter(conversation=conversation)
        .select_related("sender", "reply_to__sender")
        .prefetch_related("attachments", "reactions")
        .order_by("id")
    )
    if after_id is not None:
        qs = qs.filter(id__gt=after_id)

    if message_ids is not None:
        qs = qs.filter(pk__in=message_ids)
    cac_tin_nhan = list(qs[:200])
    tu_tim_chu_thuong = (search_query or "").strip().lower()
    ket_qua = []
    ma_tin_lon_nhat = None
    bay_gio = timezone.now()

    la_co_van = _is_pure_advisor(actor)
    for tin in cac_tin_nhan:
        ma_tin_lon_nhat = tin.id
        if tin.is_recalled:
            van_ban_thuan = "[Tin nhắn đã thu hồi]"
        else:
            van_ban_thuan = decrypt_message_text(
                dek=dek,
                iv_nonce=tin.iv_nonce,
                ciphertext=tin.ciphertext,
                conversation_id=tin.conversation_id,
                sender_id=tin.sender_id,
            )

        if tu_tim_chu_thuong and tu_tim_chu_thuong not in van_ban_thuan.lower():
            continue

        dem_cam_xuc: dict[str, int] = {}
        bieu_cam_cua_toi = None
        for r in tin.reactions.all():
            dem_cam_xuc[r.emoji] = dem_cam_xuc.get(r.emoji, 0) + 1
            if r.user_id == actor.id:
                bieu_cam_cua_toi = r.emoji

        cac_diem_danh = (
            []
            if tin.is_recalled
            else [
                {
                    "id": a.id,
                    "original_filename": a.original_filename,
                    "content_type": a.content_type,
                    "file_size": a.file_size,
                    "is_image": (a.content_type or "").startswith("image/"),
                }
                for a in tin.attachments.all()
            ]
        )

        trich_tra_loi = None
        if tin.reply_to_id and tin.reply_to.conversation_id == tin.conversation_id and not tin.is_recalled:
            trich_tra_loi = {
                "id": tin.reply_to_id,
                "sender_name": tin.reply_to.sender.public_name,
                "text": "" if tin.reply_to.is_recalled else decrypt_message_text(
                    dek=dek, iv_nonce=tin.reply_to.iv_nonce, ciphertext=tin.reply_to.ciphertext,
                    conversation_id=tin.conversation_id, sender_id=tin.reply_to.sender_id,
                )[:120],
                "is_recalled": tin.reply_to.is_recalled,
            }

        ket_qua.append(
            {
                "id": tin.id,
                "sender_id": tin.sender_id,
                "sender_name": tin.sender.public_name,
                "sender_avatar": tin.sender.avatar.url if tin.sender.avatar else "",
                "is_mine": tin.sender_id == actor.id,
                "text": van_ban_thuan,
                "is_recalled": tin.is_recalled,
                "attachments": cac_diem_danh,
                "reaction_counts": dem_cam_xuc,
                "my_reaction": bieu_cam_cua_toi,
                "reply_to": trich_tra_loi,
                "can_recall": (
                    (not la_co_van)
                    and tin.sender_id == actor.id
                    and (not tin.is_recalled)
                    and ((bay_gio - tin.created_at) <= _RECALL_WINDOW)
                ),
                "can_report": (
                    (not la_co_van)
                    and tin.sender_id != actor.id
                    and (not tin.is_recalled)
                ),
                "created_at": tin.created_at,
                "created_at_iso": tin.created_at.isoformat(),
            }
        )

    if mark_read and ma_tin_lon_nhat is not None:
        ConversationMember.objects.filter(
            conversation=conversation, user=actor, left_at__isnull=True
        ).update(last_read_message_id=ma_tin_lon_nhat, last_read_at=timezone.now())

    return ket_qua


@transaction.atomic
def recall_chat_message(actor: User, message: ChatMessage) -> ChatMessage:
    """Thu hồi tin của chính mình trong vòng 15 phút.
    Nội dung mã hóa cũ bị ghi đè nên không còn đọc lại được từ cơ sở dữ liệu.
    """
    if not can_access_conversation(actor, message.conversation):
        raise PermissionDenied("Bạn không có quyền truy cập hội thoại này.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if message.sender_id != actor.id:
        raise PermissionDenied("Chỉ người gửi ban đầu mới được thu hồi tin nhắn của chính mình.")
    if message.is_recalled:
        raise GovernanceError("Tin nhắn này đã được thu hồi trước đó.")
    if (timezone.now() - message.created_at) > _RECALL_WINDOW:
        raise GovernanceError("Đã quá cửa sổ 15 phút để thu hồi tin nhắn này.")

    # Xoá mật mã bản gốc trong CSDL khi thu hồi!
    dek = unwrap_dek(message.conversation.encrypted_dek)
    so_ngau_nhien_iv, ban_ma = encrypt_message_text(
        dek=dek,
        plaintext="[RECALLED]",
        conversation_id=message.conversation_id,
        sender_id=message.sender_id,
    )
    message.ciphertext = ban_ma
    message.iv_nonce = so_ngau_nhien_iv
    message.is_recalled = True
    message.recalled_at = timezone.now()
    message.edited_at = message.recalled_at
    message.has_attachment = False
    message.save(
        update_fields=["ciphertext", "iv_nonce", "is_recalled", "recalled_at", "has_attachment", "edited_at"]
    )
    return message


@transaction.atomic
def toggle_chat_reaction(
    actor: User,
    message: ChatMessage,
    *,
    emoji: str = ChatReactionEmoji.LIKE,
) -> dict:
    """Bật, đổi hoặc bỏ cảm xúc trên một tin nhắn."""
    if not can_access_conversation(actor, message.conversation):
        raise PermissionDenied("Bạn không phải thành viên hội thoại này.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if emoji not in {c[0] for c in ChatReactionEmoji.choices}:
        raise GovernanceError("Biểu tượng cảm xúc không hợp lệ.")
    if message.is_recalled:
        raise GovernanceError("Không thể thả cảm xúc cho tin nhắn đã thu hồi.")

    ChatMessage.objects.filter(pk=message.pk).update(edited_at=timezone.now())
    da_co = ChatReaction.objects.filter(message=message, user=actor).first()
    if da_co is not None:
        if da_co.emoji == emoji:
            da_co.delete()
            return {"active": False, "emoji": None}
        da_co.emoji = emoji
        da_co.save(update_fields=["emoji"])
        return {"active": True, "emoji": emoji}

    ChatReaction.objects.create(message=message, user=actor, emoji=emoji)
    return {"active": True, "emoji": emoji}


@transaction.atomic
def report_message_abuse(
    actor: User,
    message: ChatMessage,
    *,
    reason: str,
) -> MessageAbuseReport:
    """
    Cơ chế `BE-07` dưới kiến trúc `Zero-Admin-Read`:
    Nạn nhân gửi duy nhất bản chụp tin nhắn bị tố cáo kèm chữ ký `HMAC-SHA256` của máy chủ
    tới Ban Chủ nhiệm Nhân sự — tuyệt đối không mở quyền đọc toàn bộ hội thoại!
    """
    if not can_access_conversation(actor, message.conversation):
        raise PermissionDenied("Bạn không có quyền truy cập tin nhắn này.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if message.sender_id == actor.id:
        raise GovernanceError("Không thể tự tố cáo tin nhắn của chính mình.")
    if message.is_recalled:
        raise GovernanceError("Tin nhắn đã được thu hồi.")

    ly_do_sach = (reason or "").strip()
    if not ly_do_sach:
        raise GovernanceError("Vui lòng mô tả hành vi vi phạm để Ban Chủ nhiệm xem xét.")

    dek = unwrap_dek(message.conversation.encrypted_dek)
    ban_ro_luu_vet = decrypt_message_text(
        dek=dek,
        iv_nonce=message.iv_nonce,
        ciphertext=message.ciphertext,
        conversation_id=message.conversation_id,
        sender_id=message.sender_id,
    )
    if not ban_ro_luu_vet and message.has_attachment:
        ban_ro_luu_vet = "[Tin nhắn đính kèm tệp/hình ảnh]"

    bang_chung_hmac = sign_abuse_report_snapshot(
        message_id=message.id,
        conversation_id=message.conversation_id,
        sender_id=message.sender_id,
        created_at_iso=message.created_at.isoformat(),
        plaintext_snapshot=ban_ro_luu_vet,
    )
    try:
        bao_cao_tong_hop = MessageAbuseReport.objects.create(
            reporter=actor,
            reported_user=message.sender,
            conversation=message.conversation,
            message=message,
            reason=ly_do_sach[:1000],
            verified_plaintext_snapshot=ban_ro_luu_vet,
            hmac_proof=bang_chung_hmac,
        )
    except IntegrityError as exc:
        raise GovernanceError("Bạn đã gửi tố cáo đối với tin nhắn này rồi.") from exc

    # Thông báo cho Chủ nhiệm & Phó CN Nhân sự (`club.member.suspend_temporary`)
    ma_da_bao: set[int] = set()
    for u in User.objects.filter(is_locked=False).distinct():
        if u.id in (actor.id, message.sender_id) or _is_pure_advisor(u):
            continue
        if PermissionEngine.authorize(u, "club.member.suspend_temporary"):
            Notification.objects.create(
                user=u,
                kind=NotificationKind.ABUSE_REPORT,
                title=f"Báo cáo tin nhắn vi phạm (#{bao_cao_tong_hop.id})"[:120],
                message="Có bằng chứng tin nhắn được xác thực HMAC gửi tới BCN Nhân sự xem xét.",
                url="/workspace/tin-nhan/bao-cao/",
            )
            ma_da_bao.add(u.id)

    AuditLog.write(
        actor,
        "Gửi tố cáo tin nhắn vi phạm (BE-07)",
        f"Báo cáo tin nhắn {bao_cao_tong_hop.id}",
        f"Đối tượng: {message.sender.public_name} · Không ghi nội dung tin nhắn",
    )
    return bao_cao_tong_hop


def can_review_abuse_reports(actor: User) -> bool:
    if not _is_active_club_actor(actor) or _is_pure_advisor(actor):
        return False
    return PermissionEngine.authorize(actor, "club.member.suspend_temporary")


def list_abuse_reports_for_reviewer(actor: User) -> list[dict]:
    """Danh sách tố cáo tin nhắn, có kèm kết quả kiểm tra bằng chứng và người này có được phân xử hay không."""
    if not can_review_abuse_reports(actor):
        raise PermissionDenied("Chỉ Chủ nhiệm hoặc Phó CN Nhân sự mới có quyền xem báo cáo vi phạm tin nhắn.")
    ds_bao_cao = (
        MessageAbuseReport.objects.select_related(
            "reporter", "reported_user", "conversation", "message", "handled_by"
        )
        .order_by("-created_at", "-id")
    )
    ds_muc = []
    for bao_cao in ds_bao_cao:
        hmac_hop_le = verify_abuse_report_snapshot(
            message_id=bao_cao.message_id,
            conversation_id=bao_cao.conversation_id,
            sender_id=bao_cao.message.sender_id,
            created_at_iso=bao_cao.message.created_at.isoformat(),
            plaintext_snapshot=bao_cao.verified_plaintext_snapshot,
            hmac_proof=bao_cao.hmac_proof,
        )
        ds_muc.append(
            {
                "report": bao_cao,
                "hmac_valid": hmac_hop_le,
                "can_adjudicate": actor.id not in (bao_cao.reporter_id, bao_cao.reported_user_id)
                and bao_cao.status in (AbuseReportStatus.OPEN, AbuseReportStatus.UNDER_REVIEW),
            }
        )
    return ds_muc


@transaction.atomic
def review_message_abuse_report(
    actor: User,
    report: MessageAbuseReport,
    *,
    status: str,
    resolution_note: str = "",
) -> MessageAbuseReport:
    """Xử lý một tố cáo tin nhắn; người liên quan không được tự xử và bằng chứng sai chữ ký thì dừng lại."""
    if not can_review_abuse_reports(actor):
        raise PermissionDenied("Bạn không có quyền xử lý báo cáo vi phạm tin nhắn.")
    if actor.id in (report.reporter_id, report.reported_user_id):
        raise PermissionDenied("Không thể tự xử lý báo cáo mà bản thân là bên liên quan.")
    if status not in {c[0] for c in AbuseReportStatus.choices}:
        raise GovernanceError("Trạng thái xử lý tố cáo không hợp lệ.")

    co_hop_le = verify_abuse_report_snapshot(
        message_id=report.message_id,
        conversation_id=report.conversation_id,
        sender_id=report.message.sender_id,
        created_at_iso=report.message.created_at.isoformat(),
        plaintext_snapshot=report.verified_plaintext_snapshot,
        hmac_proof=report.hmac_proof,
    )
    if not co_hop_le:
        raise GovernanceError("Chữ ký HMAC bằng chứng không khớp, từ chối xử lý tự động.", code="HMAC_INVALID")

    report.status = status
    report.handled_by = actor
    report.resolution_note = (resolution_note or "").strip()[:255]
    report.resolved_at = timezone.now()
    report.save(update_fields=["status", "handled_by", "resolution_note", "resolved_at"])
    AuditLog.write(
        actor,
        "Xử lý tố cáo tin nhắn (BE-07)",
        f"Báo cáo tin nhắn {report.id}: {report.get_status_display()}",
        report.resolution_note,
    )
    return report


# ---------------------------------------------------------------------------
# 3. PLAYLIST ÂM NHẠC CÁ NHÂN & TẶNG NHẠC (`BE-05`, `SEC-04`, `SEC-05`, `INV-05`)
# ---------------------------------------------------------------------------
def can_view_playlist(actor: User, playlist: MusicPlaylist) -> bool:
    """
    Tuân thủ tuyệt đối `INV-05`:
    - Playlist `PRIVATE` CHỈ duy nhất `playlist.owner` xem được. Chủ nhiệm / Admin Server -> `False` (`403`)!
    - Playlist `CLUB_SHARED`: thành viên/cán bộ/cố vấn CLB đang hoạt động đều xem được.
    """
    if not _is_active_club_actor(actor):
        return False
    if playlist.visibility == PlaylistVisibility.PRIVATE:
        return playlist.owner_id == actor.id
    return playlist.visibility == PlaylistVisibility.CLUB_SHARED


@transaction.atomic
def create_playlist(
    actor: User,
    *,
    title: str,
    description: str = "",
    visibility: str = PlaylistVisibility.PRIVATE,
) -> MusicPlaylist:
    """Tạo danh sách nhạc riêng tư hoặc chia sẻ với CLB."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Chỉ thành viên CLB đang hoạt động mới được tạo playlist.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể tạo playlist.")
    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Vui lòng nhập tên playlist.")
    if visibility not in {c[0] for c in PlaylistVisibility.choices}:
        raise GovernanceError("Chế độ hiển thị playlist không hợp lệ.")
    return MusicPlaylist.objects.create(
        owner=actor,
        title=tieu_de_sach[:120],
        description=(description or "").strip()[:300],
        visibility=visibility,
    )


@transaction.atomic
def update_playlist(
    actor: User,
    playlist: MusicPlaylist,
    *,
    title: str | None = None,
    description: str | None = None,
    visibility: str | None = None,
) -> MusicPlaylist:
    """Đổi tên, mô tả hoặc chế độ hiển thị; chỉ chủ danh sách làm được."""
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if playlist.owner_id != actor.id:
        raise PermissionDenied("Chỉ chủ sở hữu mới có quyền chỉnh sửa playlist này.")
    truong_cap_nhat = ["updated_at"]
    if title is not None and title.strip():
        playlist.title = title.strip()[:120]
        truong_cap_nhat.append("title")
    if description is not None:
        playlist.description = description.strip()[:300]
        truong_cap_nhat.append("description")
    if visibility is not None:
        if visibility not in {c[0] for c in PlaylistVisibility.choices}:
            raise GovernanceError("Chế độ hiển thị playlist không hợp lệ.")
        playlist.visibility = visibility
        truong_cap_nhat.append("visibility")
    playlist.save(update_fields=truong_cap_nhat)
    return playlist


@transaction.atomic
def add_track_to_playlist(
    actor: User,
    playlist: MusicPlaylist,
    *,
    track_url: str,
    title: str,
    artist_name: str = "",
    duration_seconds: int | None = None,
) -> PlaylistItem:
    """Thêm bài vào cuối danh sách; đường dẫn phải thuộc dịch vụ nhạc được hỗ trợ."""
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if playlist.owner_id != actor.id:
        raise PermissionDenied("Chỉ chủ sở hữu mới được thêm bài hát vào playlist.")
    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Vui lòng nhập tên bài hát.")
    dia_chi_sach, nha_cung_cap, ma_bai_ngoai = parse_music_track_url(track_url)
    muc = PlaylistItem.objects.create(
        playlist=playlist,
        source_provider=nha_cung_cap,
        external_track_id=ma_bai_ngoai,
        track_url=dia_chi_sach[:400],
        title=tieu_de_sach[:160],
        artist_name=(artist_name or "").strip()[:120],
        duration_seconds=duration_seconds if (duration_seconds and duration_seconds > 0) else None,
        sort_order=playlist.items.count() + 1,
    )
    playlist.save(update_fields=["updated_at"])
    return muc


@transaction.atomic
def remove_track_from_playlist(actor: User, item: PlaylistItem) -> None:
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if item.playlist.owner_id != actor.id:
        raise PermissionDenied("Chỉ chủ sở hữu mới được xoá bài hát khỏi playlist.")
    playlist = item.playlist
    item.delete()
    playlist.save(update_fields=["updated_at"])


def search_recipients_for_share(request, actor: User, query: str) -> list[dict]:
    """
    Tìm kiếm thành viên nhận quà âm nhạc (`BE-05` + `SEC-04` + `SEC-06`):
    - Áp dụng Rate Limit chặt chẽ theo IP + User ID.
    - Giới hạn tối đa `<= 10` kết quả.
    - Trả về ĐÚNG 5 trường định danh tối thiểu chống trùng tên:
      `id`, `member_code`, `public_name`, `avatar_url`, `department_names`.
    - TUYỆT ĐỐI ẩn `email`, `phone`, `mssv` (`SEC-04`).
    """
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Bạn không có quyền tìm kiếm thành viên nội bộ.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")

    if request is not None and is_rate_limited(
        request,
        scope="social_music_recipient_search",
        limit=30,
        window_seconds=60,
        identifier=str(actor.id),
    ):
        raise GovernanceError(
            "Bạn đang tìm kiếm quá nhanh. Vui lòng chờ 1 phút trước khi thử lại.",
            code="RATE_LIMITED",
        )

    q = (query or "").strip()
    if not q:
        return []

    ds_ung_vien = list(
        User.objects.select_related("club_membership")
        .filter(
            club_membership__status=ClubMembershipStatus.ACTIVE,
            is_locked=False,
        )
        .exclude(pk=actor.id)
        .filter(
            Q(full_name__icontains=q)
            | Q(display_name__icontains=q)
            | Q(username__icontains=q)
            | Q(club_membership__member_code__icontains=q)
        )
        .distinct()
        .order_by("full_name", "username", "id")[:10]
    )
    ds_ma_nguoi_dung = [u.id for u in ds_ung_vien]
    bang_tra_ban: dict[int, list[str]] = {}
    for dm in DepartmentMembership.objects.select_related("department").filter(
        user_id__in=ds_ma_nguoi_dung,
        status=DeptMembershipStatus.ACTIVE,
        department__is_active=True,
    ):
        bang_tra_ban.setdefault(dm.user_id, []).append(dm.department.name)

    return [
        {
            "id": u.id,
            "member_code": u.club_membership.member_code,
            "public_name": u.public_name,
            "avatar_url": u.avatar.url if u.avatar else "",
            "department_names": bang_tra_ban.get(u.id, []),
        }
        for u in ds_ung_vien
    ]


@transaction.atomic
def send_music_share(
    actor: User,
    *,
    recipient: User,
    track_url: str = "",
    title: str = "",
    artist_name: str = "",
    personal_message: str = "",
    source_item: PlaylistItem | None = None,
) -> MusicShare:
    """Tặng một bài hát cho thành viên khác, từ đường dẫn mới hoặc từ bài có sẵn trong danh sách nhạc."""
    if not _is_active_club_actor(actor):
        raise PermissionDenied("Chỉ thành viên CLB mới có quyền tặng nhạc.")
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem, không thể tặng nhạc.")
    if actor.id == recipient.id:
        raise GovernanceError("Không thể tự gửi tặng bài hát cho chính mình.")
    if not _is_active_club_actor(recipient) or _is_pure_advisor(recipient):
        raise GovernanceError("Người nhận hiện không phải thành viên CLB đang hoạt động.")

    if source_item is not None:
        if not can_view_playlist(actor, source_item.playlist):
            raise PermissionDenied("Bạn không có quyền truy cập bài hát nguồn này.")
        dia_chi_sach = source_item.track_url
        nha_cung_cap = source_item.source_provider
        tieu_de_sach = source_item.title
        nghe_si_sach = source_item.artist_name
    else:
        dia_chi_sach, nha_cung_cap, _ = parse_music_track_url(track_url)
        tieu_de_sach = (title or "").strip()
        if not tieu_de_sach:
            raise GovernanceError("Vui lòng nhập tên bài hát muốn gửi tặng.")
        nghe_si_sach = (artist_name or "").strip()[:120]

    chia_se = MusicShare.objects.create(
        sender=actor,
        recipient=recipient,
        source_playlist_item=source_item,
        source_provider=nha_cung_cap,
        track_url=dia_chi_sach[:400],
        title=tieu_de_sach[:160],
        artist_name=nghe_si_sach,
        personal_message=(personal_message or "").strip()[:300],
    )
    Notification.objects.create(
        user=recipient,
        kind=NotificationKind.MUSIC_SHARE,
        title=f"{actor.public_name} đã gửi tặng bạn một bài hát"[:120],
        message=(
            f"“{chia_se.title}”" + (f" · {chia_se.personal_message[:100]}" if chia_se.personal_message else "")
        )[:255],
        url="/workspace/nhac/",
    )
    return chia_se


@transaction.atomic
def save_shared_track_to_playlist(
    actor: User,
    music_share: MusicShare,
    target_playlist: MusicPlaylist | None = None,
) -> PlaylistItem:
    """Người nhận lưu bài được tặng vào danh sách của mình; chưa có danh sách nào thì tạo sẵn một danh sách riêng tư."""
    _assert_not_advisor(actor, "Cố vấn chỉ có quyền xem.")
    if music_share.recipient_id != actor.id:
        raise PermissionDenied("Chỉ người nhận mới được lưu bài hát được tặng này.")

    if target_playlist is not None:
        if target_playlist.owner_id != actor.id:
            raise PermissionDenied("Bạn chỉ có thể lưu bài hát vào playlist của chính mình.")
        playlist = target_playlist
    else:
        playlist = MusicPlaylist.objects.filter(owner=actor).order_by("-updated_at").first()
        if playlist is None:
            playlist = MusicPlaylist.objects.create(
                owner=actor,
                title="Nhạc được tặng & Yêu thích",
                description="Danh sách lưu các bài hát nhận được từ thành viên KMG.",
                visibility=PlaylistVisibility.PRIVATE,
            )

    muc = add_track_to_playlist(
        actor,
        playlist,
        track_url=music_share.track_url,
        title=music_share.title,
        artist_name=music_share.artist_name,
    )
    music_share.is_saved_to_playlist = True
    music_share.saved_item = muc
    music_share.save(update_fields=["is_saved_to_playlist", "saved_item"])
    return muc
