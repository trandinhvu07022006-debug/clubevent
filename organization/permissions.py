"""
Động cơ Phân quyền Đa chiều (Canonical Multi-Dimensional Permission Engine — `D04 v1.1`).

Thực thi chính xác Ma trận Phân quyền Chuẩn, bản xuất ra ở `docs/v800/PERMISSION_MATRIX.xlsx`:
1. `RBAC + DBAC + ABAC + Delegation + Resource ACL`.
2. Phân rã 3 tầng cho Phó ban (Baseline / 4 Gói ủy quyền / Hard Ceiling).
3. Phân rã 3 tầng cho Phó chủ nhiệm (Baseline / 4 Mảng phụ trách / Hard Ceiling).
4. Chế độ truy cập Ban (`MANAGE` | `MEMBER` | `READ_ONLY` | `DENIED`) — Cán bộ Ban A sang Ban B
   chỉ ở chế độ `READ_ONLY` (hoặc `MEMBER` nếu cũng là thành viên thường của Ban B).
5. 6 Bất biến Bảo mật (`INV-01` `Skill != Permission`, `INV-02` Không vượt quyền người cấp,
   `INV-03` Chống tự phê duyệt, `INV-04` Cố vấn Hard Read-Only, `INV-05` Bí mật tin nhắn riêng,
   `INV-06` Thu hồi quyền tức thời).
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt, csrf_protect

from accounts.models import AccountStatus

from .models import (
    Appointment,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    GrantBundleCode,
    PermissionGrant,
    PositionCode,
    ResourceAccessRule,
    ResourceClassification,
    ScopeType,
)

# ---------------------------------------------------------------------------
# 1. DANH MỤC MÃ QUYỀN CHUẨN TOÀN HỆ THỐNG (PERMISSIONS CATALOG)
# ---------------------------------------------------------------------------
PERMISSIONS_CATALOG: list[tuple[str, str, str, str, bool]] = [
    # Thứ tự: mã quyền, tên, phân hệ, loại phạm vi, có thay đổi dữ liệu hay không
    # --- Cấp Ban (Department Scope) ---
    ("dept.page.view", "Xem trang thông tin chung của Ban", "department", ScopeType.DEPARTMENT, False),
    ("dept.roster.view", "Xem danh sách nhân sự Ban", "department", ScopeType.DEPARTMENT, False),
    ("dept.progress.view_summary", "Xem tiến độ tổng hợp của Ban", "department", ScopeType.DEPARTMENT, False),
    ("dept.assist.coordinate_view", "Xem bảng điều phối hỗ trợ của Phó ban", "department", ScopeType.DEPARTMENT, False),
    ("dept.task.view_personal_self", "Xem & nộp nhiệm vụ cá nhân của bản thân trong Ban", "task", ScopeType.DEPARTMENT, False),
    ("dept.task.view_all", "Xem toàn bộ nhiệm vụ cá nhân của thành viên trong Ban", "task", ScopeType.DEPARTMENT, False),
    ("dept.task.assign", "Tạo & giao nhiệm vụ trong Ban", "task", ScopeType.DEPARTMENT, True),
    ("dept.task.approve", "Nghiệm thu & duyệt hoàn thành nhiệm vụ trong Ban", "task", ScopeType.DEPARTMENT, True),
    ("dept.member.screen", "Sơ duyệt hồ sơ ứng viên xin vào Ban", "hr", ScopeType.DEPARTMENT, True),
    ("dept.member.manage", "Quản lý thành viên trong Ban (tiếp nhận, điều chuyển nội bộ)", "hr", ScopeType.DEPARTMENT, True),
    ("dept.deputy.appoint", "Bổ nhiệm / miễn nhiệm Phó ban", "hr", ScopeType.DEPARTMENT, True),
    ("dept.permission.delegate", "Ủy quyền gói chức năng cho Phó ban", "governance", ScopeType.DEPARTMENT, True),
    ("dept.skill.verify", "Xác minh kỹ năng chuyên môn thành viên trong Ban", "specialty", ScopeType.DEPARTMENT, True),
    ("dept.training.manage", "Quản lý lịch đào tạo & buổi tập của Ban", "specialty", ScopeType.DEPARTMENT, True),
    ("dept.post.moderate", "Kiểm duyệt bài đăng nội bộ trong Ban", "social", ScopeType.DEPARTMENT, True),
    ("dept.document.manage", "Tải lên & phân quyền tài liệu của Ban", "document", ScopeType.DEPARTMENT, True),
    ("dept.event.manage_internal", "Tạo sự kiện nội bộ cấp Ban & gửi đề xuất sự kiện CLB", "event", ScopeType.DEPARTMENT, True),
    ("dept.proposal.create_member", "Gửi đề xuất hoạt động/ý tưởng lên Ban", "proposal", ScopeType.DEPARTMENT, True),
    ("dept.proposal.submit_to_bcn", "Trình đề xuất chính thức từ Ban lên Ban Chủ nhiệm", "proposal", ScopeType.DEPARTMENT, True),
    ("dept.evaluation.propose", "Lập phiếu đề xuất đánh giá thành viên trong Ban", "evaluation", ScopeType.DEPARTMENT, True),
    ("dept.evaluation.finalize", "Chốt đánh giá định kỳ thành viên trong phạm vi Ban mình", "evaluation", ScopeType.DEPARTMENT, True),

    # --- Cấp Toàn CLB (Club Scope) ---
    ("club.overview.supervise", "Giám sát tổng quan hoạt động toàn CLB", "governance", ScopeType.CLUB, False),
    ("club.dept.supervise_ops", "Điều phối vận hành liên Ban", "governance", ScopeType.CLUB, True),
    ("club.member.view_lifecycle", "Xem sổ cái lịch sử thành viên toàn CLB", "hr", ScopeType.CLUB, False),
    ("club.member.approve", "Phê duyệt chính thức thành viên mới & cấp Member ID", "hr", ScopeType.CLUB, True),
    ("club.member.transfer_dept", "Phê duyệt chuyển Ban liên phòng ban", "hr", ScopeType.CLUB, True),
    ("club.member.suspend_temporary", "Tạm khoá / khôi phục tư cách thành viên có thời hạn", "hr", ScopeType.CLUB, True),
    ("club.member.expel_permanent", "Quyết định buộc rời CLB / thu hồi tư cách vĩnh viễn", "hr", ScopeType.CLUB, True),
    ("club.officer.appoint_deputy", "Phê duyệt bổ nhiệm Phó ban cấp CLB", "governance", ScopeType.CLUB, True),
    ("club.officer.appoint_head", "Bổ nhiệm / miễn nhiệm Phó chủ nhiệm và Trưởng ban", "governance", ScopeType.CLUB, True),
    ("server.leadership.manage", "Bổ nhiệm / miễn nhiệm Chủ nhiệm và Cố vấn (Độc quyền Admin Server)", "governance", ScopeType.CLUB, True),
    ("club.permission.delegate", "Phân công mảng phụ trách cho Phó chủ nhiệm", "governance", ScopeType.CLUB, True),
    ("club.governance.manage_departments", "Thành lập, cấu hình hoặc giải thể Ban trực thuộc", "governance", ScopeType.CLUB, True),
    ("club.governance.update_policy", "Ban hành phiên bản chính sách vận hành CLB", "governance", ScopeType.CLUB, True),
    ("club.event.view_internal", "Xem lịch sự kiện nội bộ toàn CLB", "event", ScopeType.CLUB, False),
    ("club.event.approve", "Phê duyệt sự kiện cấp CLB & công bố ra trang chủ", "event", ScopeType.CLUB, True),
    ("club.event.configure_rsvp", "Cấu hình hạn phản hồi & chính sách tham gia sự kiện CLB", "event", ScopeType.CLUB, True),
    ("club.media.approve_public", "Duyệt nội dung truyền thông xuất bản ra Public Website", "media", ScopeType.CLUB, True),
    ("club.social.moderate", "Kiểm duyệt bài viết MXH nội bộ toàn CLB", "social", ScopeType.CLUB, True),
    ("club.announcement.publish", "Phát thông báo chính thức toàn CLB", "notification", ScopeType.CLUB, True),
    ("club.proposal.review_comment", "Xem & ghi nhận xét thẩm định đề xuất cấp CLB", "proposal", ScopeType.CLUB, False),
    ("club.finance.view_summary", "Xem báo cáo tổng hợp thu chi & quỹ CLB", "finance", ScopeType.CLUB, False),
    ("club.finance.create_transaction", "Lập phiếu thu / chi / ghi nhận đóng góp quỹ CLB", "finance", ScopeType.CLUB, True),
    ("club.finance.approve_transaction", "Phê duyệt độc lập phiếu thu / chi quỹ CLB", "finance", ScopeType.CLUB, True),
    ("club.finance.reconcile", "Đối soát giao dịch chuyển khoản với đơn đặt vé", "finance", ScopeType.CLUB, True),
    ("club.finance.export", "Xuất sổ quỹ và báo cáo thu chi", "finance", ScopeType.CLUB, False),
    ("club.document.manage_confidential", "Quản lý kho tài liệu điều hành Ban Chủ nhiệm", "document", ScopeType.CLUB, True),
    ("ai.studio.view", "Mở AI Studio và xem chất lượng trả lời", "ai", ScopeType.CLUB, False),
    ("ai.studio.evaluate", "Chạy đánh giá và gắn nhãn câu trả lời AI", "ai", ScopeType.CLUB, True),
    ("ai.studio.manage", "Quản lý kho tri thức và cấu hình AI", "ai", ScopeType.CLUB, True),
    ("ai.dataset.manage", "Chạy quy trình tạo tập dữ liệu AI", "ai", ScopeType.CLUB, True),
    ("ai.dataset.export", "Xuất tập dữ liệu AI đã che thông tin cá nhân", "ai", ScopeType.CLUB, True),
    ("club.evaluation.finalize", "Chốt kết quả đánh giá & danh hiệu vinh danh cấp CLB", "evaluation", ScopeType.CLUB, True),
    ("club.report.export", "Xuất báo cáo tổng hợp cấp CLB", "governance", ScopeType.CLUB, False),
]

PERMISSION_META: dict[str, dict] = {
    code: {
        "name": name,
        "module": module,
        "scope_type": scope_type,
        "is_mutation": is_mutation,
    }
    for code, name, module, scope_type, is_mutation in PERMISSIONS_CATALOG
}

# ---------------------------------------------------------------------------
# 2. CÁC BẤT BIẾN & TRẦN QUYỀN HẠN CỨNG (HARD CEILINGS & INVARIANTS)
# ---------------------------------------------------------------------------
# INV-05: Không một ai (kể cả Chủ nhiệm, Cố vấn, Admin Server) được cấp các quyền này
UNIVERSAL_NEVER_GRANTED: frozenset[str] = frozenset({
    "messaging.private.read_others",
    "social.playlist.view_private_others",
})

# Quyết định 09 (V8): Admin Server bổ nhiệm Chủ nhiệm và Cố vấn; Chủ nhiệm bổ nhiệm
# Phó chủ nhiệm và Trưởng ban; Trưởng ban bổ nhiệm nhân sự cấp dưới trong Ban mình.
SERVER_ADMIN_EXCLUSIVE_PERMISSIONS: frozenset[str] = frozenset({
    "server.leadership.manage",
})

# INV-03: Các thao tác bắt buộc người thực hiện khác đối tượng đích (actor != target_user)
SELF_FORBIDDEN_ACTIONS: frozenset[str] = frozenset({
    "dept.task.approve",
    "dept.skill.verify",
    "dept.deputy.appoint",
    "dept.permission.delegate",
    "club.officer.appoint_deputy",
    "club.officer.appoint_head",
    "club.permission.delegate",
    "club.member.restore",
    "club.member.suspend_temporary",
    "club.member.expel_permanent",
    "club.finance.approve_transaction",
    "dept.evaluation.finalize",
    "club.evaluation.finalize",
})

# INV-04: Danh sách trắng tuyệt đối của Cố vấn (Hard Read-Only — cấm mọi mutation & task cá nhân)
ADVISOR_ALLOWED_READ_PERMISSIONS: frozenset[str] = frozenset({
    "club.overview.supervise",
    "dept.page.view",
    "dept.roster.view",
    "dept.progress.view_summary",
    "club.event.view_internal",
    "club.member.view_lifecycle",
    "club.proposal.review_comment",
    "club.finance.view_summary",
    "club.finance.export",
    "club.report.export",
})

# Quyền xem ở chế độ READ_ONLY chéo ban (khi thành viên/cán bộ Ban A sang xem Ban B)
CROSS_DEPT_READ_ONLY_PERMISSIONS: frozenset[str] = frozenset({
    "dept.page.view",
    "dept.roster.view",
    "dept.progress.view_summary",
})

# Quyền mặc định của một Thành viên chính thức trong Ban mình đang ACTIVE
MEMBER_IN_OWN_DEPT_PERMISSIONS: frozenset[str] = CROSS_DEPT_READ_ONLY_PERMISSIONS | frozenset({
    "dept.task.view_personal_self",
    "dept.proposal.create_member",
})

# Quyền mặc định của Phó ban (khi CHƯA được ủy quyền thêm gói nào)
DEPUTY_HEAD_BASELINE_PERMISSIONS: frozenset[str] = MEMBER_IN_OWN_DEPT_PERMISSIONS | frozenset({
    "dept.assist.coordinate_view",
})

# 4 Gói ủy quyền chuẩn của Phó ban (Chỉ thị 3.1)
DEPUTY_HEAD_BUNDLE_PERMISSIONS: dict[str, frozenset[str]] = {
    GrantBundleCode.BUNDLE_TASK_OPS: frozenset({
        "dept.task.view_all",
        "dept.task.assign",
        "dept.task.approve",
    }),
    GrantBundleCode.BUNDLE_TRAINING_CONTENT: frozenset({
        "dept.training.manage",
        "dept.skill.verify",
        "dept.post.moderate",
    }),
    GrantBundleCode.BUNDLE_HR_SCREENING: frozenset({
        "dept.member.screen",
        "dept.member.manage",
        "dept.evaluation.propose",
    }),
    GrantBundleCode.BUNDLE_RESOURCE_PROPOSAL: frozenset({
        "dept.document.manage",
        "dept.event.manage_internal",
        "dept.proposal.submit_to_bcn",
    }),
}

# Quyết định 12 (V8): thành viên nòng cốt hướng dẫn, phụ trách nhóm và nghiệm thu khi được Trưởng ban giao.
CORE_MEMBER_BUNDLES: frozenset[str] = frozenset({
    GrantBundleCode.BUNDLE_TASK_OPS,
    GrantBundleCode.BUNDLE_TRAINING_CONTENT,
})

# Trần cứng của Phó ban (kể cả có tạo grant CUSTOM cũng bị chặn tuyệt đối)
DEPUTY_HEAD_FORBIDDEN_PERMISSIONS: frozenset[str] = frozenset({
    "dept.deputy.appoint",
    "dept.permission.delegate",
    "dept.evaluation.finalize",
}) | frozenset(code for code, _, _, scope, _ in PERMISSIONS_CATALOG if scope == ScopeType.CLUB)

# Quyền đầy đủ của Trưởng ban tại chính Ban mình quản lý
DEPT_HEAD_OWN_DEPT_PERMISSIONS: frozenset[str] = (
    DEPUTY_HEAD_BASELINE_PERMISSIONS
    | DEPUTY_HEAD_BUNDLE_PERMISSIONS[GrantBundleCode.BUNDLE_TASK_OPS]
    | DEPUTY_HEAD_BUNDLE_PERMISSIONS[GrantBundleCode.BUNDLE_TRAINING_CONTENT]
    | DEPUTY_HEAD_BUNDLE_PERMISSIONS[GrantBundleCode.BUNDLE_HR_SCREENING]
    | DEPUTY_HEAD_BUNDLE_PERMISSIONS[GrantBundleCode.BUNDLE_RESOURCE_PROPOSAL]
    | frozenset({
        "dept.deputy.appoint",
        "dept.permission.delegate",
        "dept.evaluation.finalize",
    })
)

# Phó chủ nhiệm mặc định chỉ giám sát. Quyền thay đổi nghiệp vụ đến từ mảng được giao (chỉ thị V8, mục VII).
VICE_CHAIRMAN_BASELINE_PERMISSIONS: frozenset[str] = frozenset({
    "club.overview.supervise",
    "dept.page.view",
    "dept.roster.view",
    "dept.progress.view_summary",
    "club.event.view_internal",
    "club.member.view_lifecycle",
    "club.proposal.review_comment",
})

AI_STUDIO_PERMISSIONS: frozenset[str] = frozenset({
    "ai.studio.view", "ai.studio.evaluate", "ai.studio.manage",
    "ai.dataset.manage", "ai.dataset.export",
})

# 4 Mảng phụ trách chuyên sâu của Phó chủ nhiệm (Chỉ thị 3.1)
VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS: dict[str, frozenset[str]] = {
    GrantBundleCode.PORTFOLIO_OPS: frozenset({
        "club.dept.supervise_ops",
        "dept.task.view_all",
        "dept.task.assign",
        "dept.task.approve",
        "club.announcement.publish",
    }),
    GrantBundleCode.PORTFOLIO_HR: frozenset({
        "club.member.approve",
        "club.member.transfer_dept",
        "club.officer.appoint_deputy",
        "dept.deputy.appoint",
        "dept.member.screen",
        "dept.member.manage",
        "club.member.suspend_temporary",
        "club.evaluation.finalize",
    }),
    GrantBundleCode.PORTFOLIO_EVENT: frozenset({
        "club.event.approve",
        "club.event.configure_rsvp",
        "club.media.approve_public",
        "club.social.moderate",
        "dept.event.manage_internal",
    }) | AI_STUDIO_PERMISSIONS,
    GrantBundleCode.PORTFOLIO_FINANCE_DOC: AI_STUDIO_PERMISSIONS | frozenset({
        "club.finance.view_summary",
        "club.finance.create_transaction",
        "club.finance.approve_transaction",
        "club.finance.export",
        "club.document.manage_confidential",
        "club.report.export",
    }),
}

# Trần cứng của Phó chủ nhiệm (độc quyền của Chủ nhiệm CLB hoặc Admin Server)
VICE_CHAIRMAN_FORBIDDEN_PERMISSIONS: frozenset[str] = SERVER_ADMIN_EXCLUSIVE_PERMISSIONS | frozenset({
    "club.officer.appoint_head",
    "club.permission.delegate",
    "club.governance.manage_departments",
    "club.governance.update_policy",
    "club.member.expel_permanent",
})

# Nhiệm vụ cấp CLB giao riêng cho một chức vụ đang có hiệu lực (thủ quỹ, người duyệt chi...).
CLUB_DUTY_PERMISSIONS: dict[str, frozenset[str]] = {
    GrantBundleCode.FINANCE_VIEW: frozenset({"club.finance.view_summary"}),
    GrantBundleCode.FINANCE_MAKER: frozenset({
        "club.finance.view_summary", "club.finance.create_transaction",
    }),
    GrantBundleCode.FINANCE_CHECKER: frozenset({
        "club.finance.view_summary", "club.finance.approve_transaction",
    }),
    GrantBundleCode.FINANCE_RECONCILE: frozenset({
        "club.finance.view_summary", "club.finance.reconcile",
    }),
    GrantBundleCode.FINANCE_EXPORT: frozenset({
        "club.finance.view_summary", "club.finance.export",
    }),
    GrantBundleCode.CONFIDENTIAL_DOCUMENT: frozenset({"club.document.manage_confidential"}),
    GrantBundleCode.AI_EVALUATOR: frozenset({"ai.studio.view", "ai.studio.evaluate"}),
    GrantBundleCode.AI_MANAGER: AI_STUDIO_PERMISSIONS,
}
# Một người không giữ đồng thời hai nhiệm vụ này.
CONFLICTING_DUTIES: tuple[frozenset[str], ...] = (
    frozenset({GrantBundleCode.FINANCE_MAKER, GrantBundleCode.FINANCE_CHECKER}),
)
# Gói cũ gộp cả lập phiếu, duyệt phiếu và tài liệu mật: giữ hiệu lực cho người đã được cấp,
# không cấp mới từ V8.
RETIRED_BUNDLES: frozenset[str] = frozenset({GrantBundleCode.PORTFOLIO_FINANCE_DOC})

BUNDLE_PERMISSION_MAP: dict[str, frozenset[str]] = {
    **DEPUTY_HEAD_BUNDLE_PERMISSIONS,
    **VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS,
    **CLUB_DUTY_PERMISSIONS,
}


_READ_SCOPE: ContextVar[dict | None] = ContextVar("kmg_permission_read_scope", default=None)


@contextmanager
def read_scope():
    """Trong khối này, hồ sơ quyền của mỗi người chỉ đọc từ CSDL một lần. Chỉ dùng cho lượt xem trang."""
    token = _READ_SCOPE.set({})
    try:
        yield
    finally:
        _READ_SCOPE.reset(token)


def forget_permissions(user_id: int) -> None:
    """Quyền vừa đổi: bỏ phần đã đọc của người đó trong lượt xem hiện tại (nếu có)."""
    pham_vi = _READ_SCOPE.get()
    for khoa in [k for k in pham_vi or () if k[1] == user_id]:
        del pham_vi[khoa]


def _read_once(kind: str, user, load):
    pham_vi = _READ_SCOPE.get()
    if pham_vi is None:
        return load()
    khoa = (kind, user.pk)
    if khoa not in pham_vi:
        pham_vi[khoa] = load()
    return pham_vi[khoa].copy()


class PermissionEngine:
    """
    Điểm kiểm tra phân quyền duy nhất tại Backend cho cả Giao diện Web và `/api/v1/`.

    Không bao giờ tin cờ UI; không bao giờ cấp quyền dựa trên `UserSkill` (`INV-01`).
    """

    @staticmethod
    def get_active_appointments(user) -> list[Appointment]:
        if not user or not getattr(user, "is_authenticated", False) or not user.pk:
            return []
        bay_gio = timezone.now()
        return _read_once("appointments", user, lambda: list(
            Appointment.objects.select_related("position", "department")
            .filter(user=user, is_active=True, ended_at__isnull=True, started_at__lte=bay_gio)
            .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=bay_gio))
        ))

    @staticmethod
    def get_active_grants(user) -> list[PermissionGrant]:
        """Các quyền được ủy cho người này và còn hiệu lực lúc này.
        Ủy quyền gắn với một nhiệm kỳ: nhiệm kỳ kết thúc thì quyền cũng tự hết.
        """
        if not user or not getattr(user, "is_authenticated", False) or not user.pk:
            return []
        bay_gio = timezone.now()
        ds_uy_quyen = (
            PermissionGrant.objects.select_related(
                "bound_appointment__position", "department"
            )
            .prefetch_related("custom_permissions")
            .filter(
                grantee=user,
                is_active=True,
                revoked_at__isnull=True,
                starts_at__lte=bay_gio,
                bound_appointment__is_active=True,
                bound_appointment__started_at__lte=bay_gio,
                bound_appointment__ended_at__isnull=True,
            )
            .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=bay_gio))
            .filter(
                Q(bound_appointment__ends_at__isnull=True)
                | Q(bound_appointment__ends_at__gt=bay_gio)
            )
        )
        return _read_once("grants", user, lambda: list(ds_uy_quyen))

    @staticmethod
    def get_active_department_ids(user) -> set[int]:
        if not user or not getattr(user, "is_authenticated", False) or not user.pk:
            return set()
        return {m.department_id for m in PermissionEngine.get_active_memberships(user)}

    @staticmethod
    def get_active_memberships(user) -> list[DepartmentMembership]:
        """Các Ban đang hoạt động mà người này đang sinh hoạt."""
        return _read_once("memberships", user, lambda: list(
            DepartmentMembership.objects.select_related("department").filter(
                user=user, status=DeptMembershipStatus.ACTIVE, department__is_active=True)
        ))

    @classmethod
    def _grants_permissions_for_grant(cls, grant: PermissionGrant) -> set[str]:
        """Đổi gói ủy quyền thành danh sách quyền rồi cắt theo trần của chức vụ.
        Nhờ vậy cấp nhầm gói cũng không trao được quyền vượt mức cho Phó ban, Phó Chủ nhiệm hay thành viên nòng cốt.
        """
        ma_chuc_vu = grant.bound_appointment.position.code
        ds_quyen = set(BUNDLE_PERMISSION_MAP.get(grant.bundle_code, frozenset()))
        if grant.bundle_code == GrantBundleCode.CUSTOM:
            ds_quyen |= {p.code for p in grant.custom_permissions.all()}

        if grant.bundle_code in CLUB_DUTY_PERMISSIONS:
            return set() if ma_chuc_vu == PositionCode.ADVISOR else ds_quyen

        # Áp trần cứng theo chức vụ người nhận ủy quyền
        if ma_chuc_vu == PositionCode.DEPUTY_HEAD:
            ds_quyen -= DEPUTY_HEAD_FORBIDDEN_PERMISSIONS
        elif ma_chuc_vu == PositionCode.VICE_CHAIRMAN:
            ds_quyen -= VICE_CHAIRMAN_FORBIDDEN_PERMISSIONS
        elif ma_chuc_vu != PositionCode.CORE_MEMBER or grant.bundle_code not in CORE_MEMBER_BUNDLES:
            return set()
        return ds_quyen - UNIVERSAL_NEVER_GRANTED

    @classmethod
    def get_department_access_mode(
        cls, user, department: Department, *, _preloaded: dict | None = None
    ) -> str:
        """
        Xác định chế độ truy cập của `user` đối với một `department` cụ thể:
        - `DENIED`: Khách, chưa đăng nhập, tài khoản bị khoá hoặc thành viên bị `SUSPENDED`.
        - `MANAGE`: Chủ nhiệm, Trưởng ban của chính Ban này, Phó ban của Ban này đã có gói ủy quyền,
                    hoặc Phó chủ nhiệm có mảng Vận hành / Nhân sự áp dụng cho Ban này.
        - `MEMBER`: Thành viên đang `ACTIVE` của Ban này (kể cả khi người đó là Trưởng ban của Ban khác!),
                    hoặc Phó ban của Ban này khi chưa có gói ủy quyền quản trị.
        - `READ_ONLY`: Thành viên/cán bộ của Ban khác sang xem chéo ban, hoặc Cố vấn (`ADVISOR`).
        """
        if not user or not getattr(user, "is_authenticated", False) or not user.pk:
            return "DENIED"
        if user.is_locked or user.account_status == AccountStatus.LOCKED:
            return "DENIED"
        if getattr(user, "is_server_admin", False):
            return "MANAGE"
        cm = _preloaded["cm"] if _preloaded is not None else user.club_membership_record
        if cm and cm.status == ClubMembershipStatus.SUSPENDED:
            return "DENIED"

        ds_bo_nhiem = (
            _preloaded["appointments"]
            if _preloaded is not None
            else cls.get_active_appointments(user)
        )
        ma_chuc_vu_toan_clb = {
            a.position.code for a in ds_bo_nhiem if a.scope_type == ScopeType.CLUB
        }
        ma_chuc_vu_ban_nay = {
            a.position.code
            for a in ds_bo_nhiem
            if a.scope_type == ScopeType.DEPARTMENT and a.department_id == department.id
        }

        if PositionCode.CHAIRMAN in ma_chuc_vu_toan_clb:
            return "MANAGE"
        if PositionCode.DEPT_HEAD in ma_chuc_vu_ban_nay:
            return "MANAGE"

        ds_uy_quyen = (
            _preloaded["grants"]
            if _preloaded is not None
            else cls.get_active_grants(user)
        )
        if PositionCode.VICE_CHAIRMAN in ma_chuc_vu_toan_clb:
            for g in ds_uy_quyen:
                if g.bound_appointment.position.code == PositionCode.VICE_CHAIRMAN and (
                    g.department_id is None or g.department_id == department.id
                ):
                    if g.bundle_code not in CLUB_DUTY_PERMISSIONS and (
                        cls._grants_permissions_for_grant(g)
                    ):
                        return "MANAGE"

        ds_tro_giang = {PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER} & set(ma_chuc_vu_ban_nay)
        if ds_tro_giang:
            for g in ds_uy_quyen:
                if (
                    g.bound_appointment.position.code in ds_tro_giang
                    and g.department_id == department.id
                    and g.bundle_code not in CLUB_DUTY_PERMISSIONS
                    and cls._grants_permissions_for_grant(g)
                ):
                    return "MANAGE"
            return "MEMBER"

        ma_ban_dang_hoat_dong = (
            _preloaded["active_dept_ids"]
            if _preloaded is not None
            else cls.get_active_department_ids(user)
        )
        if department.id in ma_ban_dang_hoat_dong and cm and cm.status == ClubMembershipStatus.ACTIVE:
            return "MEMBER"

        if (cm and cm.status == ClubMembershipStatus.ACTIVE and ma_ban_dang_hoat_dong) or ds_bo_nhiem:
            return "READ_ONLY"

        return "DENIED"

    @classmethod
    def authorize(
        cls,
        actor,
        permission_code: str,
        department: Department | None = None,
        target_user=None,
        resource: ResourceAccessRule | None = None,
        *,
        _preloaded: dict | None = None,
    ) -> bool:
        """
        Kiểm tra quyền đa chiều thực tế ở Backend.
        Trả về `True` nếu được phép, `False` nếu bị từ chối.
        """
        # INV-05: Ranh giới bí mật tuyệt đối (kể cả Chủ nhiệm & Admin Server đều bị cấm)
        if permission_code in UNIVERSAL_NEVER_GRANTED:
            return False

        # Kiểm tra tài khoản & trạng thái khoá
        if not actor or not getattr(actor, "is_authenticated", False) or not actor.pk:
            return False
        if actor.is_locked or actor.account_status == AccountStatus.LOCKED:
            return False

        la_quan_tri_may_chu = bool(getattr(actor, "is_server_admin", False))

        # Độc quyền tuyệt đối của Admin Server ("admin server là tôi"):
        # Nâng cấp / miễn nhiệm Chủ nhiệm, Phó chủ nhiệm, Trưởng ban, Cố vấn
        if permission_code in SERVER_ADMIN_EXCLUSIVE_PERMISSIONS:
            return la_quan_tri_may_chu

        # INV-03: Phân tách nhiệm vụ (không tự duyệt / tự bổ nhiệm / tự xác minh skill bản thân)
        if (
            target_user is not None
            and getattr(target_user, "pk", None) == actor.pk
            and permission_code in SELF_FORBIDDEN_ACTIONS
        ):
            return False

        # Kiểm tra ACL cấp tài nguyên nếu truyền kèm resource (Chỉ thị 3.4)
        if resource is not None and not cls.can_access_resource(actor, resource):
            return False

        if la_quan_tri_may_chu:
            return permission_code in PERMISSION_META

        # Thành viên đang bị tạm khoá tư cách CLB không có quyền nghiệp vụ nội bộ
        cm = _preloaded["cm"] if _preloaded is not None else actor.club_membership_record
        if cm and cm.status == ClubMembershipStatus.SUSPENDED:
            return False

        ds_bo_nhiem = (
            _preloaded["appointments"]
            if _preloaded is not None
            else cls.get_active_appointments(actor)
        )
        ds_chuc_vu_clb = {
            a.position.code for a in ds_bo_nhiem if a.scope_type == ScopeType.CLUB
        }
        ma_ban_dang_hoat_dong = (
            _preloaded["active_dept_ids"]
            if _preloaded is not None
            else cls.get_active_department_ids(actor)
        )
        # Chỉ mở chức năng Thành viên sau khi đã được nâng role VÀ phân vào ít nhất 1 Ban đang hoạt động
        la_thanh_vien_clb_hieu_luc = bool(
            cm and cm.status == ClubMembershipStatus.ACTIVE and bool(ma_ban_dang_hoat_dong)
        )

        # Nếu là Guest / Ứng viên chưa được nâng role + phân Ban và không giữ chức vụ nào -> Từ chối
        if not la_thanh_vien_clb_hieu_luc and not ds_bo_nhiem:
            return False

        # INV-04: Cố vấn thuần tuý (không kiêm nhiệm chức điều hành và không phải TV thường đang thao tác cá nhân)
        ds_chuc_vu_dieu_hanh = {
            PositionCode.CHAIRMAN,
            PositionCode.VICE_CHAIRMAN,
            PositionCode.DEPT_HEAD,
            PositionCode.DEPUTY_HEAD,
            PositionCode.CORE_MEMBER,
        }
        co_dieu_hanh_hoac_thanh_vien = la_thanh_vien_clb_hieu_luc or any(
            a.position.code in ds_chuc_vu_dieu_hanh for a in ds_bo_nhiem
        )
        if PositionCode.ADVISOR in ds_chuc_vu_clb and not co_dieu_hanh_hoac_thanh_vien:
            return permission_code in ADVISOR_ALLOWED_READ_PERMISSIONS

        # 1. Chủ nhiệm CLB (`CHAIRMAN`) — có toàn quyền điều hành CLB,
        #    TRỪ các quyền độc quyền Admin Server (nâng cấp Chủ nhiệm / Phó CN / Trưởng ban), INV-03 & INV-05
        if PositionCode.CHAIRMAN in ds_chuc_vu_clb:
            return (
                permission_code in PERMISSION_META
                and permission_code not in SERVER_ADMIN_EXCLUSIVE_PERMISSIONS
            )

        ds_uy_quyen = (
            _preloaded["grants"]
            if _preloaded is not None
            else cls.get_active_grants(actor)
        )

        # 2. Phó chủ nhiệm CLB (`VICE_CHAIRMAN`) — Baseline + Mảng phụ trách được Chủ nhiệm giao - Trần cứng
        if PositionCode.VICE_CHAIRMAN in ds_chuc_vu_clb:
            if permission_code in VICE_CHAIRMAN_BASELINE_PERMISSIONS:
                return True
            if permission_code not in VICE_CHAIRMAN_FORBIDDEN_PERMISSIONS:
                for g in ds_uy_quyen:
                    if g.bound_appointment.position.code == PositionCode.VICE_CHAIRMAN:
                        if department is not None and g.department_id not in (
                            None,
                            department.id,
                        ):
                            continue
                        if permission_code in cls._grants_permissions_for_grant(g):
                            return True

        # 2b. Nhiệm vụ tài chính / tài liệu mật được giao riêng cho một chức vụ đang có hiệu lực
        for g in ds_uy_quyen:
            if (
                g.bundle_code in CLUB_DUTY_PERMISSIONS
                and permission_code in cls._grants_permissions_for_grant(g)
            ):
                return True

        # 3. Cố vấn kiêm nhiệm (nếu vừa là Cố vấn vừa có thẻ thành viên): vẫn hưởng quyền đọc giám sát
        if PositionCode.ADVISOR in ds_chuc_vu_clb and permission_code in ADVISOR_ALLOWED_READ_PERMISSIONS:
            return True

        # 4. Các quyền cấp Ban (`ScopeType.DEPARTMENT`) bắt buộc đối chiếu đúng `department`!
        thong_tin_kem = PERMISSION_META.get(permission_code)
        if thong_tin_kem and thong_tin_kem["scope_type"] == ScopeType.DEPARTMENT:
            if department is None:
                return False

            chuc_vu_cap_ban = {
                a.position.code
                for a in ds_bo_nhiem
                if a.scope_type == ScopeType.DEPARTMENT and a.department_id == department.id
            }

            # 4a. Trưởng ban tại CHÍNH Ban này (sang Ban khác dept_positions sẽ rỗng!)
            if PositionCode.DEPT_HEAD in chuc_vu_cap_ban:
                if permission_code in DEPT_HEAD_OWN_DEPT_PERMISSIONS:
                    return True

            # 4b. Phó ban tại CHÍNH Ban này: Baseline + Gói ủy quyền còn hạn tại Ban này
            if PositionCode.DEPUTY_HEAD in chuc_vu_cap_ban:
                if permission_code in DEPUTY_HEAD_BASELINE_PERMISSIONS:
                    return True
                if permission_code not in DEPUTY_HEAD_FORBIDDEN_PERMISSIONS:
                    for g in ds_uy_quyen:
                        if (
                            g.bound_appointment.position.code == PositionCode.DEPUTY_HEAD
                            and g.department_id == department.id
                            and permission_code in cls._grants_permissions_for_grant(g)
                        ):
                            return True

            # Thành viên nòng cốt: chỉ những gói được giao, không có quyền mặc định thêm.
            if PositionCode.CORE_MEMBER in chuc_vu_cap_ban and any(
                g.bound_appointment.position.code == PositionCode.CORE_MEMBER
                and g.department_id == department.id
                and permission_code in cls._grants_permissions_for_grant(g)
                for g in ds_uy_quyen
            ):
                return True

            # 4c. Thành viên đang ACTIVE tại Ban này (bao gồm cả Trưởng ban A đang làm TV thường ở Ban B)
            if department.id in ma_ban_dang_hoat_dong:
                if permission_code in MEMBER_IN_OWN_DEPT_PERMISSIONS:
                    return True

            # 4d. Thành viên / Cán bộ của Ban khác ghé sang Ban này -> CHỈ READ_ONLY!
            if la_thanh_vien_clb_hieu_luc or ds_bo_nhiem:
                if permission_code in CROSS_DEPT_READ_ONLY_PERMISSIONS:
                    return True

            return False

        # 5. Một số quyền xem cấp CLB chung cho mọi thành viên chính thức đang ACTIVE
        if la_thanh_vien_clb_hieu_luc and permission_code in {"club.event.view_internal"}:
            return True

        return False

    @classmethod
    def can_access_resource(cls, actor, rule: ResourceAccessRule) -> bool:
        """
        Kiểm tra quyền truy cập tài nguyên/tài liệu theo từng mức phân loại (Chỉ thị 3.4).

        TUYỆT ĐỐI KHÔNG kiểm tra `UserSkill` (`Skill != Permission` — `INV-01`)!
        """
        if not actor or not getattr(actor, "is_authenticated", False) or not actor.pk:
            return False
        if actor.is_locked or actor.account_status == AccountStatus.LOCKED:
            return False
        if getattr(actor, "is_server_admin", False):
            return True
        cm = actor.club_membership_record
        if cm and cm.status == ClubMembershipStatus.SUSPENDED:
            return False

        ds_bo_nhiem = cls.get_active_appointments(actor)
        ds_chuc_vu_clb = {
            a.position.code for a in ds_bo_nhiem if a.scope_type == ScopeType.CLUB
        }
        ma_ban_dang_hoat_dong = cls.get_active_department_ids(actor)
        la_thanh_vien_clb_hieu_luc = bool(
            cm and cm.status == ClubMembershipStatus.ACTIVE and bool(ma_ban_dang_hoat_dong)
        )

        if not la_thanh_vien_clb_hieu_luc and not ds_bo_nhiem:
            return False

        # Chủ nhiệm hoặc người tạo tài nguyên
        if PositionCode.CHAIRMAN in ds_chuc_vu_clb:
            return True
        if rule.created_by_id and rule.created_by_id == actor.pk:
            return True

        # Mức 1: Tài nguyên chung toàn CLB
        if rule.classification == ResourceClassification.PUBLIC_CLUB:
            return True

        # Mức 4: Tài liệu mật Ban Chủ nhiệm
        if rule.classification == ResourceClassification.EXECUTIVE_CONFIDENTIAL:
            if PositionCode.ADVISOR in ds_chuc_vu_clb:
                return True
            if cls.authorize(actor, "club.document.manage_confidential"):
                return True
            return rule.allowed_users.filter(pk=actor.pk).exists()

        # Trưởng ban (hoặc Phó ban được ủy quyền quản lý tài liệu) của chính Ban sở hữu tài nguyên
        if rule.department_id:
            if cls.authorize(actor, "dept.document.manage", department=rule.department):
                return True

        # Mức 2: Nội bộ Ban -> thành viên đang ACTIVE thuộc Ban đó (xem chéo ban READ_ONLY bị chặn)
        if rule.classification == ResourceClassification.DEPARTMENT_INTERNAL:
            if rule.department_id and rule.department_id in cls.get_active_department_ids(actor):
                return True
            return rule.allowed_users.filter(pk=actor.pk).exists()

        # Mức 3: Tài liệu mật theo ACL (`RESTRICTED_ACL`) -> CHỈ người/chức vụ được cấp quyền tường minh!
        if rule.classification == ResourceClassification.RESTRICTED_ACL:
            if rule.allowed_users.filter(pk=actor.pk).exists():
                return True
            ma_chuc_vu_hieu_luc = [
                a.position_id
                for a in ds_bo_nhiem
                if a.scope_type == ScopeType.CLUB
                or (rule.department_id and a.department_id == rule.department_id)
            ]
            if ma_chuc_vu_hieu_luc and rule.allowed_positions.filter(pk__in=ma_chuc_vu_hieu_luc).exists():
                return True
            return False

        return False

    @classmethod
    def require(
        cls,
        actor,
        permission_code: str,
        department: Department | None = None,
        target_user=None,
        resource: ResourceAccessRule | None = None,
    ) -> None:
        """Ném `PermissionDenied` (HTTP 403) với thông điệp rõ ràng nếu không đủ quyền."""
        if not cls.authorize(
            actor,
            permission_code,
            department=department,
            target_user=target_user,
            resource=resource,
        ):
            if permission_code in SERVER_ADMIN_EXCLUSIVE_PERMISSIONS:
                raise PermissionDenied(
                    "Chỉ Quản trị viên được bổ nhiệm hoặc miễn nhiệm "
                    "Chủ nhiệm và Cố vấn."
                )
            chu_pham_vi = f" trong phạm vi {department.name}" if department else ""
            raise PermissionDenied(
                f"Bạn không có quyền '{permission_code}'{chu_pham_vi}."
            )

    @classmethod
    def preload_actor_permissions(cls, user) -> dict:
        """Nạp một lần toàn bộ quyền đang hiệu lực để dùng cho nhiều lần kiểm trong cùng yêu cầu."""
        da_dang_nhap = getattr(user, "is_authenticated", False) and user.pk
        ds_tu_cach_o_ban = cls.get_active_memberships(user) if da_dang_nhap else []
        return {
            "cm": user.club_membership_record if da_dang_nhap else None,
            "appointments": cls.get_active_appointments(user),
            "grants": cls.get_active_grants(user),
            "active_dept_ids": {dm.department_id for dm in ds_tu_cach_o_ban},
            "department_memberships": ds_tu_cach_o_ban,
        }

    @classmethod
    def departments_where(cls, user, code: str, *, _preloaded=None) -> list[Department]:
        """Các Ban đang hoạt động mà người này có quyền `code`. Người điều phối toàn CLB có mọi Ban."""
        da_nap_san = _preloaded if _preloaded is not None else cls.preload_actor_permissions(user)
        ds_phong_ban = Department.objects.filter(is_active=True)
        if cls.authorize(user, "club.dept.supervise_ops", _preloaded=da_nap_san):
            return list(ds_phong_ban)
        return [d for d in ds_phong_ban if cls.authorize(user, code, department=d, _preloaded=da_nap_san)]

    @classmethod
    def summarize_actor_context(cls, user, *, _preloaded=None) -> dict:
        """Tổng hợp toàn bộ tư cách, chức vụ, ban và quyền hiệu lực để hiển thị UI & `/api/v1/auth/me/`."""
        da_nap_san = _preloaded if _preloaded is not None else cls.preload_actor_permissions(user)
        ds_bo_nhiem = da_nap_san["appointments"]
        ds_uy_quyen = da_nap_san["grants"]
        cm = da_nap_san["cm"]
        ds_tu_cach_o_ban = da_nap_san["department_memberships"]
        return {
            "club_status": cm.status if cm else "GUEST",
            "member_code": cm.member_code if cm else None,
            "is_server_admin": bool(getattr(user, "is_server_admin", False)),
            "appointments": [
                {
                    "id": a.id,
                    "position_code": a.position.code,
                    "position_name": a.position.name,
                    "scope_type": a.scope_type,
                    "department_id": a.department_id,
                    "department_name": a.department.name if a.department_id else None,
                    "department_slug": a.department.slug if a.department_id else None,
                    "term_label": a.term_label,
                    "title_note": a.title_note,
                    "ends_at": a.ends_at.isoformat() if a.ends_at else None,
                }
                for a in ds_bo_nhiem
            ],
            "departments": [
                {
                    "id": dm.department.id,
                    "code": dm.department.code,
                    "name": dm.department.name,
                    "slug": dm.department.slug,
                    "is_demo": dm.department.is_demo,
                    "access_mode": cls.get_department_access_mode(
                        user, dm.department, _preloaded=da_nap_san
                    ),
                }
                for dm in ds_tu_cach_o_ban
            ],
            "grants": [
                {
                    "id": g.id,
                    "bundle_code": g.bundle_code,
                    "bundle_label": g.get_bundle_code_display(),
                    "scope_type": g.scope_type,
                    "department_name": g.department.name if g.department_id else "Toàn CLB",
                    "expires_at": g.expires_at.isoformat() if g.expires_at else None,
                    "effective_permissions": sorted(cls._grants_permissions_for_grant(g)),
                }
                for g in ds_uy_quyen
            ],
            "can_access_club_governance": any(
                cls.authorize(user, ma, _preloaded=da_nap_san)
                for ma in (
                    "server.leadership.manage",
                    "club.member.approve",
                    "club.dept.supervise_ops",
                    "club.event.approve",
                    "club.finance.approve_transaction",
                    "club.evaluation.finalize",
                )
            ),
            "can_access_club_finance": any(
                cls.authorize(user, ma, _preloaded=da_nap_san)
                for ma in (
                    "club.finance.view_summary",
                    "club.finance.create_transaction",
                    "club.finance.approve_transaction",
                    "club.finance.reconcile",
                )
            ),
            "can_export_club_reports": cls.authorize(
                user, "club.report.export", _preloaded=da_nap_san
            ),
            "can_manage_server_leadership": cls.authorize(
                user, "server.leadership.manage", _preloaded=da_nap_san
            ),
            "is_advisor": any(a.position.code == PositionCode.ADVISOR for a in ds_bo_nhiem),
            "is_chairman": any(a.position.code == PositionCode.CHAIRMAN for a in ds_bo_nhiem),
            "is_vice_chairman": any(
                a.position.code == PositionCode.VICE_CHAIRMAN for a in ds_bo_nhiem
            ),
        }


def position_title(appointment) -> str:
    """Tên chức vụ kèm Ban, đọc như cách nói hằng ngày: "Trưởng ban Kỹ thuật", "Thành viên nòng cốt Ban Kỹ thuật"."""
    ten, phong_ban = appointment.position.name, appointment.department
    if phong_ban is None or appointment.position.scope_type == ScopeType.CLUB:
        return ten
    return f"{ten} {phong_ban.name.removeprefix('Ban ') if ten.endswith('ban') else phong_ban.name}"


def position_label(user, appointments=None) -> str:
    """Tên chức vụ đang có hiệu lực; chưa giữ chức vụ thì dùng tư cách tài khoản."""
    appointments = PermissionEngine.get_active_appointments(user) if appointments is None else appointments
    return ", ".join(map(position_title, appointments)) or user.get_role_display()


def club_member_required(view_func):
    """Decorator bắt buộc người dùng có quyền truy cập Không gian Nội bộ CLB."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.has_active_club_access:
            raise PermissionDenied(
                "Khu vực này chỉ dành cho thành viên chính thức và ban điều hành CLB KMG."
            )
        return view_func(request, *args, **kwargs)

    return wrapper


def api_login_required(view_func):
    """Decorator chuẩn cho `/api/v1/` trả JSON Envelope `401` khi chưa đăng nhập."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {
                    "ok": False,
                    "error": {
                        "code": "AUTHENTICATION_REQUIRED",
                        "message": "Bạn cần đăng nhập để gọi API này.",
                        "details": {},
                    },
                },
                status=401,
            )
        return view_func(request, *args, **kwargs)

    return wrapper


def api_login_before_csrf(view_func):
    """Chưa đăng nhập thì trả JSON 401 trước, sau đó mới kiểm CSRF cho người đã đăng nhập."""
    return csrf_exempt(api_login_required(csrf_protect(view_func)))


def require_club_api_access(user):
    """Chặn API nội bộ với người ngoài, vẫn giữ quyền của người đang giữ chức và quản trị máy chủ."""
    if not user.has_active_club_access or (
        not user.is_server_admin and user.club_status == ClubMembershipStatus.PENDING
    ):
        raise PermissionDenied("API này chỉ dành cho thành viên và ban điều hành CLB KMG.")


def api_club_access_required(view_func):
    """Kiểm quyền vào CLB bên trong bộ xử lý lỗi JSON của API."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        require_club_api_access(request.user)
        return view_func(request, *args, **kwargs)

    return wrapper
