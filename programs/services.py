"""
Tầng Nghiệp vụ Phase 3 (`programs.services`):
1. Kho Tài liệu Mật & Resource-level ACL (`WF20`, `INV-01`, `PA-01`, `PA-02`, `SEC-01`):
   - Kiểm tra tệp tải lên an toàn (chống `.html`/`.svg`/`.exe`, kiểm tra magic bytes & dung lượng 20MB).
   - Lưu vật lý trong `PrivateVaultStorage` ngoài `/media/`, băm SHA-256, phát hiện xâm nhập qua `DocumentAccessLog` bất biến.
   - Đánh giá 5 tầng phân loại (`PUBLIC`, `CLUB_INTERNAL`, `DEPT_INTERNAL`, `RESTRICTED`, `HIGHLY_RESTRICTED`).
   - Bảo đảm Two-Phase Query (`PA-01`): lọc bảo mật trước, chỉ gắn cờ gợi ý `UserSkill` lên danh sách đã được phép.
   - Tự động thu hồi ACL gắn vòng đời (`PA-02`) khi chuyển Ban, hết nhiệm kỳ hoặc tạm khoá/rời CLB.
   - Cơ chế Break-Glass có kiểm soát cho Chủ nhiệm CLB (`BREAK_GLASS` + lý do bắt buộc + `AuditLog` + cảnh báo).
2. Quy trình Đề xuất Hoạt động 6 trạng thái (`WF17`, `WF18`, `INV-03`, `DB-07`).
3. Đào tạo Chuyên môn, Lịch tập luyện Band (`BE-04`) & Nhắc lịch tự động `T-48h`/`T-12h` (`DB-06`).
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from functools import cached_property, partial
import hashlib
import mimetypes
import os
import uuid

from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import AccountStatus, AuditLog, User
from core.security import get_client_ip
from notifications.models import (
    NotificationKind,
    ReminderStage,
    ReminderTargetType,
)
from notifications.services import (
    dispatch_idempotent_reminder,
    send_operational_alert,
)
from operations.models import (
    ClubEventScope,
    ClubTask,
    ClubTaskAssignee,
)
from operations.services import clean_evidence_url, create_club_event
from organization.models import (
    Appointment,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    Position,
    PositionCode,
    ScopeType,
    Skill,
    SkillVerificationStatus,
    UserSkill,
)
from organization.permissions import PermissionEngine
from organization.services import GovernanceError

from .models import (
    AclPermissionLevel,
    AclSubjectType,
    ConfidentialDocument,
    DepartmentProposal,
    DepartmentShowcaseItem,
    DocumentACLEntry,
    DocumentAccessAction,
    DocumentAccessLog,
    DocumentCategory,
    DocumentClassification,
    DocumentVersion,
    PracticeParticipant,
    PracticeResponseStatus,
    PracticeSession,
    PracticeSessionStatus,
    ProposalComment,
    ProposalReview,
    ProposalReviewDecision,
    ProposalScope,
    ProposalStatus,
    ProposalType,
    ShowcaseItemType,
    TrainingCourse,
    TrainingCourseStatus,
    TrainingEnrollment,
    TrainingEnrollmentStatus,
)

MAX_VAULT_FILE_BYTES = 20 * 1024 * 1024  # 20 MB

FORBIDDEN_EXTENSIONS = frozenset(
    {
        ".html",
        ".htm",
        ".xhtml",
        ".svg",
        ".js",
        ".mjs",
        ".php",
        ".phtml",
        ".asp",
        ".aspx",
        ".jsp",
        ".exe",
        ".dll",
        ".bat",
        ".cmd",
        ".ps1",
        ".sh",
        ".vbs",
        ".jar",
        ".msi",
        ".scr",
        ".com",
    }
)

ALLOWED_EXTENSIONS = frozenset(
    {
        ".pdf",
        ".docx",
        ".doc",
        ".xlsx",
        ".xls",
        ".pptx",
        ".ppt",
        ".txt",
        ".md",
        ".csv",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".zip",
        ".mp3",
        ".wav",
        ".ogg",
        ".flac",
        ".mid",
        ".midi",
        ".musicxml",
        ".mxl",
    }
)

_LEVEL_RANK = {
    AclPermissionLevel.VIEW: 1,
    AclPermissionLevel.DOWNLOAD: 2,
    AclPermissionLevel.MANAGE: 3,
}


def _is_pure_advisor(actor: User, *, _preloaded: dict | None = None) -> bool:
    """Người này có phải cố vấn thuần túy không, tức là có chức cố vấn và không giữ vai trò nào khác.
    Cố vấn thuần túy chỉ được xem, mọi thao tác ghi đều bị từ chối.
    """
    if not actor or not getattr(actor, "is_authenticated", False) or not actor.pk:
        return False
    if getattr(actor, "is_server_admin", False):
        return False
    cm = _preloaded["cm"] if _preloaded is not None else actor.club_membership_record
    ma_ban_dang_hoat_dong = (
        _preloaded["active_dept_ids"] if _preloaded is not None else PermissionEngine.get_active_department_ids(actor)
    )
    la_thanh_vien_hieu_luc = bool(
        cm and cm.status == ClubMembershipStatus.ACTIVE and bool(ma_ban_dang_hoat_dong)
    )
    cac_bo_nhiem = _preloaded["appointments"] if _preloaded is not None else PermissionEngine.get_active_appointments(actor)
    chuc_vu_clb = {a.position.code for a in cac_bo_nhiem if a.scope_type == ScopeType.CLUB}
    chuc_vu_dieu_hanh = {
        PositionCode.CHAIRMAN,
        PositionCode.VICE_CHAIRMAN,
        PositionCode.DEPT_HEAD,
        PositionCode.DEPUTY_HEAD,
        PositionCode.CORE_MEMBER,
    }
    co_quyen_dieu_hanh = la_thanh_vien_hieu_luc or any(a.position.code in chuc_vu_dieu_hanh for a in cac_bo_nhiem)
    return PositionCode.ADVISOR in chuc_vu_clb and not co_quyen_dieu_hanh


def _is_active_club_actor(actor: User, *, _preloaded: dict | None = None) -> bool:
    """Người này có đang được dùng khu vực nội bộ của CLB không.
    Tài khoản bị khóa hoặc bị đình chỉ thì không; cựu thành viên chỉ được khi vẫn còn giữ một chức vụ.
    """
    if not actor or not getattr(actor, "is_authenticated", False) or not actor.pk:
        return False
    if actor.is_locked or actor.account_status == AccountStatus.LOCKED:
        return False
    if getattr(actor, "is_server_admin", False):
        return True
    cm = _preloaded["cm"] if _preloaded is not None else actor.club_membership_record
    if cm and cm.status == ClubMembershipStatus.SUSPENDED:
        return False
    if cm and cm.status in (ClubMembershipStatus.ALUMNI, ClubMembershipStatus.LEFT):
        cac_bo_nhiem = _preloaded["appointments"] if _preloaded is not None else PermissionEngine.get_active_appointments(actor)
        return bool(cac_bo_nhiem)
    ban_dang_hoat_dong = (
        _preloaded["active_dept_ids"] if _preloaded is not None else PermissionEngine.get_active_department_ids(actor)
    )
    if cm and cm.status == ClubMembershipStatus.ACTIVE and ban_dang_hoat_dong:
        return True
    cac_bo_nhiem = _preloaded["appointments"] if _preloaded is not None else PermissionEngine.get_active_appointments(actor)
    return bool(cac_bo_nhiem)


def _has_position_in_club(
    actor: User, pos_code: str, department: Department | None = None, *, appointments: list[Appointment] | None = None,
) -> bool:
    cac_bo_nhiem = appointments if appointments is not None else PermissionEngine.get_active_appointments(actor)
    for a in cac_bo_nhiem:
        if a.position.code != pos_code:
            continue
        if department is None and a.scope_type == ScopeType.CLUB:
            return True
        if department is not None and a.scope_type == ScopeType.DEPARTMENT and a.department_id == department.id:
            return True
    return False


# ---------------------------------------------------------------------------
# 1. KHO TÀI LIỆU MẬT & BẢO MẬT TẢI TỆP (`SEC-01`, `WF20`, `INV-01`, `PA-01`, `PA-02`)
# ---------------------------------------------------------------------------
def validate_and_prepare_vault_file(uploaded_file) -> dict:
    """
    Kiểm tra an toàn tệp trước khi lưu vào Kho Mật (`WF20`, `SEC-01`):
    - Chặn tuyệt đối tệp thực thi, HTML, SVG, PHP, JS.
    - Chỉ chấp nhận định dạng cho phép và giới hạn tối đa 20MB.
    - Kiểm tra magic bytes chống giả mạo tệp thực thi hoặc script ẩn.
    - Trả về tuple/dict chứa tên lưu trữ UUID an toàn, ContentFile, SHA-256 và metadata.
    """
    if uploaded_file is None:
        raise GovernanceError("Vui lòng chọn tệp tài liệu để tải lên.")

    ten_tho = os.path.basename(getattr(uploaded_file, "name", "") or "").strip()
    if not ten_tho:
        raise GovernanceError("Tên tệp tài liệu không hợp lệ.")

    _, duoi_tep = os.path.splitext(ten_tho)
    duoi_tep = duoi_tep.lower()
    if duoi_tep in FORBIDDEN_EXTENSIONS:
        raise GovernanceError(
            f"Định dạng tệp '{duoi_tep}' bị chặn vì lý do bảo mật (chống XSS/mã độc thực thi)."
        )
    if duoi_tep not in ALLOWED_EXTENSIONS:
        raise GovernanceError(
            f"Định dạng tệp '{duoi_tep}' chưa được hỗ trợ trong Kho Tài liệu KMG."
        )

    kich_thuoc = getattr(uploaded_file, "size", None)
    if kich_thuoc is not None and kich_thuoc > MAX_VAULT_FILE_BYTES:
        raise GovernanceError("Dung lượng tệp vượt quá giới hạn tối đa 20 MB.")

    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    du_lieu = uploaded_file.read()
    try:
        uploaded_file.seek(0)
    except Exception:
        pass

    if not du_lieu:
        raise GovernanceError("Tệp tài liệu rỗng (0 bytes), không thể lưu trữ.")
    if len(du_lieu) > MAX_VAULT_FILE_BYTES:
        raise GovernanceError("Dung lượng tệp vượt quá giới hạn tối đa 20 MB.")

    phan_dau_tep = du_lieu[:512]
    head_l = phan_dau_tep.lstrip().lower()
    if phan_dau_tep.startswith(b"MZ") or phan_dau_tep.startswith(b"\x7fELF") or phan_dau_tep[:4] in (
        b"\xfe\xed\xfa\xce",
        b"\xfe\xed\xfa\xcf",
        b"\xca\xfe\xba\xbe",
    ):
        raise GovernanceError("Phát hiện tệp nhị phân thực thi giả mạo đuôi mở rộng, đã chặn tải lên.")
    if head_l.startswith(b"#!"):
        raise GovernanceError("Phát hiện script shell thực thi, đã chặn tải lên.")
    if duoi_tep not in (".txt", ".md", ".csv") and any(
        sig in head_l for sig in (b"<script", b"<html", b"<!doctype html", b"<svg", b"<?php")
    ):
        raise GovernanceError("Phát hiện mã HTML/SVG/Script nhúng trái phép bên trong tệp tài liệu.")

    ma_kiem = hashlib.sha256(du_lieu).hexdigest()
    guessed_ct, _ = mimetypes.guess_type(ten_tho)
    loai_noi_dung = (
        getattr(uploaded_file, "content_type", "") or guessed_ct or "application/octet-stream"
    )[:120]
    ten_luu_an_toan = f"{uuid.uuid4().hex}{duoi_tep}"
    return {
        "original_filename": ten_tho[:255],
        "storage_name": ten_luu_an_toan,
        "content_file": ContentFile(du_lieu, name=ten_luu_an_toan),
        "content_type": loai_noi_dung,
        "file_size": len(du_lieu),
        "checksum_sha256": ma_kiem,
    }


def _active_document_acl_entries(entries):
    return (
        entries.filter(is_active=True, revoked_at__isnull=True)
        .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now()))
    )


class _WorkspaceDocumentAccess:
    """Ảnh chụp quyền dùng riêng cho một lượt quét tài liệu của không gian làm việc."""

    def __init__(self, actor: User):
        self.actor = actor
        self._permissions: dict[tuple[str, int | None], bool] = {}

    @cached_property
    def preloaded(self) -> dict:
        return {
            "cm": getattr(self.actor, "club_membership_record", None),
            "active_dept_ids": PermissionEngine.get_active_department_ids(self.actor),
            "appointments": PermissionEngine.get_active_appointments(self.actor),
            "grants": PermissionEngine.get_active_grants(self.actor),
        }

    @cached_property
    def is_active(self) -> bool:
        return _is_active_club_actor(self.actor, _preloaded=self.preloaded)

    @cached_property
    def is_pure_advisor(self) -> bool:
        return _is_pure_advisor(self.actor, _preloaded=self.preloaded)

    def authorize(self, permission_code: str, department: Department | None = None) -> bool:
        khoa = (permission_code, department.pk if department is not None else None)
        if khoa not in self._permissions:
            self._permissions[khoa] = PermissionEngine.authorize(
                self.actor, permission_code, department=department, _preloaded=self.preloaded,
            )
        return self._permissions[khoa]

    @cached_property
    def assigned_task_ids(self) -> set[int]:
        return set(ClubTaskAssignee.objects.filter(
            user=self.actor, is_active=True,
        ).order_by().values_list("task_id", flat=True))

    @cached_property
    def acl_by_document(self) -> dict[int, list[DocumentACLEntry]]:
        """Lấy một lần mọi quyền có thể áp dụng cho người xem rồi gom theo tài liệu, tránh truy vấn lại cho từng tài liệu."""
        ds_ung_vien = (
            Q(subject_type=AclSubjectType.USER, user=self.actor)
            | Q(subject_type=AclSubjectType.POSITION,
                position_id__in={bo_nhiem.position_id for bo_nhiem in self.preloaded["appointments"]})
            | Q(subject_type=AclSubjectType.TASK, task_id__in=self.assigned_task_ids)
            | Q(subject_type=AclSubjectType.DEPARTMENT, department_id__in=self.preloaded["active_dept_ids"])
        )
        cac_muc_ghi = (
            _active_document_acl_entries(DocumentACLEntry.objects)
            .filter(ds_ung_vien, document__is_archived=False).order_by()
            .select_related("bound_dept_membership", "bound_appointment")
            .only(
                "document", "subject_type", "user", "position", "position_department", "task",
                "department", "permission_level", "bound_dept_membership__status",
                "bound_appointment__is_active", "bound_appointment__ended_at", "bound_appointment__ends_at",
            )
        )
        theo_tai_lieu = defaultdict(list)
        for muc_ghi in cac_muc_ghi.iterator(chunk_size=200):
            theo_tai_lieu[muc_ghi.document_id].append(muc_ghi)
        return theo_tai_lieu


def _matching_acl_rank(
    actor: User,
    document: ConfidentialDocument,
    *,
    only_user_entries: bool = False,
    context: _WorkspaceDocumentAccess | None = None,
) -> int:
    """
    Đánh giá mức quyền cao nhất từ các bản ghi `DocumentACLEntry` đang hiệu lực.
    KHÔNG BAO GIỜ đọc `UserSkill` (`INV-01`).
    """
    cac_muc_ghi = (
        context.acl_by_document.get(document.pk, ())
        if context is not None else _active_document_acl_entries(
            document.acl_entries.select_related("bound_dept_membership", "bound_appointment__position")
        )
    )
    ban_dang_hoat_dong = context.preloaded["active_dept_ids"] if context is not None else None
    ds_bo_nhiem_hieu_luc = context.preloaded["appointments"] if context is not None else None
    hang_cao_nhat = 0

    for muc_ghi in cac_muc_ghi:
        # PA-02: Kiểm tra ràng buộc vòng đời trực tiếp ngay lúc đánh giá
        if muc_ghi.bound_dept_membership_id is not None:
            if muc_ghi.bound_dept_membership.status != DeptMembershipStatus.ACTIVE:
                continue
        if muc_ghi.bound_appointment_id is not None:
            if not muc_ghi.bound_appointment.is_currently_effective:
                continue

        if only_user_entries and muc_ghi.subject_type != AclSubjectType.USER:
            continue

        da_khop = False
        if muc_ghi.subject_type == AclSubjectType.USER:
            da_khop = muc_ghi.user_id == actor.id
        elif muc_ghi.subject_type == AclSubjectType.POSITION:
            if ds_bo_nhiem_hieu_luc is None:
                ds_bo_nhiem_hieu_luc = PermissionEngine.get_active_appointments(actor)
            for bo_nhiem in ds_bo_nhiem_hieu_luc:
                if bo_nhiem.position_id != muc_ghi.position_id:
                    continue
                if muc_ghi.position_department_id is None or bo_nhiem.department_id == muc_ghi.position_department_id:
                    da_khop = True
                    break
        elif muc_ghi.subject_type == AclSubjectType.TASK and muc_ghi.task_id:
            da_khop = (
                muc_ghi.task_id in context.assigned_task_ids if context is not None
                else ClubTaskAssignee.objects.filter(task_id=muc_ghi.task_id, user_id=actor.id, is_active=True).exists()
            )
        elif muc_ghi.subject_type == AclSubjectType.DEPARTMENT and muc_ghi.department_id:
            if ban_dang_hoat_dong is None:
                ban_dang_hoat_dong = PermissionEngine.get_active_department_ids(actor)
            da_khop = muc_ghi.department_id in ban_dang_hoat_dong

        if da_khop:
            thu_hang = _LEVEL_RANK.get(muc_ghi.permission_level, 0)
            if thu_hang > hang_cao_nhat:
                hang_cao_nhat = thu_hang
    return hang_cao_nhat


def can_access_document(
    actor: User,
    document: ConfidentialDocument,
    required_level: str = AclPermissionLevel.DOWNLOAD,
) -> bool:
    """
    Kiểm tra quyền truy cập tài liệu theo 5 phân loại & Bất biến `INV-01` / `INV-04`:
    - `PUBLIC` / `CLUB_INTERNAL`: Thành viên CLB ACTIVE & Cố vấn (chỉ đọc).
    - `DEPT_INTERNAL`: Thành viên ACTIVE trong Ban sở hữu, Quản trị tài liệu Ban, BCN hoặc ACL.
    - `RESTRICTED`: Chủ sở hữu, Trưởng ban sở hữu, Phó ban sở hữu có `dept.document.manage`,
      hoặc người khớp `DocumentACLEntry` (`USER`/`POSITION`/`TASK`/`DEPARTMENT`).
      Chủ nhiệm CLB nếu không nằm trong ACL riêng cần dùng `break_glass_document_access`.
    - `HIGHLY_RESTRICTED`: CHỈ Chủ sở hữu, Trưởng ban sở hữu (hoặc Chủ nhiệm với tài liệu cấp CLB),
      hoặc thành viên đích danh trong `USER` ACL (bao gồm Break-Glass còn hiệu lực).
      Phó ban & Phó CN dù có gói quản lý tài liệu vẫn bị CHẶN nếu không có tên trong `USER` ACL!
    """
    return _can_access_document(actor, document, required_level)


def _can_access_document(
    actor: User, document: ConfidentialDocument, required_level: str, *,
    context: _WorkspaceDocumentAccess | None = None,
) -> bool:
    """Quyết định người này có đạt mức quyền yêu cầu trên tài liệu không, xét theo độ mật.
    Tài liệu càng mật thì càng ít cách có quyền; mức cao nhất chỉ nhận chủ sở hữu, Trưởng ban liên quan hoặc người được cấp đích danh.
    """
    con_hieu_luc = context.is_active if context is not None else _is_active_club_actor(actor)
    if not con_hieu_luc:
        return False

    hang_yeu_cau = _LEVEL_RANK.get(required_level, 2)
    if getattr(actor, "is_server_admin", False):
        return True

    # Cố vấn thuần túy (`INV-04`): Hard Read-Only, không bao giờ có quyền MANAGE; chỉ xem PUBLIC/CLUB_INTERNAL hoặc USER ACL.
    chi_la_co_van = context.is_pure_advisor if context is not None else _is_pure_advisor(actor)
    hang_quyen_xem = partial(_matching_acl_rank, actor, document, context=context)
    if chi_la_co_van:
        if hang_yeu_cau >= _LEVEL_RANK[AclPermissionLevel.MANAGE]:
            return False
        if document.classification in (
            DocumentClassification.PUBLIC,
            DocumentClassification.CLUB_INTERNAL,
        ):
            return True
        return hang_quyen_xem(only_user_entries=True) >= hang_yeu_cau

    ds_bo_nhiem = context.preloaded["appointments"] if context is not None else None
    co_chuc_vu = partial(_has_position_in_club, actor, appointments=ds_bo_nhiem)
    authorize = context.authorize if context is not None else partial(PermissionEngine.authorize, actor)

    cls = document.classification
    la_chu_so_huu = bool(document.owner_id and document.owner_id == actor.id)
    la_truong_ban_nay = bool(
        document.department_id
        and co_chuc_vu(PositionCode.DEPT_HEAD, document.department)
    )
    la_chu_nhiem_clb = co_chuc_vu(PositionCode.CHAIRMAN)

    # Mức 5: Tuyệt mật (`HIGHLY_RESTRICTED`) — trần cứng nghiêm ngặt nhất
    if cls == DocumentClassification.HIGHLY_RESTRICTED:
        if la_chu_so_huu or la_truong_ban_nay or (document.department_id is None and la_chu_nhiem_clb):
            return True
        return hang_quyen_xem(only_user_entries=True) >= hang_yeu_cau

    # Mức 4: Tài liệu mật theo ACL (`RESTRICTED`)
    if cls == DocumentClassification.RESTRICTED:
        if la_chu_so_huu or la_truong_ban_nay:
            return True
        if document.department_id is None and (
            la_chu_nhiem_clb or authorize("club.document.manage_confidential")
        ):
            return True
        if document.department_id and co_chuc_vu(PositionCode.DEPUTY_HEAD, document.department):
            if authorize("dept.document.manage", department=document.department):
                return True
        return hang_quyen_xem() >= hang_yeu_cau

    # Mức 3: Nội bộ Ban (`DEPT_INTERNAL`)
    if cls == DocumentClassification.DEPT_INTERNAL:
        if la_chu_so_huu or la_truong_ban_nay or la_chu_nhiem_clb:
            return True
        if authorize("club.document.manage_confidential"):
            return True
        if document.department_id:
            if authorize("dept.document.manage", department=document.department):
                return True
            if (
                hang_yeu_cau <= _LEVEL_RANK[AclPermissionLevel.DOWNLOAD]
                and document.department_id in (
                    context.preloaded["active_dept_ids"]
                    if context is not None else PermissionEngine.get_active_department_ids(actor)
                )
            ):
                return True
        return hang_quyen_xem() >= hang_yeu_cau

    # Mức 1 & 2: `PUBLIC` / `CLUB_INTERNAL`
    if la_chu_so_huu or la_truong_ban_nay or la_chu_nhiem_clb:
        return True
    if authorize("club.document.manage_confidential"):
        return True
    if document.department_id and authorize("dept.document.manage", department=document.department):
        return True
    if hang_yeu_cau <= _LEVEL_RANK[AclPermissionLevel.DOWNLOAD]:
        return True
    return hang_quyen_xem() >= hang_yeu_cau


def _iter_accessible_document_ids(actor: User) -> Iterator[int]:
    ds_van_ban = ConfidentialDocument.objects.filter(is_archived=False).order_by().select_related("department").only(
        "classification", "owner", "department__id",
    )
    ngu_canh = _WorkspaceDocumentAccess(actor)
    for van_ban in ds_van_ban.iterator(chunk_size=200):
        if _can_access_document(actor, van_ban, AclPermissionLevel.VIEW, context=ngu_canh):
            yield van_ban.pk


def count_accessible_documents(actor: User) -> int:
    """Đếm tài liệu chưa lưu trữ theo đúng chính sách quyền XEM của trang kho tài liệu."""
    return sum(1 for _ in _iter_accessible_document_ids(actor))


def filter_accessible_documents(
    actor: User,
    *,
    department: Department | None = None,
    classification: str = "",
    skill: Skill | None = None,
    query_text: str = "",
    include_archived: bool = False,
) -> list[dict]:
    """
    Truy vấn Hai Pha (`PA-01` & `INV-01`):
    - Pha 1 (Bảo mật): Chỉ giữ lại các tài liệu mà `can_access_document(actor, doc, VIEW)` trả True;
      tuyệt đối không rò rỉ tiêu đề tài liệu `RESTRICTED`/`HIGHLY_RESTRICTED` cho người không có quyền.
    - Pha 2 (Trải nghiệm UX): Gắn nhãn gợi ý nếu khớp `UserSkill(VERIFIED)` của người dùng
      hoặc lọc theo `?skill=`. Không bao giờ nới rộng danh sách từ Pha 1!
    """
    qs = ConfidentialDocument.objects.select_related(
        "department", "category", "owner"
    ).prefetch_related("recommended_skills", "versions")
    if not include_archived:
        qs = qs.filter(is_archived=False)
    if department is not None:
        qs = qs.filter(department=department)
    if classification and classification in DocumentClassification.values:
        qs = qs.filter(classification=classification)
    if query_text:
        tu_tim_sach = query_text.strip()
        qs = qs.filter(
            Q(title__icontains=tu_tim_sach)
            | Q(code__icontains=tu_tim_sach)
            | Q(description__icontains=tu_tim_sach)
            | Q(custom_category_label__icontains=tu_tim_sach)
        )

    # Pha 1: Lọc bảo mật tuyệt đối ở tầng Service
    tai_lieu_duoc_xem = [
        tai_lieu
        for tai_lieu in qs
        if can_access_document(actor, tai_lieu, required_level=AclPermissionLevel.VIEW)
    ]

    # Pha 2: Áp dụng gợi ý / lọc theo Kỹ năng (UX only — KHÔNG thể làm tăng số bản ghi vượt quá Pha 1)
    ma_ky_nang_da_xac_nhan = set(
        UserSkill.objects.filter(
            user=actor, verification_status=SkillVerificationStatus.VERIFIED
        ).values_list("skill_id", flat=True)
    )
    ds_ket_qua = []
    for tai_lieu in tai_lieu_duoc_xem:
        ky_nang_cua_tai_lieu = list(tai_lieu.recommended_skills.all())
        if skill is not None and not any(s.id == skill.id for s in ky_nang_cua_tai_lieu):
            continue
        ky_nang_khop = [s for s in ky_nang_cua_tai_lieu if s.id in ma_ky_nang_da_xac_nhan]
        ds_ket_qua.append(
            {
                "document": tai_lieu,
                "latest_version": tai_lieu.latest_version,
                "can_download": can_access_document(actor, tai_lieu, required_level=AclPermissionLevel.DOWNLOAD),
                "can_manage": can_access_document(actor, tai_lieu, required_level=AclPermissionLevel.MANAGE),
                "recommended_skills": ky_nang_cua_tai_lieu,
                "matched_user_skills": ky_nang_khop,
                "is_skill_recommended": bool(ky_nang_khop),
            }
        )
    return ds_ket_qua


def record_document_access(
    *,
    document: ConfidentialDocument,
    actor: User | None,
    action: str,
    version: DocumentVersion | None = None,
    request=None,
    reason: str = "",
) -> DocumentAccessLog:
    """Ghi sổ cái kiểm toán bất biến `DocumentAccessLog`. Gọi ngoài khối atomic bị rollback nếu ghi `DENIED_ATTEMPT`."""
    dia_chi_ip = get_client_ip(request) if request is not None else None
    if dia_chi_ip == "unknown":
        dia_chi_ip = None
    ua = ""
    if request is not None:
        ua = (request.META.get("HTTP_USER_AGENT", "") or "")[:255]
    return DocumentAccessLog.objects.create(
        document=document,
        version=version,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        ip_address=dia_chi_ip,
        user_agent=ua,
        reason=(reason or "")[:255],
    )


def _generate_document_code(department: Department | None = None) -> str:
    tien_to_ban = department.code[:4] if department else "CLUB"
    yr = timezone.localdate().year
    goc = f"DOC-{tien_to_ban}-{yr}"
    for day_so in range(ConfidentialDocument.objects.filter(code__startswith=goc).count() + 1, 9999):
        ung_vien = f"{goc}-{day_so:03d}"
        if not ConfidentialDocument.objects.filter(code=ung_vien).exists():
            return ung_vien
    return f"{goc}-{uuid.uuid4().hex[:6].upper()}"


@transaction.atomic
def create_confidential_document(
    *,
    actor: User,
    title: str,
    classification: str,
    uploaded_file,
    department: Department | None = None,
    category: DocumentCategory | None = None,
    custom_category_label: str = "",
    description: str = "",
    recommended_skills: list[Skill] | None = None,
    change_note: str = "Tải lên phiên bản đầu tiên",
    request=None,
) -> tuple[ConfidentialDocument, DocumentVersion]:
    """Khởi tạo tài liệu mật mới kèm phiên bản v1 trong `PrivateVaultStorage`."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không được tạo tài liệu.")
    if department is not None:
        if not (
            PermissionEngine.authorize(actor, "dept.document.manage", department=department)
            or PermissionEngine.authorize(actor, "club.document.manage_confidential")
        ):
            PermissionEngine.require(actor, "dept.document.manage", department=department)
    else:
        PermissionEngine.require(actor, "club.document.manage_confidential")

    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Tiêu đề tài liệu không được để trống.")
    if classification not in DocumentClassification.values:
        raise GovernanceError("Mức phân loại bảo mật tài liệu không hợp lệ.")
    if (
        classification == DocumentClassification.HIGHLY_RESTRICTED
        and department is not None
        and _has_position_in_club(actor, PositionCode.DEPUTY_HEAD, department)
        and not _has_position_in_club(actor, PositionCode.DEPT_HEAD, department)
        and not getattr(actor, "is_server_admin", False)
    ):
        raise PermissionDenied("Chỉ Trưởng ban hoặc Ban Chủ nhiệm mới được tạo tài liệu Tuyệt mật của Ban.")

    da_chuan_bi = validate_and_prepare_vault_file(uploaded_file)
    tai_lieu = ConfidentialDocument.objects.create(
        code=_generate_document_code(department),
        title=tieu_de_sach[:200],
        description=(description or "").strip(),
        department=department,
        category=category,
        custom_category_label=(custom_category_label or "").strip()[:80],
        classification=classification,
        owner=actor,
    )
    if recommended_skills:
        tai_lieu.recommended_skills.set(recommended_skills)

    phien_ban = DocumentVersion.objects.create(
        document=tai_lieu,
        version_number=1,
        file=da_chuan_bi["content_file"],
        original_filename=da_chuan_bi["original_filename"],
        content_type=da_chuan_bi["content_type"],
        file_size=da_chuan_bi["file_size"],
        checksum_sha256=da_chuan_bi["checksum_sha256"],
        change_note=(change_note or "Phiên bản đầu tiên")[:255],
        uploaded_by=actor,
        is_current=True,
    )
    record_document_access(
        document=tai_lieu,
        version=phien_ban,
        actor=actor,
        action=DocumentAccessAction.VERSION_UPLOAD,
        request=request,
        reason="Khởi tạo tài liệu v1",
    )
    AuditLog.write(
        actor,
        "Tải lên tài liệu mật",
        f"[{tai_lieu.code}] {tai_lieu.title}",
        note=f"{tai_lieu.get_classification_display()} · {da_chuan_bi['original_filename']}",
    )
    return tai_lieu, phien_ban


@transaction.atomic
def upload_document_version(
    *,
    actor: User,
    document: ConfidentialDocument,
    uploaded_file,
    change_note: str = "",
    request=None,
) -> DocumentVersion:
    """Tải lên phiên bản mới (v2, v3...) cho tài liệu hiện có (`WF20`)."""
    if not can_access_document(actor, document, required_level=AclPermissionLevel.MANAGE):
        raise PermissionDenied("Bạn không có quyền cập nhật phiên bản cho tài liệu này.")

    da_chuan_bi = validate_and_prepare_vault_file(uploaded_file)
    DocumentVersion.objects.select_for_update().filter(
        document=document, is_current=True
    ).update(is_current=False)
    moi_nhat = document.versions.order_by("-version_number").first()
    so_tiep_theo = (moi_nhat.version_number + 1) if moi_nhat else 1

    phien_ban = DocumentVersion.objects.create(
        document=document,
        version_number=so_tiep_theo,
        file=da_chuan_bi["content_file"],
        original_filename=da_chuan_bi["original_filename"],
        content_type=da_chuan_bi["content_type"],
        file_size=da_chuan_bi["file_size"],
        checksum_sha256=da_chuan_bi["checksum_sha256"],
        change_note=(change_note or f"Cập nhật phiên bản v{so_tiep_theo}")[:255],
        uploaded_by=actor,
        is_current=True,
    )
    document.save(update_fields=["updated_at"])
    record_document_access(
        document=document,
        version=phien_ban,
        actor=actor,
        action=DocumentAccessAction.VERSION_UPLOAD,
        request=request,
        reason=f"Tải lên v{so_tiep_theo}",
    )
    AuditLog.write(actor, "Cập nhật phiên bản tài liệu", f"{document.code} v{so_tiep_theo}", note=phien_ban.change_note)
    return phien_ban


@transaction.atomic
def grant_document_acl(
    *,
    actor: User,
    document: ConfidentialDocument,
    subject_type: str,
    permission_level: str = AclPermissionLevel.DOWNLOAD,
    target_user: User | None = None,
    position: Position | None = None,
    position_department: Department | None = None,
    task: ClubTask | None = None,
    department: Department | None = None,
    reason: str = "",
    expires_at=None,
    request=None,
) -> DocumentACLEntry:
    """
    Cấp quyền ACL theo từng tài liệu (`Resource-level ACL`, Chỉ thị 3.4 & `PA-01` / `PA-02`):
    - Chỉ hỗ trợ `USER` / `POSITION` / `TASK` / `DEPARTMENT` — CẤM TUYỆT ĐỐI `SKILL`.
    - Trên `HIGHLY_RESTRICTED`: chỉ chấp nhận cấp đích danh `USER`.
    - Gắn chặt `bound_dept_membership` / `bound_appointment` để tự động thu hồi khi chuyển Ban / hết nhiệm kỳ (`PA-02`).
    """
    if not can_access_document(actor, document, required_level=AclPermissionLevel.MANAGE):
        raise PermissionDenied("Bạn không được cấp quyền truy cập tài liệu này cho người khác.")
    if subject_type not in AclSubjectType.values:
        raise GovernanceError(
            "Đối tượng nhận quyền không hợp lệ. Không thể cấp quyền theo kỹ năng."
        )
    if permission_level not in AclPermissionLevel.values:
        raise GovernanceError("Mức quyền truy cập không hợp lệ.")
    if document.classification == DocumentClassification.HIGHLY_RESTRICTED and subject_type != AclSubjectType.USER:
        raise GovernanceError("Tài liệu Tuyệt mật chỉ cho phép cấp quyền đích danh theo từng Thành viên (USER).")
    if expires_at is not None and expires_at <= timezone.now():
        raise GovernanceError("Thời điểm hết hạn quyền truy cập phải sau thời điểm hiện tại.")

    tu_cach_ban_gan = None
    bo_nhiem_gan = None

    if subject_type == AclSubjectType.USER:
        if target_user is None:
            raise GovernanceError("Vui lòng chọn thành viên nhận quyền.")
        if target_user.is_locked or target_user.account_status == AccountStatus.LOCKED:
            raise GovernanceError("Không thể cấp quyền cho tài khoản đang bị khoá.")
        cm = target_user.club_membership_record
        if cm and cm.status == ClubMembershipStatus.SUSPENDED:
            raise GovernanceError("Không thể cấp quyền cho thành viên đang bị tạm khoá tư cách CLB.")
        if document.department_id:
            tu_cach_ban_gan = DepartmentMembership.objects.filter(
                user=target_user,
                department=document.department,
                status=DeptMembershipStatus.ACTIVE,
            ).first()
            if tu_cach_ban_gan is None:
                # Nếu người nhận đang thuộc Ban khác, gắn với tư cách Ban hiện hữu gần nhất để đảm bảo vòng đời
                tu_cach_ban_gan = DepartmentMembership.objects.filter(
                    user=target_user, status=DeptMembershipStatus.ACTIVE
                ).first()
            bo_nhiem_gan = Appointment.objects.filter(
                user=target_user,
                department=document.department,
                is_active=True,
                ended_at__isnull=True,
            ).first()
    elif subject_type == AclSubjectType.POSITION:
        if position is None:
            raise GovernanceError("Vui lòng chọn chức vụ nhận quyền.")
        if position.scope_type == ScopeType.DEPARTMENT and position_department is None:
            position_department = document.department
            if position_department is None:
                raise GovernanceError("Chức vụ cấp Ban bắt buộc phải chỉ định Ban cụ thể.")
    elif subject_type == AclSubjectType.TASK:
        if task is None:
            raise GovernanceError("Vui lòng chọn nhiệm vụ liên kết.")
    elif subject_type == AclSubjectType.DEPARTMENT:
        if department is None:
            raise GovernanceError("Vui lòng chọn Ban nhận quyền.")

    muc_ghi = DocumentACLEntry.objects.create(
        document=document,
        subject_type=subject_type,
        user=target_user if subject_type == AclSubjectType.USER else None,
        position=position if subject_type == AclSubjectType.POSITION else None,
        position_department=position_department if subject_type == AclSubjectType.POSITION else None,
        task=task if subject_type == AclSubjectType.TASK else None,
        department=department if subject_type == AclSubjectType.DEPARTMENT else None,
        permission_level=permission_level,
        bound_dept_membership=tu_cach_ban_gan,
        bound_appointment=bo_nhiem_gan,
        reason=(reason or "Cấp quyền truy cập tài liệu theo nhu cầu công việc")[:255],
        expires_at=expires_at,
        granted_by=actor,
    )

    if target_user is not None and target_user.id != actor.id:
        send_operational_alert(
            user=target_user,
            kind=NotificationKind.DOCUMENT_SECURITY,
            title=f"Được cấp quyền tài liệu: {document.title}",
            message=f"Mức quyền: {muc_ghi.get_permission_level_display()}. Lý do: {muc_ghi.reason}",
            url=f"/workspace/tai-lieu/{document.pk}/",
        )
    record_document_access(
        document=document,
        actor=actor,
        action=DocumentAccessAction.ACL_GRANT,
        request=request,
        reason=f"{subject_type} -> {permission_level}",
    )
    AuditLog.write(actor, "Cấp quyền truy cập tài liệu mật", document.code, note=f"{subject_type}: {muc_ghi.reason}")
    return muc_ghi


@transaction.atomic
def revoke_document_acl(
    *,
    actor: User,
    acl_entry: DocumentACLEntry,
    reason: str = "Thu hồi quyền truy cập tài liệu",
    request=None,
) -> DocumentACLEntry:
    """Thu hồi một quyền truy cập tài liệu, giữ lại dòng cũ kèm người thu hồi và lý do để tra cứu."""
    tai_lieu = acl_entry.document
    if not can_access_document(actor, tai_lieu, required_level=AclPermissionLevel.MANAGE):
        raise PermissionDenied("Bạn không được thu hồi quyền truy cập tài liệu này.")
    if not acl_entry.is_active:
        return acl_entry

    bay_gio = timezone.now()
    acl_entry.is_active = False
    acl_entry.revoked_at = bay_gio
    acl_entry.revoked_by = actor
    acl_entry.revoked_reason = (reason or "Thu hồi quyền truy cập")[:255]
    acl_entry.save(update_fields=["is_active", "revoked_at", "revoked_by", "revoked_reason"])

    record_document_access(
        document=tai_lieu,
        actor=actor,
        action=DocumentAccessAction.ACL_REVOKE,
        request=request,
        reason=acl_entry.revoked_reason,
    )
    AuditLog.write(actor, "Thu hồi quyền truy cập tài liệu", tai_lieu.code, note=acl_entry.revoked_reason)
    return acl_entry


@transaction.atomic
def revoke_bound_document_acls(
    target_user: User,
    *,
    department: Department | None = None,
    appointment: Appointment | None = None,
    actor: User | None = None,
    reason: str = "Tự động thu hồi quyền truy cập khi thay đổi nhân sự hoặc nhiệm kỳ",
) -> int:
    """
    Hook tự động thu hồi quyền tài liệu mật (`PA-02`):
    - Khi chuyển Ban (`department` khác None): thu hồi mọi ACL `USER` gắn `bound_dept_membership__department=department`
      hoặc gắn với tài liệu thuộc `department`.
    - Khi kết thúc nhiệm kỳ (`appointment` khác None): thu hồi mọi ACL gắn `bound_appointment=appointment`
      hoặc cấp theo chức vụ cũ tại Ban của quyết định đó.
    - Khi tạm khoá / rời CLB (cả `department` và `appointment` đều None): thu hồi TOÀN BỘ ACL `USER` của thành viên.
    """
    bay_gio = timezone.now()
    qs = DocumentACLEntry.objects.select_related("document").filter(
        is_active=True, revoked_at__isnull=True
    )
    if appointment is not None:
        qs = qs.filter(Q(bound_appointment=appointment) | Q(user=target_user, document__department=appointment.department))
    elif department is not None:
        qs = qs.filter(user=target_user).filter(
            Q(bound_dept_membership__department=department) | Q(document__department=department)
        )
    else:
        qs = qs.filter(user=target_user)

    cac_muc_ghi = list(qs)
    for muc_ghi in cac_muc_ghi:
        muc_ghi.is_active = False
        muc_ghi.revoked_at = bay_gio
        muc_ghi.revoked_by = actor
        muc_ghi.revoked_reason = reason[:255]
        muc_ghi.save(update_fields=["is_active", "revoked_at", "revoked_by", "revoked_reason"])
        record_document_access(
            document=muc_ghi.document,
            actor=actor,
            action=DocumentAccessAction.ACL_REVOKE,
            reason=f"Tự động thu hồi quyền ({target_user.public_name}): {reason[:160]}",
        )
    return len(cac_muc_ghi)


@transaction.atomic
def break_glass_document_access(
    *,
    actor: User,
    document: ConfidentialDocument,
    reason: str,
    duration_hours: int = 24,
    request=None,
) -> DocumentACLEntry:
    """
    Cơ chế Break-Glass có kiểm soát dành cho **Chủ nhiệm CLB** (hoặc Admin Server):
    - Yêu cầu lý do khẩn cấp rõ ràng (>= 8 ký tự).
    - Cấp tạm ACL đích danh có thời hạn ngắn (mặc định 24h) cho riêng tài liệu này.
    - Ghi nhận đồng thời `DocumentAccessLog(action=BREAK_GLASS)`, `AuditLog` và gửi cảnh báo
      bảo mật tới Trưởng ban & Chủ sở hữu tài liệu!
    """
    if not (
        _has_position_in_club(actor, PositionCode.CHAIRMAN)
        or getattr(actor, "is_server_admin", False)
    ):
        raise PermissionDenied(
            "Chỉ Chủ nhiệm CLB đương nhiệm mới được mở quyền khẩn cấp."
        )
    ly_do_sach = (reason or "").strip()
    if len(ly_do_sach) < 8:
        raise GovernanceError("Nhập lý do khẩn cấp cụ thể, tối thiểu 8 ký tự.")

    het_han_luc = timezone.now() + timedelta(hours=max(1, min(72, int(duration_hours))))
    muc_ghi = DocumentACLEntry.objects.create(
        document=document,
        subject_type=AclSubjectType.USER,
        user=actor,
        permission_level=AclPermissionLevel.DOWNLOAD,
        is_break_glass=True,
        reason=f"[BREAK-GLASS] {ly_do_sach}"[:255],
        expires_at=het_han_luc,
        granted_by=actor,
    )
    record_document_access(
        document=document,
        version=document.latest_version,
        actor=actor,
        action=DocumentAccessAction.BREAK_GLASS,
        request=request,
        reason=ly_do_sach,
    )
    AuditLog.write(
        actor,
        "Mở quyền khẩn cấp với tài liệu",
        f"[{document.code}] {document.title}",
        note=ly_do_sach[:180],
    )

    nguoi_can_bao: list[User] = []
    if document.owner_id and document.owner_id != actor.id:
        nguoi_can_bao.append(document.owner)
    if document.department_id:
        bo_nhiem_truong = Appointment.objects.select_related("user").filter(
            department=document.department,
            position__code=PositionCode.DEPT_HEAD,
            is_active=True,
            ended_at__isnull=True,
        )
        for ha in bo_nhiem_truong:
            if ha.user_id != actor.id and ha.user not in nguoi_can_bao:
                nguoi_can_bao.append(ha.user)
    for nguoi_nhan in nguoi_can_bao:
        send_operational_alert(
            user=nguoi_nhan,
            kind=NotificationKind.DOCUMENT_SECURITY,
            title=f"Mở quyền khẩn cấp: {document.code}",
            message=f"{actor.public_name} vừa mở quyền khẩn cấp để xem tài liệu '{document.title}'. Lý do: {ly_do_sach[:140]}",
            url=f"/workspace/tai-lieu/{document.pk}/",
            email_category="important",
        )
    return muc_ghi


# ---------------------------------------------------------------------------
# 2. QUY TRÌNH ĐỀ XUẤT HOẠT ĐỘNG & CHUYỂN ĐỔI THỰC THI (`WF17`, `WF18`, `DB-07`)
# ---------------------------------------------------------------------------
def _generate_proposal_code() -> str:
    yr = timezone.localdate().year
    goc = f"PROP-{yr}"
    for day_so in range(DepartmentProposal.objects.filter(code__startswith=goc).count() + 1, 99999):
        ung_vien = f"{goc}-{day_so:04d}"
        if not DepartmentProposal.objects.filter(code=ung_vien).exists():
            return ung_vien
    return f"{goc}-{uuid.uuid4().hex[:6].upper()}"


def can_view_proposal(actor: User, proposal: DepartmentProposal) -> bool:
    """Ai được xem đề xuất: tác giả, người trong Ban, người duyệt cấp CLB; cố vấn chỉ thấy đề xuất cấp CLB hoặc đã trình duyệt."""
    if not _is_active_club_actor(actor):
        return False
    if getattr(actor, "is_server_admin", False):
        return True
    if _is_pure_advisor(actor):
        # Cố vấn xem đề xuất cấp CLB hoặc đề xuất đã trình BCN / đã duyệt ở chế độ Hard Read-Only
        return (
            proposal.scope == ProposalScope.CLUB
            or proposal.is_escalated_to_bcn
            or proposal.status in (ProposalStatus.APPROVED, ProposalStatus.IN_PROGRESS, ProposalStatus.COMPLETED)
        )
    if proposal.proposer_id == actor.id:
        return True
    if PermissionEngine.authorize(actor, "club.proposal.review_comment") or PermissionEngine.authorize(
        actor, "club.event.approve"
    ) or PermissionEngine.authorize(actor, "club.dept.supervise_ops"):
        return True
    if proposal.department_id in PermissionEngine.get_active_department_ids(actor):
        return True
    if PermissionEngine.authorize(actor, "dept.page.view", department=proposal.department):
        return proposal.status in (ProposalStatus.APPROVED, ProposalStatus.IN_PROGRESS, ProposalStatus.COMPLETED)
    return False


@transaction.atomic
def create_proposal(
    *,
    actor: User,
    department: Department,
    title: str,
    summary: str,
    proposal_type: str = ProposalType.EVENT,
    scope: str = ProposalScope.DEPARTMENT,
    objectives: str = "",
    estimated_budget: Decimal | int | str = 0,
    proposed_start_at=None,
    proposed_location: str = "",
    attachment=None,
    submit_immediately: bool = False,
) -> DepartmentProposal:
    """Tạo đề xuất ở dạng nháp hoặc gửi duyệt ngay, kèm tệp đính kèm đã được kiểm tra."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không được tạo đề xuất.")
    if not (
        PermissionEngine.authorize(actor, "dept.proposal.create_member", department=department)
        or PermissionEngine.authorize(actor, "dept.proposal.submit_to_bcn", department=department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.proposal.create_member", department=department)

    tieu_de_sach = (title or "").strip()
    tom_tat_sach = (summary or "").strip()
    if not tieu_de_sach or not tom_tat_sach:
        raise GovernanceError("Tiêu đề và nội dung kế hoạch đề xuất không được để trống.")
    if proposal_type not in ProposalType.values:
        proposal_type = ProposalType.OTHER
    if scope not in ProposalScope.values:
        scope = ProposalScope.DEPARTMENT

    tep_da_luu = None
    if attachment is not None:
        da_chuan_bi = validate_and_prepare_vault_file(attachment)
        tep_da_luu = da_chuan_bi["content_file"]

    de_xuat = DepartmentProposal.objects.create(
        code=_generate_proposal_code(),
        title=tieu_de_sach[:200],
        proposal_type=proposal_type,
        scope=scope,
        department=department,
        proposer=actor,
        summary=tom_tat_sach,
        objectives=(objectives or "").strip(),
        estimated_budget=Decimal(str(estimated_budget or 0)),
        proposed_start_at=proposed_start_at,
        proposed_location=(proposed_location or "").strip()[:200],
        status=ProposalStatus.SUBMITTED if submit_immediately else ProposalStatus.DRAFT,
        submitted_at=timezone.now() if submit_immediately else None,
        attachment=tep_da_luu,
    )
    if submit_immediately:
        _notify_dept_leads_new_proposal(de_xuat)
    AuditLog.write(actor, "Tạo đề xuất hoạt động", f"[{de_xuat.code}] {de_xuat.title}", note=department.name)
    return de_xuat


def _notify_dept_leads_new_proposal(proposal: DepartmentProposal) -> None:
    """Báo cho người điều hành Ban biết có đề xuất mới cần xem."""
    ds_phu_trach = Appointment.objects.select_related("user").filter(
        department=proposal.department,
        position__code__in=[PositionCode.DEPT_HEAD, PositionCode.DEPUTY_HEAD],
        is_active=True,
        ended_at__isnull=True,
    )
    for bo_nhiem in ds_phu_trach:
        if bo_nhiem.user_id != proposal.proposer_id:
            send_operational_alert(
                user=bo_nhiem.user,
                kind=NotificationKind.PROPOSAL_UPDATE,
                title=f"Đề xuất mới tại {proposal.department.name}",
                message=f"[{proposal.code}] {proposal.title} đang chờ Ban xem xét.",
                url=f"/workspace/de-xuat/{proposal.pk}/",
            )


@transaction.atomic
def submit_proposal(*, actor: User, proposal: DepartmentProposal) -> DepartmentProposal:
    """Gửi duyệt đề xuất; chỉ áp dụng cho bản nháp hoặc bản bị trả lại để sửa."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không được gửi đề xuất.")
    la_nguoi_de_xuat = proposal.proposer_id == actor.id
    duoc_quan_ly = PermissionEngine.authorize(
        actor, "dept.proposal.submit_to_bcn", department=proposal.department
    )
    if not (la_nguoi_de_xuat or duoc_quan_ly or getattr(actor, "is_server_admin", False)):
        raise PermissionDenied("Chỉ tác giả hoặc ban điều hành Ban mới được gửi duyệt đề xuất này.")
    if proposal.status not in (ProposalStatus.DRAFT, ProposalStatus.REJECTED):
        raise GovernanceError("Chỉ có thể gửi duyệt đề xuất ở trạng thái Bản nháp hoặc Đang chờ chỉnh sửa.")

    proposal.status = ProposalStatus.SUBMITTED
    proposal.submitted_at = timezone.now()
    proposal.is_escalated_to_bcn = False
    proposal.save(update_fields=["status", "submitted_at", "is_escalated_to_bcn", "updated_at"])
    _notify_dept_leads_new_proposal(proposal)
    AuditLog.write(actor, "Gửi duyệt đề xuất", f"[{proposal.code}] {proposal.title}")
    return proposal


@transaction.atomic
def add_proposal_comment(*, actor: User, proposal: DepartmentProposal, body: str) -> ProposalComment:
    """Thêm góp ý vào đề xuất và báo cho tác giả."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không được gửi bình luận ghi dữ liệu.")
    if not can_view_proposal(actor, proposal):
        raise PermissionDenied("Bạn không có quyền truy cập đề xuất này.")
    than_bai_sach = (body or "").strip()
    if not than_bai_sach:
        raise GovernanceError("Nội dung góp ý không được để trống.")
    binh_luan = ProposalComment.objects.create(proposal=proposal, author=actor, body=than_bai_sach)
    if proposal.proposer_id != actor.id:
        send_operational_alert(
            user=proposal.proposer,
            kind=NotificationKind.PROPOSAL_UPDATE,
            title=f"Góp ý mới cho đề xuất {proposal.code}",
            message=f"{actor.public_name}: {than_bai_sach[:140]}",
            url=f"/workspace/de-xuat/{proposal.pk}/",
        )
    return binh_luan


@transaction.atomic
def review_proposal(
    *,
    actor: User,
    proposal: DepartmentProposal,
    decision: str,
    feedback: str = "",
) -> ProposalReview:
    """
    Thẩm định đề xuất hai cấp (`WF17`, `WF18`, `INV-03`):
    - Cấp Ban (`dept.proposal.submit_to_bcn`): Sơ duyệt, yêu cầu chỉnh sửa, từ chối,
      duyệt đề xuất cấp Ban (`ProposalScope.DEPARTMENT`), hoặc trình lên BCN (`ESCALATE_BCN`).
    - Cấp BCN (`club.event.approve` / `club.dept.supervise_ops`): Duyệt cuối đề xuất `ProposalScope.CLUB`
      hoặc đề xuất đã trình BCN (`UNDER_REVIEW`).
    - Chặn cứng `INV-03`: Tác giả đề xuất không được tự phê duyệt (`APPROVE`) đề xuất của chính mình.
    """
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem, không được thẩm định đề xuất.")
    if decision not in ProposalReviewDecision.values:
        raise GovernanceError("Quyết định thẩm định không hợp lệ.")
    if proposal.status in (ProposalStatus.APPROVED, ProposalStatus.IN_PROGRESS, ProposalStatus.COMPLETED):
        raise GovernanceError("Đề xuất này đã được phê duyệt hoặc đang triển khai.")
    if proposal.status == ProposalStatus.DRAFT:
        raise GovernanceError("Đề xuất vẫn đang là Bản nháp, tác giả cần gửi duyệt trước.")

    phan_hoi_sach = (feedback or "").strip()
    if decision in (ProposalReviewDecision.REJECT, ProposalReviewDecision.REQUEST_REVISION) and not phan_hoi_sach:
        raise GovernanceError("Bắt buộc nhập lý do / góp ý chỉnh sửa khi từ chối hoặc trả lại đề xuất.")

    if decision == ProposalReviewDecision.APPROVE and actor.id == proposal.proposer_id and not getattr(
        actor, "is_server_admin", False
    ):
        raise PermissionDenied(
            "Không thể tự phê duyệt đề xuất của chính mình."
        )

    la_nguoi_duyet_bcn = (
        PermissionEngine.authorize(actor, "club.event.approve")
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
        or getattr(actor, "is_server_admin", False)
    )
    la_nguoi_xet_cua_ban = PermissionEngine.authorize(
        actor, "dept.proposal.submit_to_bcn", department=proposal.department
    ) or getattr(actor, "is_server_admin", False)

    giai_doan = "BCN" if (proposal.status == ProposalStatus.UNDER_REVIEW or proposal.is_escalated_to_bcn) else "DEPARTMENT"

    if decision == ProposalReviewDecision.ESCALATE_BCN:
        if not (la_nguoi_xet_cua_ban or la_nguoi_duyet_bcn):
            PermissionEngine.require(actor, "dept.proposal.submit_to_bcn", department=proposal.department)
        proposal.status = ProposalStatus.UNDER_REVIEW
        proposal.is_escalated_to_bcn = True
    elif decision == ProposalReviewDecision.APPROVE:
        if proposal.scope == ProposalScope.CLUB or proposal.status == ProposalStatus.UNDER_REVIEW:
            if not la_nguoi_duyet_bcn:
                raise PermissionDenied(
                    "Đề xuất phạm vi Toàn CLB hoặc đã trình Ban Chủ nhiệm chỉ Chủ nhiệm hoặc Phó chủ nhiệm có thẩm quyền mới được duyệt."
                )
        else:
            if not (la_nguoi_xet_cua_ban or la_nguoi_duyet_bcn):
                PermissionEngine.require(actor, "dept.proposal.submit_to_bcn", department=proposal.department)
        proposal.status = ProposalStatus.APPROVED
        proposal.approved_by = actor
        proposal.approved_at = timezone.now()
        proposal.decision_note = (phan_hoi_sach or "Đã phê duyệt thực hiện")[:255]
    elif decision in (ProposalReviewDecision.REJECT, ProposalReviewDecision.REQUEST_REVISION):
        if giai_doan == "BCN" and not la_nguoi_duyet_bcn:
            raise PermissionDenied("Đề xuất đang chờ Ban Chủ nhiệm duyệt.")
        if not (la_nguoi_xet_cua_ban or la_nguoi_duyet_bcn):
            PermissionEngine.require(actor, "dept.proposal.submit_to_bcn", department=proposal.department)
        proposal.status = ProposalStatus.REJECTED
        proposal.decision_note = phan_hoi_sach[:255]

    luot_xet = ProposalReview.objects.create(
        proposal=proposal,
        reviewer=actor,
        stage=giai_doan,
        decision=decision,
        feedback=phan_hoi_sach or decision,
    )
    proposal.save(
        update_fields=[
            "status",
            "is_escalated_to_bcn",
            "approved_by",
            "approved_at",
            "decision_note",
            "updated_at",
        ]
    )

    if decision == ProposalReviewDecision.ESCALATE_BCN:
        for bo_nhiem_bcn in Appointment.objects.select_related("user").filter(
            position__code__in=[PositionCode.CHAIRMAN, PositionCode.VICE_CHAIRMAN],
            is_active=True,
            ended_at__isnull=True,
        ):
            if bo_nhiem_bcn.user_id != actor.id:
                send_operational_alert(
                    user=bo_nhiem_bcn.user,
                    kind=NotificationKind.PROPOSAL_UPDATE,
                    title=f"Đề xuất chờ Ban Chủ nhiệm duyệt: {proposal.code}",
                    message=f"{proposal.department.name} trình đề xuất '{proposal.title}'.",
                    url=f"/workspace/de-xuat/{proposal.pk}/",
                    email_category="important",
                )
    if proposal.proposer_id != actor.id:
        send_operational_alert(
            user=proposal.proposer,
            kind=NotificationKind.PROPOSAL_UPDATE,
            title=f"Cập nhật đề xuất {proposal.code}: {proposal.get_status_display()}",
            message=(phan_hoi_sach or luot_xet.get_decision_display())[:200],
            url=f"/workspace/de-xuat/{proposal.pk}/",
            email_category="important",
        )
    AuditLog.write(
        actor,
        "Thẩm định đề xuất",
        f"[{proposal.code}] -> {luot_xet.get_decision_display()}",
        note=phan_hoi_sach[:160],
    )
    return luot_xet


@transaction.atomic
def convert_proposal_to_event(
    *,
    actor: User,
    proposal: DepartmentProposal,
    starts_at=None,
    ends_at=None,
    location: str = "",
    capacity: int = 80,
):
    """Chuyển đề xuất `APPROVED` thành Dự thảo Sự kiện Kép (`ClubEventProfile`)."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if proposal.status != ProposalStatus.APPROVED:
        raise GovernanceError("Chỉ có thể khởi tạo Sự kiện từ Đề xuất đã được Phê duyệt.")
    if proposal.linked_event_id is not None:
        raise GovernanceError("Đề xuất này đã được chuyển đổi thành Sự kiện trước đó.")

    bay_gio = timezone.now()
    st = starts_at or proposal.proposed_start_at or (bay_gio + timedelta(days=10))
    if st <= bay_gio:
        st = bay_gio + timedelta(days=7)
    en = ends_at or (st + timedelta(hours=3))
    pham_vi_su_kien = (
        ClubEventScope.CLUB_WIDE
        if proposal.scope == ProposalScope.CLUB
        else ClubEventScope.DEPT_INTERNAL
    )

    ce = create_club_event(
        actor=actor,
        lead_department=proposal.department,
        name=proposal.title,
        location=location or proposal.proposed_location or "Phòng Studio KMG",
        starts_at=st,
        ends_at=en,
        event_scope=pham_vi_su_kien,
        capacity=max(10, int(capacity)),
        description=proposal.summary,
        proposal_note=f"Khởi tạo từ Đề xuất {proposal.code}: {proposal.objectives[:200]}",
    )
    proposal.linked_event = ce
    proposal.status = ProposalStatus.IN_PROGRESS
    proposal.save(update_fields=["linked_event", "status", "updated_at"])
    AuditLog.write(actor, "Chuyển đề xuất thành Sự kiện", f"{proposal.code} -> {ce.event.name}")
    return ce


@transaction.atomic
def convert_proposal_to_course(
    *,
    actor: User,
    proposal: DepartmentProposal,
    starts_at=None,
    ends_at=None,
    location: str = "",
    capacity: int = 25,
    instructor: User | None = None,
) -> TrainingCourse:
    """Chuyển đề xuất `APPROVED` thành Khóa Đào tạo (`TrainingCourse`)."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if proposal.status != ProposalStatus.APPROVED:
        raise GovernanceError("Chỉ có thể khởi tạo Khóa đào tạo từ Đề xuất đã được Phê duyệt.")
    if proposal.linked_course_id is not None:
        raise GovernanceError("Đề xuất này đã được chuyển đổi thành Khóa đào tạo trước đó.")

    bay_gio = timezone.now()
    st = starts_at or proposal.proposed_start_at or (bay_gio + timedelta(days=5))
    if st <= bay_gio:
        st = bay_gio + timedelta(days=5)
    en = ends_at or (st + timedelta(hours=2))

    khoa_hoc = create_training_course(
        actor=actor,
        department=proposal.department,
        title=proposal.title,
        description=proposal.summary,
        location=location or proposal.proposed_location or "Phòng Tập KMG",
        starts_at=st,
        ends_at=en,
        capacity=max(5, int(capacity)),
        instructor=instructor or proposal.proposer,
    )
    proposal.linked_course = khoa_hoc
    proposal.status = ProposalStatus.IN_PROGRESS
    proposal.save(update_fields=["linked_course", "status", "updated_at"])
    AuditLog.write(actor, "Chuyển đề xuất thành Khóa đào tạo", f"{proposal.code} -> {khoa_hoc.title}")
    return khoa_hoc


# ---------------------------------------------------------------------------
# 3. ĐÀO TẠO CHUYÊN MÔN, LỊCH TẬP BAND (`BE-04`) & NHẮC LỊCH CHỦ ĐỘNG (`DB-06`)
# ---------------------------------------------------------------------------
@transaction.atomic
def create_training_course(
    *,
    actor: User,
    department: Department,
    title: str,
    location: str,
    starts_at,
    ends_at,
    description: str = "",
    custom_category: str = "",
    target_skill: Skill | None = None,
    instructor: User | None = None,
    capacity: int = 25,
    status: str = TrainingCourseStatus.OPEN,
) -> TrainingCourse:
    """Mở khóa đào tạo của Ban; cần quyền quản lý đào tạo của Ban hoặc quyền giám sát cấp CLB."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if not (
        PermissionEngine.authorize(actor, "dept.training.manage", department=department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.training.manage", department=department)

    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Tên khóa đào tạo không được để trống.")
    if ends_at <= starts_at:
        raise GovernanceError("Thời gian kết thúc khóa đào tạo phải sau thời gian bắt đầu.")

    khoa_hoc = TrainingCourse.objects.create(
        department=department,
        title=tieu_de_sach[:200],
        description=(description or "").strip(),
        custom_category=(custom_category or "").strip()[:80],
        target_skill=target_skill,
        instructor=instructor or actor,
        location=(location or "Phòng Studio KMG").strip()[:200],
        starts_at=starts_at,
        ends_at=ends_at,
        capacity=max(1, int(capacity)),
        status=status if status in TrainingCourseStatus.values else TrainingCourseStatus.OPEN,
        created_by=actor,
    )
    AuditLog.write(actor, "Tạo khóa đào tạo chuyên môn", khoa_hoc.title, note=department.name)
    return khoa_hoc


@transaction.atomic
def enroll_in_training(
    *,
    actor: User,
    course: TrainingCourse,
    target_user: User | None = None,
) -> TrainingEnrollment:
    """Thành viên CLB đăng ký khóa đào tạo (chống race condition sĩ số, tự đưa vào Waitlist nếu đầy)."""
    if not _is_active_club_actor(actor) or _is_pure_advisor(actor):
        raise PermissionDenied("Chỉ thành viên chính thức CLB mới được đăng ký tham gia đào tạo.")
    nguoi_nhan = target_user or actor
    if nguoi_nhan.id != actor.id:
        if not (
            PermissionEngine.authorize(actor, "dept.training.manage", department=course.department)
            or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
        ):
            PermissionEngine.require(actor, "dept.training.manage", department=course.department)

    khoa_hoc_da_khoa = TrainingCourse.objects.select_for_update().get(pk=course.pk)
    if khoa_hoc_da_khoa.status not in (TrainingCourseStatus.OPEN, TrainingCourseStatus.ONGOING):
        raise GovernanceError("Khóa đào tạo này hiện không mở đăng ký.")

    da_co = TrainingEnrollment.objects.filter(course=khoa_hoc_da_khoa, user=nguoi_nhan).first()
    if da_co and da_co.status in (
        TrainingEnrollmentStatus.ENROLLED,
        TrainingEnrollmentStatus.COMPLETED,
    ):
        return da_co

    so_hien_tai = khoa_hoc_da_khoa.enrollments.filter(
        status__in=[TrainingEnrollmentStatus.ENROLLED, TrainingEnrollmentStatus.COMPLETED]
    ).count()
    trang_thai_ke_tiep = (
        TrainingEnrollmentStatus.WAITLIST
        if so_hien_tai >= khoa_hoc_da_khoa.capacity
        else TrainingEnrollmentStatus.ENROLLED
    )
    luot_ghi_danh, _ = TrainingEnrollment.objects.update_or_create(
        course=khoa_hoc_da_khoa,
        user=nguoi_nhan,
        defaults={"status": trang_thai_ke_tiep},
    )
    send_operational_alert(
        user=nguoi_nhan,
        kind=NotificationKind.TRAINING_REMINDER,
        title=f"Ghi danh đào tạo: {khoa_hoc_da_khoa.title}",
        message=f"Trạng thái: {luot_ghi_danh.get_status_display()} · {khoa_hoc_da_khoa.location}",
        url="/workspace/dao-tao/",
    )
    return luot_ghi_danh


@transaction.atomic
def update_training_enrollment_status(
    *,
    actor: User,
    enrollment: TrainingEnrollment,
    new_status: str,
    attendance_count: int | None = None,
    completion_note: str = "",
) -> TrainingEnrollment:
    """Đổi trạng thái ghi danh. Học viên chỉ được tự rút, các trạng thái khác do người quản lý đào tạo ghi."""
    if new_status not in TrainingEnrollmentStatus.values:
        raise GovernanceError("Trạng thái ghi danh không hợp lệ.")
    la_tu_rut = actor.id == enrollment.user_id and new_status == TrainingEnrollmentStatus.DROPPED
    if not la_tu_rut:
        if _is_pure_advisor(actor):
            raise PermissionDenied("Cố vấn chỉ có quyền xem.")
        if not (
            PermissionEngine.authorize(actor, "dept.training.manage", department=enrollment.course.department)
            or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
        ):
            PermissionEngine.require(actor, "dept.training.manage", department=enrollment.course.department)

    enrollment.status = new_status
    if attendance_count is not None:
        enrollment.attendance_count = max(0, int(attendance_count))
    if completion_note:
        enrollment.completion_note = completion_note.strip()[:255]
    if new_status == TrainingEnrollmentStatus.COMPLETED and enrollment.completed_at is None:
        enrollment.completed_at = timezone.now()
    enrollment.save()
    return enrollment


@transaction.atomic
def create_practice_session(
    *,
    actor: User,
    department: Department,
    title: str,
    location: str,
    starts_at,
    ends_at,
    repertoire_note: str = "",
    club_event=None,
    lead_coordinator: User | None = None,
    participants_specs: list[tuple[User, str, Skill | None]] | None = None,
) -> PracticeSession:
    """Lên lịch tập Band / Rehearsal (`BE-04`) gắn vai trò nhạc cụ & gửi thông báo thành viên."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if not (
        PermissionEngine.authorize(actor, "dept.training.manage", department=department)
        or PermissionEngine.authorize(actor, "dept.event.manage_internal", department=department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.training.manage", department=department)

    tieu_de_sach = (title or "").strip()
    if not tieu_de_sach:
        raise GovernanceError("Tên buổi tập luyện không được để trống.")
    if ends_at <= starts_at:
        raise GovernanceError("Thời gian kết thúc buổi tập phải sau thời gian bắt đầu.")

    phien = PracticeSession.objects.create(
        department=department,
        club_event=club_event,
        title=tieu_de_sach[:200],
        repertoire_note=(repertoire_note or "").strip(),
        location=(location or "Phòng Studio B204").strip()[:200],
        starts_at=starts_at,
        ends_at=ends_at,
        lead_coordinator=lead_coordinator or actor,
        created_by=actor,
    )

    if participants_specs:
        ma_da_gap = set()
        for nguoi_dung_mau, ten_vai_tro, ky_nang_mau in participants_specs:
            if nguoi_dung_mau.id in ma_da_gap:
                continue
            ma_da_gap.add(nguoi_dung_mau.id)
            PracticeParticipant.objects.create(
                session=phien,
                user=nguoi_dung_mau,
                assigned_role=(ten_vai_tro or "Thành viên biểu diễn")[:80],
                skill=ky_nang_mau,
                response_status=PracticeResponseStatus.INVITED,
            )
            send_operational_alert(
                user=nguoi_dung_mau,
                kind=NotificationKind.PRACTICE_REMINDER,
                title=f"Lịch tập mới: {phien.title}",
                message=(
                    f"Vai trò: {ten_vai_tro or 'Thành viên'} · "
                    f"{timezone.localtime(phien.starts_at):%H:%M %d/%m/%Y} tại {phien.location}"
                ),
                url="/workspace/dao-tao/",
                email_category="training_practice",
            )

    AuditLog.write(actor, "Lên lịch tập luyện Band", phien.title, note=department.name)
    return phien


@transaction.atomic
def update_practice_participant_status(
    *,
    actor: User,
    participant: PracticeParticipant,
    new_status: str,
    note: str = "",
) -> PracticeParticipant:
    """Đổi trạng thái tham gia buổi tập.
    Người tham gia tự xác nhận hoặc xin vắng; điểm danh do người điều phối hoặc người quản lý đào tạo ghi.
    """
    if new_status not in PracticeResponseStatus.values:
        raise GovernanceError("Trạng thái phản hồi buổi tập không hợp lệ.")
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")

    la_tu_xac_nhan = actor.id == participant.user_id and new_status in (
        PracticeResponseStatus.CONFIRMED,
        PracticeResponseStatus.EXCUSED,
    )
    if not la_tu_xac_nhan:
        ban = participant.session.department
        if not (
            PermissionEngine.authorize(actor, "dept.training.manage", department=ban)
            or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
            or participant.session.lead_coordinator_id == actor.id
        ):
            PermissionEngine.require(actor, "dept.training.manage", department=ban)

    participant.response_status = new_status
    if note:
        participant.note = note.strip()[:255]
    participant.save(update_fields=["response_status", "note", "updated_at"])
    return participant


def dispatch_training_and_practice_reminders(ref_now=None) -> dict:
    """
    Nhắc lịch đào tạo & lịch tập Band idempotent (`T_48H`, `T_12H`) sử dụng chung sổ cái
    `ScheduledReminder` của nền tảng (`Chỉ thị 3.5` & `DB-06`).
    """
    bay_gio = ref_now or timezone.now()
    so_nhac_hoc = 0
    so_nhac_tap = 0

    # 1. Nhắc lịch Khóa đào tạo
    khoa_hoc_sap_toi = list(
        TrainingCourse.objects.select_related("department", "instructor")
        .prefetch_related("enrollments__user")
        .filter(
            status__in=[TrainingCourseStatus.OPEN, TrainingCourseStatus.ONGOING],
            starts_at__gt=bay_gio,
        )
    )
    for khoa_hoc in khoa_hoc_sap_toi:
        do_lech = khoa_hoc.starts_at - bay_gio
        giai_doan = None
        if do_lech <= timedelta(hours=12):
            giai_doan = ReminderStage.T_12H
        elif do_lech <= timedelta(hours=48):
            giai_doan = ReminderStage.T_48H
        if giai_doan is None:
            continue
        ds_nguoi_nhan = [
            e.user
            for e in khoa_hoc.enrollments.all()
            if e.status == TrainingEnrollmentStatus.ENROLLED
        ]
        if khoa_hoc.instructor_id and all(u.id != khoa_hoc.instructor_id for u in ds_nguoi_nhan):
            ds_nguoi_nhan.append(khoa_hoc.instructor)
        for u in ds_nguoi_nhan:
            if dispatch_idempotent_reminder(
                target_type=ReminderTargetType.TRAINING_SESSION,
                target_id=khoa_hoc.id,
                recipient=u,
                stage=giai_doan,
                kind=NotificationKind.TRAINING_REMINDER,
                title=f"Nhắc lịch đào tạo: {khoa_hoc.title}",
                message=(
                    f"{khoa_hoc.department.name} · Bắt đầu lúc "
                    f"{timezone.localtime(khoa_hoc.starts_at):%H:%M %d/%m/%Y} tại {khoa_hoc.location}"
                ),
                url="/workspace/dao-tao/",
                email_category="training_practice",
            ):
                so_nhac_hoc += 1

    # 2. Nhắc lịch Tập luyện Band / Rehearsal
    phien_sap_toi = list(
        PracticeSession.objects.select_related("department", "lead_coordinator")
        .prefetch_related("participants__user")
        .filter(
            status=PracticeSessionStatus.SCHEDULED,
            starts_at__gt=bay_gio,
        )
    )
    for phien_moi in phien_sap_toi:
        do_lech = phien_moi.starts_at - bay_gio
        giai_doan = None
        if do_lech <= timedelta(hours=12):
            giai_doan = ReminderStage.T_12H
        elif do_lech <= timedelta(hours=48):
            giai_doan = ReminderStage.T_48H
        if giai_doan is None:
            continue
        for phan in phien_moi.participants.all():
            if phan.response_status in (
                PracticeResponseStatus.EXCUSED,
                PracticeResponseStatus.ABSENT,
            ):
                continue
            if dispatch_idempotent_reminder(
                target_type=ReminderTargetType.PRACTICE_SESSION,
                target_id=phien_moi.id,
                recipient=phan.user,
                stage=giai_doan,
                kind=NotificationKind.PRACTICE_REMINDER,
                title=f"Nhắc lịch tập Band: {phien_moi.title}",
                message=(
                    f"Vai trò: {phan.assigned_role} · "
                    f"{timezone.localtime(phien_moi.starts_at):%H:%M %d/%m/%Y} tại {phien_moi.location}"
                ),
                url="/workspace/dao-tao/",
                email_category="training_practice",
            ):
                so_nhac_tap += 1

    return {
        "training_reminders_sent": so_nhac_hoc,
        "practice_reminders_sent": so_nhac_tap,
    }


@transaction.atomic
def create_department_showcase_item(
    *,
    actor: User,
    department: Department,
    category_label: str,
    title: str,
    summary: str,
    item_type: str = ShowcaseItemType.SOP_GUIDE,
    external_url: str = "",
    linked_document: ConfidentialDocument | None = None,
    is_pinned: bool = False,
) -> DepartmentShowcaseItem:
    """Thêm nội dung chuyên môn / Portfolio / Danh mục thiết bị vào Cổng Ban chuyên biệt."""
    if _is_pure_advisor(actor):
        raise PermissionDenied("Cố vấn chỉ có quyền xem.")
    if not (
        PermissionEngine.authorize(actor, "dept.event.manage_internal", department=department)
        or PermissionEngine.authorize(actor, "dept.training.manage", department=department)
        or PermissionEngine.authorize(actor, "dept.document.manage", department=department)
        or PermissionEngine.authorize(actor, "club.dept.supervise_ops")
    ):
        PermissionEngine.require(actor, "dept.event.manage_internal", department=department)

    tieu_de_sach = (title or "").strip()
    tom_tat_sach = (summary or "").strip()
    if not tieu_de_sach or not tom_tat_sach:
        raise GovernanceError("Tiêu đề và mô tả mục chuyên môn không được để trống.")
    dia_chi_an_toan = clean_evidence_url(external_url)

    return DepartmentShowcaseItem.objects.create(
        department=department,
        category_label=(category_label or "Chuyên môn Ban").strip()[:80],
        item_type=item_type if item_type in ShowcaseItemType.values else ShowcaseItemType.SOP_GUIDE,
        title=tieu_de_sach[:200],
        summary=tom_tat_sach,
        external_url=dia_chi_an_toan,
        linked_document=linked_document,
        is_pinned=is_pinned,
        created_by=actor,
    )
