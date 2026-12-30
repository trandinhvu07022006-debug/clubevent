"""
Tầng Nghiệp vụ Tổ chức, Nhân sự Đa Ban, Bổ nhiệm, Ủy quyền & Lịch sử Thành viên.

Mọi thao tác thay đổi trạng thái tổ chức đều:
1. Kiểm tra `PermissionEngine` tại Backend.
2. Thực thi trong `transaction.atomic()` với khóa dòng chống race condition.
3. Ghi Sổ cái bất biến `MemberLifecycleEvent` (Chỉ thị 3.2) và `AuditLog`.
4. Tăng `User.authz_version` để thu hồi/cập nhật quyền tức thời (`INV-06`).
"""
from __future__ import annotations

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, Role, User

from .sync import best_effort, mirror_all_departments, mirror_membership

from .models import (
    ApplicationStatus,
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    GrantBundleCode,
    LifecycleEventType,
    MemberLifecycleEvent,
    MembershipApplication,
    MembershipStanding,
    Permission,
    PermissionGrant,
    PolicyVersion,
    Position,
    PositionCode,
    PositionPermission,
    ScopeType,
    Skill,
    SkillCategory,
    SkillVerificationStatus,
    UserSkill,
)
from .permissions import (
    CLUB_DUTY_PERMISSIONS,
    CONFLICTING_DUTIES,
    CORE_MEMBER_BUNDLES,
    DEPUTY_HEAD_BASELINE_PERMISSIONS,
    DEPUTY_HEAD_BUNDLE_PERMISSIONS,
    DEPT_HEAD_OWN_DEPT_PERMISSIONS,
    MEMBER_IN_OWN_DEPT_PERMISSIONS,
    PERMISSIONS_CATALOG,
    PermissionEngine,
    RETIRED_BUNDLES,
    SERVER_ADMIN_EXCLUSIVE_PERMISSIONS,
    VICE_CHAIRMAN_BASELINE_PERMISSIONS,
    VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS,
)


class GovernanceError(Exception):
    """Lỗi vi phạm quy tắc nghiệp vụ tổ chức / phân quyền CLB."""

    def __init__(self, message: str, code: str = "VALIDATION_ERROR"):
        super().__init__(message)
        self.code = code


def record_lifecycle_event(
    user: User,
    event_type: str,
    title: str,
    actor: User | None = None,
    department: Department | None = None,
    note: str = "",
    metadata: dict | None = None,
) -> MemberLifecycleEvent:
    """Ghi một mốc bất biến vào lịch sử vòng đời thành viên (Chỉ thị 3.2)."""
    return MemberLifecycleEvent.objects.create(
        user=user,
        event_type=event_type,
        department=department,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        title=title[:200],
        note=(note or "")[:255],
        metadata=metadata or {},
    )


def holders(code: str) -> list[User]:
    """Những người đang giữ một quyền cấp CLB qua nhiệm kỳ còn hiệu lực, dùng để báo việc chờ duyệt."""
    return [nguoi_dung for nguoi_dung in in_office() if PermissionEngine.authorize(nguoi_dung, code)]


def in_office():
    """Tài khoản đang giữ ít nhất một chức vụ còn hiệu lực."""
    bay_gio = timezone.now()
    return User.objects.filter(is_locked=False, pk__in=Appointment.objects.filter(
        is_active=True, ended_at__isnull=True, started_at__lte=bay_gio).filter(
        Q(ends_at__isnull=True) | Q(ends_at__gt=bay_gio)).values("user_id"))


def _generate_next_member_code(year: int | None = None) -> str:
    """Sinh mã thành viên tuần tự `KMG-YYYY-NNNN` an toàn trong transaction."""
    yr = year or timezone.localdate().year
    tien_to = f"KMG-{yr}-"
    cuoi_cung = (
        ClubMembership.objects.select_for_update()
        .filter(member_code__startswith=tien_to)
        .order_by("-member_code")
        .first()
    )
    day_so = 1
    if cuoi_cung:
        phan_duoi = cuoi_cung.member_code[len(tien_to):]
        if phan_duoi.isdigit():
            day_so = int(phan_duoi) + 1
    return f"{tien_to}{day_so:04d}"


@transaction.atomic
def bootstrap_organization_catalog() -> dict:
    """
    Khởi tạo (idempotent) toàn bộ danh mục chuẩn của KMG Platform:
    - 3 Ban dự kiến (Truyền thông sự kiện, Chuyên môn, Kỹ thuật).
    - 6 Chức vụ chuẩn & toàn bộ mã quyền nguyên tử `D04 v1.1`.
    - Danh mục Kỹ năng nghệ thuật/kỹ thuật.
    - Chính sách vận hành v1 (bao gồm Quyết định A3 cho RSVP Sự kiện cấp CLB).
    """
    mo_ta_cac_ban = [
        (
            "MEDIA_EVENT",
            "Ban Truyền thông sự kiện",
            "truyen-thong-su-kien",
            "Phụ trách hình ảnh thương hiệu, truyền thông đa kênh, kịch bản và điều phối sự kiện âm nhạc.",
            "bi-megaphone",
            False,
            ["Ấn phẩm Poster", "Quay dựng Recap", "Kịch bản Sân khấu", "Đối ngoại & Tài trợ"],
            1,
        ),
        (
            "SPECIALTY",
            "Ban Chuyên môn",
            "chuyen-mon",
            "Trái tim nghệ thuật của KMG: đào tạo thanh nhạc, nhạc cụ, hòa âm phối khí và dàn dựng tiết mục.",
            "bi-music-note-beamed",
            False,
            ["Vocal", "Guitar & Bass", "Keyboard", "Drums & Percussion", "Hòa âm Band"],
            2,
        ),
        (
            "TECHNICAL",
            "Ban Kỹ thuật",
            "ky-thuat",
            "Phụ trách âm thanh live (FOH/Monitor), ánh sáng sân khấu, thu âm và hạ tầng thiết bị biểu diễn.",
            "bi-sliders",
            False,
            ["Sound Mixing", "Ánh sáng Sân khấu", "Livestream & Thu âm", "Bảo trì Thiết bị"],
            3,
        ),
    ]
    ds_phong_ban = {}
    for ma, ten, duong_dan_ngan, mo_ta_ngan, bieu_tuong, la_ban_mau, ds_hang_muc, thu_tu in mo_ta_cac_ban:
        # Không ghi đè tên, cấu hình hoặc trạng thái Ban đã được quản trị viên sửa.
        ban, _ = Department.objects.get_or_create(
            code=ma,
            defaults={
                "name": ten,
                "slug": duong_dan_ngan,
                "short_description": mo_ta_ngan,
                "description": mo_ta_ngan,
                "icon": bieu_tuong,
                "is_demo": la_ban_mau,
                "custom_categories": ds_hang_muc,
                "display_order": thu_tu,
            },
        )
        ds_phong_ban[ma] = ban

    mo_ta_chuc_vu = [
        (PositionCode.CHAIRMAN, "Chủ nhiệm CLB", ScopeType.CLUB, True, True, False, 1),
        (PositionCode.VICE_CHAIRMAN, "Phó chủ nhiệm CLB", ScopeType.CLUB, True, False, False, 2),
        (PositionCode.ADVISOR, "Cố vấn CLB", ScopeType.CLUB, False, False, True, 3),
        (PositionCode.DEPT_HEAD, "Trưởng ban", ScopeType.DEPARTMENT, True, True, False, 4),
        (PositionCode.DEPUTY_HEAD, "Phó ban", ScopeType.DEPARTMENT, True, False, False, 5),
        (PositionCode.CORE_MEMBER, "Thành viên nòng cốt", ScopeType.DEPARTMENT, False, False, False, 6),
    ]
    ds_chuc_danh = {}
    for ma, ten, pham_vi, la_can_bo, la_chuc_duy_nhat, la_chi_doc, thu_hang in mo_ta_chuc_vu:
        chuc_vu, _ = Position.objects.update_or_create(
            code=ma,
            defaults={
                "name": ten,
                "scope_type": pham_vi,
                "is_officer": la_can_bo,
                "is_singleton": la_chuc_duy_nhat,
                "is_read_only": la_chi_doc,
                "rank_order": thu_hang,
            },
        )
        ds_chuc_danh[ma] = chuc_vu

    ds_quyen_mau = {}
    for ma, ten, phan_he, pham_vi, co_tat_thong_bao in PERMISSIONS_CATALOG:
        quyen, _ = Permission.objects.update_or_create(
            code=ma,
            defaults={
                "name": ten,
                "module": phan_he,
                "scope_type": pham_vi,
                "is_mutation": co_tat_thong_bao,
            },
        )
        ds_quyen_mau[ma] = quyen

    # Gắn quyền mặc định vào bảng PositionPermission để tra cứu minh bạch trên DB
    # Lưu ý: SERVER_ADMIN_EXCLUSIVE_PERMISSIONS chỉ thuộc về Admin Server, không gán cho Chủ nhiệm!
    bang_doi_chieu_goc = {
        PositionCode.CHAIRMAN: set(ds_quyen_mau.keys()) - set(SERVER_ADMIN_EXCLUSIVE_PERMISSIONS),
        PositionCode.VICE_CHAIRMAN: set(VICE_CHAIRMAN_BASELINE_PERMISSIONS),
        PositionCode.DEPT_HEAD: set(DEPT_HEAD_OWN_DEPT_PERMISSIONS),
        PositionCode.DEPUTY_HEAD: set(DEPUTY_HEAD_BASELINE_PERMISSIONS),
        PositionCode.CORE_MEMBER: set(MEMBER_IN_OWN_DEPT_PERMISSIONS),
    }
    PositionPermission.objects.filter(
        position=ds_chuc_danh[PositionCode.CHAIRMAN],
        permission__code__in=SERVER_ADMIN_EXCLUSIVE_PERMISSIONS,
    ).delete()
    for ma_chuc_vu, ds_ma in bang_doi_chieu_goc.items():
        chuc_vu = ds_chuc_danh[ma_chuc_vu]
        for ma_quyen_ngan in ds_ma:
            if ma_quyen_ngan in ds_quyen_mau:
                PositionPermission.objects.get_or_create(
                    position=chuc_vu,
                    permission=ds_quyen_mau[ma_quyen_ngan],
                )

    # Danh mục Kỹ năng KMG
    cay_ky_nang = [
        (
            "VOCAL",
            "Thanh nhạc (Vocal)",
            ds_phong_ban["SPECIALTY"],
            1,
            [
                ("VOCAL_LEAD", "Lead Vocal"),
                ("VOCAL_HARMONY", "Bè / Harmony"),
                ("RAP", "Rap / Spoken Word"),
            ],
        ),
        (
            "INSTRUMENT",
            "Nhạc cụ biểu diễn",
            ds_phong_ban["SPECIALTY"],
            2,
            [
                ("GUITAR_ACOUSTIC", "Guitar Acoustic"),
                ("GUITAR_ELECTRIC", "Guitar Electric"),
                ("BASS", "Guitar Bass"),
                ("PIANO_KEYBOARD", "Piano / Keyboard"),
                ("DRUMS_CAJON", "Trống (Drums / Cajon)"),
                ("VIOLIN", "Violin"),
            ],
        ),
        (
            "MEDIA_PROD",
            "Truyền thông & Sản xuất sự kiện",
            ds_phong_ban["MEDIA_EVENT"],
            3,
            [
                ("GRAPHIC_DESIGN", "Thiết kế Đồ hoạ / Poster"),
                ("PHOTO_VIDEO", "Chụp ảnh & Quay dựng"),
                ("CONTENT_COPY", "Sáng tạo Nội dung / Kịch bản"),
                ("STAGE_MC", "MC & Điều phối sân khấu"),
            ],
        ),
        (
            "AUDIO_STAGE",
            "Kỹ thuật Âm thanh & Ánh sáng",
            ds_phong_ban["TECHNICAL"],
            4,
            [
                ("LIVE_SOUND", "Live Sound Mixing (FOH)"),
                ("STAGE_LIGHTING", "Ánh sáng sân khấu"),
                ("AUDIO_RECORDING", "Thu âm & Hậu kỳ Audio"),
            ],
        ),
    ]
    for ma_hang_muc, ten_hang_muc, ban, thu_tu, ds_ky_nang in cay_ky_nang:
        hang_muc, _ = SkillCategory.objects.update_or_create(
            code=ma_hang_muc,
            defaults={"name": ten_hang_muc, "department": ban, "display_order": thu_tu},
        )
        for ma_ky_nang_mau, ten_ky_nang_mau in ds_ky_nang:
            Skill.objects.update_or_create(
                code=ma_ky_nang_mau,
                defaults={"category": hang_muc, "name": ten_ky_nang_mau},
            )

    # Chính sách vận hành CLB (Quyết định A3 & Ngưỡng kỷ luật)
    PolicyVersion.objects.get_or_create(
        policy_key="CLUB_EVENT_DEFAULT_RSVP",
        version_number=1,
        defaults={
            "title": "Chính sách phản hồi mặc định cho Sự kiện cấp CLB",
            "config": {
                "before_deadline_status": "PENDING_RESPONSE",
                "reminders_hours_before_deadline": [48, 12],
                "at_deadline_transition_to": "AUTO_COMMITTED",
                "allow_excused_opt_out_before_deadline": True,
            },
            "is_current": True,
        },
    )
    PolicyVersion.objects.get_or_create(
        policy_key="VIOLATION_THRESHOLD_SEMESTER",
        version_number=1,
        defaults={
            "title": "Ngưỡng cảnh báo vi phạm chuyên cần trong kỳ hoạt động",
            "config": {
                "window_months": 6,
                "warning_threshold_exceeded_after": 3,
                "exclude_exempted": True,
                "count_auto_committed_no_show": True,
                "auto_lock_forbidden": True,
            },
            "is_current": True,
        },
    )
    return {"departments": ds_phong_ban, "positions": ds_chuc_danh}


def ensure_organization_catalog() -> None:
    """Nạp danh mục khi còn thiếu. Dùng ở các trang quản trị để không ghi lại toàn bộ mỗi lần mở."""
    if (
        Position.objects.count() < len(PositionCode.values)
        or Permission.objects.count() < len(PERMISSIONS_CATALOG)
        or not Department.objects.exists()
    ):
        bootstrap_organization_catalog()


# ---------------------------------------------------------------------------
# QUY TRÌNH GIA NHẬP & ĐA BAN (`WF01`, `WF02`, `WF05`)
# ---------------------------------------------------------------------------
@transaction.atomic
def submit_membership_application(
    user: User,
    primary_department: Department,
    motivation: str,
    secondary_department: Department | None = None,
    declared_skills_text: str = "",
    portfolio_url: str = "",
) -> MembershipApplication:
    """Guest nộp đơn xin gia nhập CLB KMG (`WF01`)."""
    cm = user.club_membership_record
    if cm and cm.status == ClubMembershipStatus.ACTIVE:
        raise GovernanceError("Bạn đã là thành viên chính thức của CLB KMG.")
    if MembershipApplication.objects.filter(
        user=user,
        status__in=[ApplicationStatus.SUBMITTED, ApplicationStatus.DEPT_SCREENED],
    ).exists():
        raise GovernanceError("Bạn đang có một hồ sơ ứng tuyển chờ xét duyệt.")
    if secondary_department and secondary_department.id == primary_department.id:
        secondary_department = None

    don = MembershipApplication.objects.create(
        user=user,
        primary_department=primary_department,
        secondary_department=secondary_department,
        declared_skills_text=declared_skills_text.strip()[:255],
        motivation=motivation.strip()[:1500],
        portfolio_url=portfolio_url.strip(),
    )
    AuditLog.write(user, "Nộp đơn ứng tuyển CLB", primary_department.name)
    return don


@transaction.atomic
def screen_membership_application(
    actor: User,
    application: MembershipApplication,
    note: str = "",
) -> MembershipApplication:
    """Trưởng ban (hoặc Phó ban có gói HR Screening) sơ duyệt hồ sơ ứng viên của Ban mình."""
    PermissionEngine.require(
        actor,
        "dept.member.screen",
        department=application.primary_department,
        target_user=application.user,
    )
    if application.status != ApplicationStatus.SUBMITTED:
        raise GovernanceError("Chỉ có thể sơ duyệt đơn ở trạng thái Mới nộp.")
    application.status = ApplicationStatus.DEPT_SCREENED
    application.screening_note = note.strip()[:255]
    application.screened_by = actor
    application.screened_at = timezone.now()
    application.save(
        update_fields=["status", "screening_note", "screened_by", "screened_at"]
    )
    AuditLog.write(
        actor,
        "Sơ duyệt ứng viên Ban",
        application.user.public_name,
        note=f"{application.primary_department.name}: {application.screening_note}",
    )
    return application


@transaction.atomic
def approve_club_member(
    actor: User,
    target_user: User,
    departments: list[Department],
    application: MembershipApplication | None = None,
    note: str = "",
) -> ClubMembership:
    """
    Chủ nhiệm (hoặc Phó CN mảng Nhân sự) phê duyệt thành viên chính thức CLB,
    cấp `member_code` (`KMG-YYYY-NNNN`) và kích hoạt `DepartmentMembership` đa ban.
    """
    PermissionEngine.require(actor, "club.member.approve", target_user=target_user)
    if not departments:
        raise GovernanceError("Thành viên chính thức phải thuộc ít nhất 01 Ban.")
    return activate_membership(
        actor, target_user, departments, application=application, note=note
    )


@transaction.atomic
def activate_membership(
    actor: User,
    target_user: User,
    departments: list[Department],
    application: MembershipApplication | None = None,
    note: str = "",
) -> ClubMembership:
    """
    Kích hoạt tư cách thành viên sau khi quy trình gọi đã kiểm tra thẩm quyền.

    Dùng chung cho phê duyệt trực tiếp và đơn tuyển được nhận, để mọi con đường gia nhập
    tạo ra cùng một bộ hồ sơ: `ClubMembership`, `DepartmentMembership`, Ban chính, nhóm chat.
    """
    cm = ClubMembership.objects.select_for_update().filter(user=target_user).first()
    quay_lai_clb = cm is not None and cm.status in (ClubMembershipStatus.LEFT, ClubMembershipStatus.ALUMNI)
    if cm is None:
        cm = ClubMembership.objects.create(
            user=target_user,
            member_code=_generate_next_member_code(),
            status=ClubMembershipStatus.ACTIVE,
            approved_by=actor,
        )
    else:
        if cm.standing == MembershipStanding.EXPELLED and not PermissionEngine.authorize(
                actor, "club.member.expel_permanent", target_user=target_user):
            raise GovernanceError("Người này từng bị khai trừ. Chỉ Chủ nhiệm được duyệt tái gia nhập.")
        cm.status = ClubMembershipStatus.ACTIVE
        cm.standing = ""
        cm.suspended_until = None
        cm.suspended_reason = ""
        cm.left_at = None
        cm.approved_by = actor
        cm.save(
            update_fields=[
                "status",
                "standing",
                "suspended_until",
                "suspended_reason",
                "left_at",
                "approved_by",
                "updated_at",
            ]
        )

    record_lifecycle_event(
        user=target_user,
        event_type=LifecycleEventType.REJOINED if quay_lai_clb else LifecycleEventType.APPROVED_CLUB,
        actor=actor,
        title=f"Tái gia nhập KMG ({cm.member_code})" if quay_lai_clb
        else f"Được phê duyệt là Thành viên chính thức KMG ({cm.member_code})",
        note=note,
        metadata={"member_code": cm.member_code},
    )

    for ban in departments:
        dm, moi_tao = DepartmentMembership.objects.update_or_create(
            user=target_user,
            department=ban,
            defaults={
                "status": DeptMembershipStatus.ACTIVE,
                "left_at": None,
                "note": note[:255],
            },
        )
        record_lifecycle_event(
            user=target_user,
            event_type=LifecycleEventType.JOINED_DEPT,
            actor=actor,
            department=ban,
            title=f"Gia nhập {ban.name}",
            note=note,
        )

    if application is not None:
        application.status = ApplicationStatus.APPROVED
        application.reviewed_by = actor
        application.reviewed_at = timezone.now()
        application.decision_note = note[:255]
        application.save(
            update_fields=["status", "reviewed_by", "reviewed_at", "decision_note"]
        )
    else:
        # Nếu nâng cấp trực tiếp từ danh sách Khách, tự động đóng các đơn ứng tuyển đang chờ (nếu có)
        MembershipApplication.objects.filter(
            user=target_user,
            status__in=[ApplicationStatus.SUBMITTED, ApplicationStatus.DEPT_SCREENED],
        ).update(
            status=ApplicationStatus.APPROVED,
            reviewed_by=actor,
            reviewed_at=timezone.now(),
            decision_note=(note or "Được Ban Chủ nhiệm nâng role & phân Ban trực tiếp")[:255],
        )

    if departments:
        _ensure_primary_department(cm, departments[0])
    _after_membership_change(target_user, departments)
    AuditLog.write(
        actor,
        "Phê duyệt thành viên CLB",
        f"{target_user.public_name} ({cm.member_code})",
        note=", ".join(d.name for d in departments),
    )
    return cm


@transaction.atomic
def add_member_to_department(
    actor: User,
    target_user: User,
    department: Department,
    note: str = "",
) -> DepartmentMembership:
    """Gán thêm một thành viên CLB vào một Ban mới (hỗ trợ Đa Ban M-N)."""
    if not (
        PermissionEngine.authorize(actor, "club.member.transfer_dept", target_user=target_user)
        or PermissionEngine.authorize(
            actor, "dept.member.manage", department=department, target_user=target_user
        )
    ):
        PermissionEngine.require(
            actor, "dept.member.manage", department=department, target_user=target_user
        )
    cm = target_user.club_membership_record
    if not cm or cm.status != ClubMembershipStatus.ACTIVE:
        raise GovernanceError("Chỉ có thể thêm thành viên đang sinh hoạt vào Ban.")

    dm, _ = DepartmentMembership.objects.update_or_create(
        user=target_user,
        department=department,
        defaults={
            "status": DeptMembershipStatus.ACTIVE,
            "left_at": None,
            "note": note[:255],
        },
    )
    record_lifecycle_event(
        user=target_user,
        event_type=LifecycleEventType.JOINED_DEPT,
        actor=actor,
        department=department,
        title=f"Tham gia thêm {department.name}",
        note=note,
    )
    _ensure_primary_department(cm, department)
    _after_membership_change(target_user, [department])
    AuditLog.write(actor, "Thêm thành viên vào Ban", target_user.public_name, department.name)
    return dm


@transaction.atomic
def transfer_member_department(
    actor: User,
    target_user: User,
    from_department: Department,
    to_department: Department,
    note: str = "",
) -> DepartmentMembership:
    """Chuyển Ban cho thành viên (`WF05` & Chỉ thị 3.2: giữ nguyên lịch sử tại Ban cũ)."""
    PermissionEngine.require(actor, "club.member.transfer_dept", target_user=target_user)
    if from_department.id == to_department.id:
        raise GovernanceError("Ban chuyển đến phải khác Ban hiện tại.")

    if not DepartmentMembership.objects.filter(
        user=target_user, department=from_department, status=DeptMembershipStatus.ACTIVE
    ).exists():
        raise GovernanceError(f"Thành viên hiện không sinh hoạt tại {from_department.name}.")
    # Chức vụ ở Ban cũ kết thúc khi chuyển Ban. Người duyệt phải đủ quyền miễn nhiệm từng chức vụ.
    for bo_nhiem in _positions_in(target_user, from_department):
        end_appointment(
            actor=actor,
            appointment=bo_nhiem,
            reason=f"Tự động kết thúc chức vụ do chuyển sang {to_department.name}",
        )
    return move_member(actor, target_user, from_department, to_department, note)


def _positions_in(user: User, department: Department) -> list[Appointment]:
    return list(Appointment.objects.select_for_update().filter(
        user=user, department=department, is_active=True, ended_at__isnull=True))


def move_member(
    actor: User,
    target_user: User,
    from_department: Department,
    to_department: Department,
    note: str = "",
) -> DepartmentMembership:
    """Phần thực thi chung của chuyển Ban và hợp nhất Ban. Nơi gọi đã kiểm tra quyền và mở giao dịch."""
    for bo_nhiem in _positions_in(target_user, from_department):
        _close_appointment(bo_nhiem, actor, f"Kết thúc chức vụ do chuyển sang {to_department.name}")

    tu_cach_ban_cu = DepartmentMembership.objects.get(user=target_user, department=from_department)
    tu_cach_ban_cu.status = DeptMembershipStatus.TRANSFERRED
    tu_cach_ban_cu.left_at = timezone.localdate()
    tu_cach_ban_cu.note = f"Chuyển sang {to_department.name}. {note}"[:255]
    tu_cach_ban_cu.save(update_fields=["status", "left_at", "note", "updated_at"])

    tu_cach_ban_moi, _ = DepartmentMembership.objects.update_or_create(
        user=target_user,
        department=to_department,
        defaults={
            "status": DeptMembershipStatus.ACTIVE,
            "left_at": None,
            "note": f"Chuyển từ {from_department.name}. {note}"[:255],
        },
    )
    record_lifecycle_event(
        user=target_user,
        event_type=LifecycleEventType.TRANSFERRED_DEPT,
        actor=actor,
        department=to_department,
        title=f"Chuyển Ban: {from_department.name} -> {to_department.name}",
        note=note,
        metadata={"from_dept": from_department.code, "to_dept": to_department.code},
    )
    cm = ClubMembership.objects.select_for_update().filter(user=target_user).first()
    if cm and cm.primary_department_id in (None, from_department.id):
        cm.primary_department = to_department
        cm.save(update_fields=["primary_department", "updated_at"])

    from operations.services import flag_tasks_needing_reassignment
    from programs.services import revoke_bound_document_acls
    from social.services import sync_user_department_chat_membership

    ly_do = f"Thành viên chuyển từ {from_department.name} sang {to_department.name}"
    best_effort(
        "gắn cờ công việc cần bàn giao",
        flag_tasks_needing_reassignment,
        target_user=target_user,
        department=from_department,
        reason=ly_do,
    )
    # Thu hồi quyền ở Ban cũ nằm trong cùng giao dịch: lỗi thì huỷ cả thao tác chuyển Ban.
    revoke_bound_document_acls(
        target_user=target_user,
        department=from_department,
        actor=actor,
        reason=f"Tự động thu hồi quyền truy cập tài liệu do {ly_do[0].lower()}{ly_do[1:]}",
    )
    sync_user_department_chat_membership(target_user, from_department, joined=False)
    mirror_membership(target_user, from_department)
    _after_membership_change(target_user, [to_department])
    AuditLog.write(
        actor,
        "Chuyển Ban thành viên",
        target_user.public_name,
        f"{from_department.name} -> {to_department.name}",
    )
    return tu_cach_ban_moi


def _ensure_primary_department(cm: ClubMembership, department: Department) -> None:
    """Đặt Ban chính khi chưa có, hoặc khi Ban chính cũ không còn sinh hoạt."""
    if cm.primary_department_id and DepartmentMembership.objects.filter(
        user_id=cm.user_id,
        department_id=cm.primary_department_id,
        status=DeptMembershipStatus.ACTIVE,
    ).exists():
        return
    cm.primary_department = department
    cm.save(update_fields=["primary_department", "updated_at"])


@transaction.atomic
def set_primary_department(
    actor: User, target_user: User, department: Department
) -> ClubMembership:
    """Đổi Ban chính của thành viên đang thuộc nhiều Ban."""
    PermissionEngine.require(actor, "club.member.transfer_dept", target_user=target_user)
    cm = ClubMembership.objects.select_for_update().filter(user=target_user).first()
    if cm is None or not DepartmentMembership.objects.filter(
        user=target_user, department=department, status=DeptMembershipStatus.ACTIVE
    ).exists():
        raise GovernanceError(f"Thành viên hiện không sinh hoạt tại {department.name}.")
    cm.primary_department = department
    cm.save(update_fields=["primary_department", "updated_at"])
    AuditLog.write(actor, "Đổi Ban chính", target_user.public_name, department.name)
    return cm


def _after_membership_change(target_user: User, departments: list[Department]) -> None:
    """Việc cần làm sau khi một người vào Ban: vai trò nền, quyền, Ban cũ và nhóm chat."""
    from social.services import (
        sync_user_club_wide_membership,
        sync_user_department_chat_membership,
    )

    if target_user.role == Role.GUEST:
        # Chỉ đổi vai trò nền. Quyền điều hành luôn đọc từ nhiệm kỳ, không ghi vào `role`.
        target_user.role = Role.MEMBER
        target_user.save(update_fields=["role"])
    target_user._state.fields_cache.pop("club_membership", None)
    target_user.bump_authz_version()
    for ban in departments:
        mirror_membership(target_user, ban)
    # Người đang bảo lưu hoặc đình chỉ vẫn đổi Ban được trên hồ sơ, nhưng chưa vào lại nhóm chat nào.
    cm = target_user.club_membership_record
    if cm is None or cm.status != ClubMembershipStatus.ACTIVE:
        return
    best_effort("vào nhóm chat CLB", sync_user_club_wide_membership, target_user, active=True)
    for ban in departments:
        best_effort(
            "vào nhóm chat Ban", sync_user_department_chat_membership, target_user, ban, joined=True
        )


# ---------------------------------------------------------------------------
# BỔ NHIỆM, MIỄN NHIỆM & ỦY QUYỀN ĐỘNG (`WF03`, `WF04`, Chỉ thị 3.1 & 3.2)
# ---------------------------------------------------------------------------
def _ensure_member_and_dept_for_leadership(
    actor: User,
    target_user: User,
    department: Department | None = None,
    note: str = "",
) -> ClubMembership:
    """
    Khi Admin Server nâng cấp một tài khoản vừa mới đăng ký (đang là Khách `GUEST`)
    lên Chủ nhiệm, Phó chủ nhiệm hoặc Trưởng ban: tự động kích hoạt hồ sơ Thành viên CLB
    (`KMG-YYYY-NNNN`) và phân vào Ban tương ứng trong cùng một giao dịch nguyên tử.
    """
    cm = ClubMembership.objects.select_for_update().filter(user=target_user).first()
    if cm is None:
        cm = ClubMembership.objects.create(
            user=target_user,
            member_code=_generate_next_member_code(),
            status=ClubMembershipStatus.ACTIVE,
            approved_by=actor,
        )
        record_lifecycle_event(
            user=target_user,
            event_type=LifecycleEventType.APPROVED_CLUB,
            actor=actor,
            title=f"Được kích hoạt Thành viên CLB khi nâng cấp lãnh đạo ({cm.member_code})",
            note=note,
            metadata={"member_code": cm.member_code},
        )
    elif cm.status != ClubMembershipStatus.ACTIVE:
        cm.status = ClubMembershipStatus.ACTIVE
        cm.standing = ""
        cm.suspended_until = None
        cm.suspended_reason = ""
        cm.left_at = None
        cm.approved_by = actor
        cm.save(
            update_fields=[
                "status",
                "standing",
                "suspended_until",
                "suspended_reason",
                "left_at",
                "approved_by",
                "updated_at",
            ]
        )

    if department is not None:
        tu_cach_ban_da_co = DepartmentMembership.objects.filter(
            user=target_user,
            department=department,
            status=DeptMembershipStatus.ACTIVE,
        ).exists()
        DepartmentMembership.objects.update_or_create(
            user=target_user,
            department=department,
            defaults={
                "status": DeptMembershipStatus.ACTIVE,
                "left_at": None,
                "note": (note or "Phân Ban khi nâng cấp chức vụ")[:255],
            },
        )
        if not tu_cach_ban_da_co:
            record_lifecycle_event(
                user=target_user,
                event_type=LifecycleEventType.JOINED_DEPT,
                actor=actor,
                department=department,
                title=f"Gia nhập {department.name}",
                note=note,
            )

    MembershipApplication.objects.filter(
        user=target_user,
        status__in=[ApplicationStatus.SUBMITTED, ApplicationStatus.DEPT_SCREENED],
    ).update(
        status=ApplicationStatus.APPROVED,
        reviewed_by=actor,
        reviewed_at=timezone.now(),
        decision_note=(note or "Được Admin Server nâng cấp chức vụ lãnh đạo")[:255],
    )
    if department is not None:
        _ensure_primary_department(cm, department)
    _after_membership_change(target_user, [department] if department is not None else [])
    return cm


@transaction.atomic
def appoint_officer(
    actor: User,
    target_user: User,
    position: Position,
    department: Department | None = None,
    term_label: str = "",
    title_note: str = "",
    ends_at=None,
    starts_at=None,
) -> Appointment:
    """
    Bổ nhiệm cán bộ/cố vấn, có kiểm tra thẩm quyền và khóa đơn nhiệm `singleton_active_key`:
    - `CHAIRMAN`, `ADVISOR`: chỉ Admin Server (`server.leadership.manage`).
    - `VICE_CHAIRMAN`, `DEPT_HEAD`: Chủ nhiệm hoặc Admin Server (`club.officer.appoint_head`).
      Người chưa có hồ sơ thành viên được kích hoạt `ClubMembership` + `DepartmentMembership`.
    - Chức vụ `DEPUTY_HEAD` (`Phó ban`) / `CORE_MEMBER`:
      Do Trưởng ban (tại chính Ban đó), Chủ nhiệm, Phó CN (có mảng Nhân sự) hoặc Admin Server bổ nhiệm.
    """
    loai_pham_vi = position.scope_type
    la_quan_tri_may_chu = bool(getattr(actor, "is_server_admin", False))
    if starts_at is not None and ends_at is not None and ends_at <= starts_at:
        raise GovernanceError("Ngày kết thúc nhiệm kỳ phải sau ngày bắt đầu.")

    if loai_pham_vi == ScopeType.DEPARTMENT:
        if department is None:
            raise GovernanceError("Bổ nhiệm chức vụ cấp Ban bắt buộc phải chọn Ban.")
        if position.code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER):
            if not (
                PermissionEngine.authorize(
                    actor, "dept.deputy.appoint", department=department, target_user=target_user
                )
                or PermissionEngine.authorize(
                    actor, "club.officer.appoint_deputy", target_user=target_user
                )
            ):
                PermissionEngine.require(
                    actor, "dept.deputy.appoint", department=department, target_user=target_user
                )
            if la_quan_tri_may_chu:
                _ensure_member_and_dept_for_leadership(
                    actor, target_user, department=department, note=title_note
                )
        else:
            PermissionEngine.require(
                actor, appointing_permission(position.code), target_user=target_user
            )
            _ensure_member_and_dept_for_leadership(
                actor, target_user, department=department, note=title_note
            )

        if not DepartmentMembership.objects.filter(
            user=target_user,
            department=department,
            status=DeptMembershipStatus.ACTIVE,
        ).exists():
            raise GovernanceError(
                f"{target_user.public_name} phải là thành viên đang sinh hoạt tại {department.name} "
                f"trước khi được bổ nhiệm chức vụ của Ban."
            )
    else:
        PermissionEngine.require(
            actor, appointing_permission(position.code), target_user=target_user
        )
        if position.code != PositionCode.ADVISOR:
            _ensure_member_and_dept_for_leadership(
                actor, target_user, department=department, note=title_note
            )

    # Nhiệm kỳ đã quá hạn nhưng chưa được chu trình định kỳ đóng thì vẫn giữ khoá đơn nhiệm.
    if position.is_singleton:
        close_expired_appointments(
            Appointment.objects.filter(
                position=position,
                department=department if loai_pham_vi == ScopeType.DEPARTMENT else None,
            )
        )

    bo_nhiem = Appointment(
        user=target_user,
        position=position,
        scope_type=loai_pham_vi,
        department=department if loai_pham_vi == ScopeType.DEPARTMENT else None,
        title_note=title_note.strip()[:120],
        term_label=term_label.strip()[:40] or default_term_label(starts_at),
        started_at=starts_at or timezone.now(),
        ends_at=ends_at or default_term_end(starts_at),
        appointed_by=actor,
    )
    bo_nhiem.clean()
    try:
        with transaction.atomic():
            bo_nhiem.save()
    except IntegrityError as exc:
        ten_pham_vi = department.name if (loai_pham_vi == ScopeType.DEPARTMENT and department) else "CLB KMG"
        raise GovernanceError(
            f"{ten_pham_vi} hiện đã có {position.name} đang đương nhiệm. "
            f"Vui lòng kết thúc nhiệm kỳ hiện tại trước khi bổ nhiệm người mới.",
            code="CONFLICT_SINGLETON",
        ) from exc

    ten_pham_vi = (
        department.name
        if (loai_pham_vi == ScopeType.DEPARTMENT and department)
        else "Toàn CLB"
    )
    record_lifecycle_event(
        user=target_user,
        event_type=LifecycleEventType.APPOINTED,
        actor=actor,
        department=department if loai_pham_vi == ScopeType.DEPARTMENT else None,
        title=f"Được bổ nhiệm {position.name} ({ten_pham_vi})",
        note=f"Nhiệm kỳ {bo_nhiem.term_label}. {bo_nhiem.title_note}".strip(),
        metadata={"appointment_id": bo_nhiem.id, "position_code": position.code},
    )
    target_user.bump_authz_version()
    if bo_nhiem.department_id:
        mirror_membership(target_user, bo_nhiem.department)
    AuditLog.write(
        actor,
        "Bổ nhiệm chức vụ",
        f"{target_user.public_name} -> {position.name}",
        note=ten_pham_vi,
    )
    return bo_nhiem


@transaction.atomic
def end_appointment(
    actor: User,
    appointment: Appointment,
    reason: str = "Kết thúc nhiệm kỳ",
) -> Appointment:
    """
    Kết thúc nhiệm kỳ / miễn nhiệm chức vụ (Chỉ thị 3.2):
    - Lưu nguyên vẹn lịch sử nhiệm kỳ.
    - Giải phóng `singleton_active_key = NULL`.
    - Thu hồi tức thời mọi `PermissionGrant` gắn với nhiệm kỳ này (`INV-02` & `INV-06`).
    - Ai có quyền bổ nhiệm chức vụ nào thì có quyền miễn nhiệm chức vụ đó.
    """
    if appointment.scope_type == ScopeType.DEPARTMENT and appointment.position.code in (
        PositionCode.DEPUTY_HEAD,
        PositionCode.CORE_MEMBER,
    ):
        if not (
            PermissionEngine.authorize(
                actor,
                "dept.deputy.appoint",
                department=appointment.department,
                target_user=appointment.user,
            )
            or PermissionEngine.authorize(
                actor, "club.officer.appoint_deputy", target_user=appointment.user
            )
        ):
            PermissionEngine.require(
                actor,
                "dept.deputy.appoint",
                department=appointment.department,
                target_user=appointment.user,
            )
    else:
        PermissionEngine.require(
            actor,
            appointing_permission(appointment.position.code),
            target_user=appointment.user,
        )
    return _close_appointment(appointment, actor, reason)


def _close_appointment(appointment: Appointment, actor: User | None, reason: str) -> Appointment:
    """Đóng nhiệm kỳ và thu hồi mọi quyền gắn với nhiệm kỳ đó (`actor=None`: hệ thống)."""
    bay_gio = timezone.now()
    appointment.ended_at = bay_gio
    appointment.is_active = False
    appointment.ended_reason = (reason or "Kết thúc nhiệm kỳ")[:255]
    appointment.revoked_by = actor
    appointment.save(
        update_fields=["ended_at", "is_active", "ended_reason", "revoked_by"]
    )

    # Thu hồi dây chuyền mọi gói quyền ủy quyền đang bám vào quyết định bổ nhiệm này
    appointment.permission_grants.filter(is_active=True, revoked_at__isnull=True).update(
        is_active=False,
        revoked_at=bay_gio,
        revoked_by=actor,
    )
    from programs.services import revoke_bound_document_acls

    revoke_bound_document_acls(
        target_user=appointment.user,
        appointment=appointment,
        actor=actor,
        reason=f"Thu hồi quyền truy cập tài liệu gắn với nhiệm kỳ {appointment.position.name}: {appointment.ended_reason}",
    )

    ten_pham_vi = appointment.department.name if appointment.department_id else "Toàn CLB"
    record_lifecycle_event(
        user=appointment.user,
        event_type=LifecycleEventType.ROLE_ENDED,
        actor=actor,
        department=appointment.department,
        title=f"Kết thúc chức vụ {appointment.position.name} ({ten_pham_vi})",
        note=appointment.ended_reason,
        metadata={"appointment_id": appointment.id, "position_code": appointment.position.code},
    )
    appointment.user.bump_authz_version()
    if appointment.department_id:
        mirror_membership(appointment.user, appointment.department)
    AuditLog.write(
        actor,
        "Kết thúc nhiệm kỳ / Miễn nhiệm",
        f"{appointment.user.public_name} ({appointment.position.name})",
        note=f"{ten_pham_vi}: {appointment.ended_reason}",
    )
    return appointment


def appointing_permission(position_code: str) -> str:
    """Quyền cần có để bổ nhiệm hoặc miễn nhiệm một chức vụ cấp CLB / Trưởng ban."""
    if position_code in (PositionCode.VICE_CHAIRMAN, PositionCode.DEPT_HEAD):
        return "club.officer.appoint_head"
    return "server.leadership.manage"


def default_term_end(starts_at=None):
    """Nhiệm kỳ mặc định 12 tháng (Quyết định 43), kết thúc cuối ngày theo giờ Việt Nam."""
    bat_dau = timezone.localtime(starts_at or timezone.now())
    try:
        ket_thuc = bat_dau.replace(year=bat_dau.year + 1)
    except ValueError:  # 29/02
        ket_thuc = bat_dau.replace(year=bat_dau.year + 1, day=28)
    return ket_thuc.replace(hour=23, minute=59, second=59, microsecond=0)


def default_term_label(starts_at=None) -> str:
    nam = timezone.localtime(starts_at or timezone.now()).year
    return f"{nam}-{nam + 1}"


@transaction.atomic
def extend_appointment(
    actor: User, appointment: Appointment, ends_at, reason: str
) -> Appointment:
    """Gia hạn nhiệm kỳ đang hiệu lực; lý do bắt buộc và được ghi vào lịch sử."""
    appointment = (
        Appointment.objects.select_for_update()
        .select_related("position", "user", "department")
        .get(pk=appointment.pk)
    )
    if appointment.position.code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER):
        PermissionEngine.require(
            actor,
            "dept.deputy.appoint",
            department=appointment.department,
            target_user=appointment.user,
        )
    else:
        PermissionEngine.require(
            actor,
            appointing_permission(appointment.position.code),
            target_user=appointment.user,
        )
    if not appointment.is_currently_effective:
        raise GovernanceError("Chỉ gia hạn được nhiệm kỳ đang hiệu lực.")
    if ends_at is None or ends_at <= (appointment.ends_at or timezone.now()):
        raise GovernanceError("Ngày kết thúc mới phải muộn hơn ngày kết thúc hiện tại.")
    if not reason.strip():
        raise GovernanceError("Cần nêu lý do gia hạn nhiệm kỳ.")
    ket_thuc_cu = appointment.ends_at
    appointment.ends_at = ends_at
    appointment.save(update_fields=["ends_at"])
    khi_nao = timezone.localtime(ends_at).strftime("%d/%m/%Y")
    record_lifecycle_event(
        user=appointment.user,
        event_type=LifecycleEventType.APPOINTED,
        actor=actor,
        department=appointment.department,
        title=f"Gia hạn nhiệm kỳ {appointment.position.name} đến {khi_nao}",
        note=reason,
        metadata={
            "appointment_id": appointment.id,
            "previous_ends_at": ket_thuc_cu.isoformat() if ket_thuc_cu else None,
        },
    )
    appointment.user.bump_authz_version()
    AuditLog.write(
        actor,
        "Gia hạn nhiệm kỳ",
        f"{appointment.user.public_name} ({appointment.position.name})",
        note=f"Đến {khi_nao}: {reason}",
    )
    return appointment


def close_expired_appointments(queryset=None) -> int:
    """Đóng các nhiệm kỳ đã qua ngày kết thúc, thu hồi quyền kèm theo và lưu lịch sử."""
    qs = queryset if queryset is not None else Appointment.objects.all()
    bo_nhiem_den_han = qs.filter(is_active=True, ended_at__isnull=True, ends_at__lte=timezone.now())
    da_dong = 0
    for pk in list(bo_nhiem_den_han.values_list("pk", flat=True)):
        with transaction.atomic():
            bo_nhiem = (
                Appointment.objects.select_for_update()
                .select_related("position", "user", "department")
                .filter(
                    pk=pk, is_active=True, ended_at__isnull=True, ends_at__lte=timezone.now()
                )
                .first()
            )
            if bo_nhiem is not None:
                _close_appointment(bo_nhiem, None, "Hết nhiệm kỳ theo quyết định bổ nhiệm")
                da_dong += 1
    return da_dong


TERM_REMINDER_DAYS = (30, 14, 7)


def send_term_reminders() -> int:
    """Nhắc người giữ chức và người có thẩm quyền khi nhiệm kỳ còn 30, 14 và 7 ngày."""
    from notifications.models import Notification, NotificationKind
    from notifications.services import notify

    bay_gio = timezone.now()
    chu_nhiem = Appointment.objects.select_related("user").filter(
        position__code=PositionCode.CHAIRMAN, is_active=True, ended_at__isnull=True
    ).first()
    da_gui = 0
    for bo_nhiem in Appointment.objects.select_related("user", "position", "department").filter(
        is_active=True,
        ended_at__isnull=True,
        started_at__lte=bay_gio,
        ends_at__gt=bay_gio,
        ends_at__lte=bay_gio + timezone.timedelta(days=max(TERM_REMINDER_DAYS)),
    ):
        con_lai = (bo_nhiem.ends_at - bay_gio).days + 1
        giai_doan = min(d for d in TERM_REMINDER_DAYS if con_lai <= d)
        pham_vi = bo_nhiem.department.name if bo_nhiem.department_id else "CLB KMG"
        khi_nao = timezone.localtime(bo_nhiem.ends_at).strftime("%d/%m/%Y")
        tieu_de = f"Nhiệm kỳ {bo_nhiem.position.name} ({pham_vi}) còn {giai_doan} ngày trở xuống"
        url = f"{reverse('organization:governance_center')}?nhiem-ky={bo_nhiem.pk}&moc={giai_doan}"
        moi_nguoi = {bo_nhiem.user_id: bo_nhiem.user}
        if chu_nhiem:
            moi_nguoi.setdefault(chu_nhiem.user_id, chu_nhiem.user)
        for nguoi_dung in moi_nguoi.values():
            if Notification.objects.filter(user=nguoi_dung, url=url).exists():
                continue
            notify(
                nguoi_dung,
                NotificationKind.GOVERNANCE,
                tieu_de,
                f"Nhiệm kỳ của {bo_nhiem.user.public_name} kết thúc ngày {khi_nao}. "
                "Hãy gia hạn hoặc bàn giao trước ngày này.",
                url=url,
            )
            da_gui += 1
    return da_gui


def send_leave_reminders() -> int:
    """Hết hạn bảo lưu hoặc đình chỉ: báo thành viên và người duyệt nhân sự. Không tự khôi phục."""
    from notifications.models import Notification, NotificationKind
    from notifications.services import notify

    da_gui = 0
    thanh_vien_den_han = ClubMembership.objects.select_related("user").filter(
        status=ClubMembershipStatus.SUSPENDED, suspended_until__lte=timezone.now())
    ds_nguoi_xet = [a.user for a in Appointment.objects.select_related("user").filter(
        position__code__in=(PositionCode.CHAIRMAN, PositionCode.VICE_CHAIRMAN), is_active=True, ended_at__isnull=True)
    ] if thanh_vien_den_han else []
    for cm in thanh_vien_den_han:
        cho_toi = timezone.localtime(cm.suspended_until)
        dau_hieu = f"thanh-vien={cm.pk}&het-han={cho_toi:%Y%m%d}"
        ds_doi_tuong_nhan = [(cm.user, reverse("accounts:membership_status"))] + [
            (u, reverse("organization:governance_center")) for u in ds_nguoi_xet
            if PermissionEngine.authorize(u, "club.member.suspend_temporary", target_user=cm.user)]
        for nguoi_dung, trang in ds_doi_tuong_nhan:
            url = f"{trang}?{dau_hieu}"
            if not Notification.objects.filter(user=nguoi_dung, url=url).exists():
                notify(nguoi_dung, NotificationKind.GOVERNANCE, f"Hết hạn {cm.state_label.lower()}",
                       f"Thời hạn {cm.state_label.lower()} của {cm.user.public_name} kết thúc ngày {cho_toi:%d/%m/%Y}. "
                       "Ban Chủ nhiệm cần xem xét khôi phục sinh hoạt.", url=url)
                da_gui += 1
    return da_gui


@transaction.atomic
def server_admin_assign_leadership(
    actor: User,
    target_user: User,
    position_code: str,
    department: Department | None = None,
    portfolios: list[str] | None = None,
    term_label: str = "",
    title_note: str = "",
    replace_existing: bool = False,
) -> Appointment:
    """
    Dành riêng cho Admin Server ("admin server là tôi"):
    Nâng cấp trực tiếp một tài khoản đã đăng ký lên `Chủ nhiệm`, `Phó chủ nhiệm`, `Trưởng ban`
    (hoặc `Cố vấn` / `Phó ban`), tự động kích hoạt tư cách Thành viên CLB, phân Ban,
    và tuỳ chọn gắn sẵn Mảng phụ trách cho Phó chủ nhiệm trong 1 bước duy nhất.
    """
    PermissionEngine.require(
        actor, appointing_permission(position_code), target_user=target_user
    )
    chuc_danh = Position.objects.filter(code=position_code).first()
    if chuc_danh is None:
        raise GovernanceError("Mã chức vụ nâng cấp không hợp lệ.")

    ban_theo_pham_vi = department if chuc_danh.scope_type == ScopeType.DEPARTMENT else None
    if chuc_danh.scope_type == ScopeType.DEPARTMENT and ban_theo_pham_vi is None:
        raise GovernanceError(f"Chức vụ {chuc_danh.name} bắt buộc phải chọn một Ban cụ thể.")

    # Nếu cùng người dùng đã đang giữ đúng chức vụ này thì tái sử dụng để gán thêm mảng/ban
    trung_nguoi_dung = Appointment.objects.filter(
        user=target_user,
        position=chuc_danh,
        department=ban_theo_pham_vi,
        is_active=True,
        ended_at__isnull=True,
    ).first()

    if trung_nguoi_dung is not None:
        if chuc_danh.code != PositionCode.ADVISOR:
            _ensure_member_and_dept_for_leadership(
                actor, target_user, department=department, note=title_note
            )
        bo_nhiem = trung_nguoi_dung
    else:
        if replace_existing and chuc_danh.is_singleton:
            nguoi_duong_nhiem = Appointment.objects.select_for_update().filter(
                position=chuc_danh,
                department=ban_theo_pham_vi,
                is_active=True,
                ended_at__isnull=True,
            ).exclude(user=target_user).first()
            if nguoi_duong_nhiem is not None:
                end_appointment(
                    actor=actor,
                    appointment=nguoi_duong_nhiem,
                    reason=f"Admin Server chuyển giao chức vụ {chuc_danh.name} cho {target_user.public_name}",
                )
        bo_nhiem = appoint_officer(
            actor=actor,
            target_user=target_user,
            position=chuc_danh,
            department=department,
            term_label=term_label,
            title_note=title_note,
        )

    if chuc_danh.code == PositionCode.VICE_CHAIRMAN and portfolios:
        goi_quyen_da_co = set(
            bo_nhiem.permission_grants.filter(is_active=True, revoked_at__isnull=True)
            .values_list("bundle_code", flat=True)
        )
        for ma_goi_quyen in portfolios:
            if (
                (ma_goi_quyen in VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS
                 or ma_goi_quyen in CLUB_DUTY_PERMISSIONS)
                and ma_goi_quyen not in goi_quyen_da_co
            ):
                grant_delegated_permissions(
                    actor=actor,
                    bound_appointment=bo_nhiem,
                    bundle_code=ma_goi_quyen,
                    reason=title_note or "Admin Server phân công mảng phụ trách khi nâng cấp Phó CN",
                )

    return bo_nhiem


@transaction.atomic
def grant_delegated_permissions(
    actor: User,
    bound_appointment: Appointment,
    bundle_code: str,
    reason: str,
    department: Department | None = None,
    expires_at=None,
    custom_permission_codes: list[str] | None = None,
) -> PermissionGrant:
    """
    Cấp Gói ủy quyền cho Phó ban (`BUNDLE_*`) hoặc Mảng phụ trách cho Phó CN (`PORTFOLIO_*`).
    Thực thi nghiêm ngặt Hard Ceiling & `INV-02` (Sub-delegation Containment).
    """
    if not bound_appointment.is_currently_effective:
        raise GovernanceError("Không thể ủy quyền cho một quyết định bổ nhiệm đã hết hiệu lực.")

    nguoi_duoc_uy_quyen = bound_appointment.user
    ma_chuc_vu = bound_appointment.position.code

    if bundle_code in RETIRED_BUNDLES:
        raise GovernanceError(
            "Mảng Tài chính & Tài liệu mật đã được tách. Hãy cấp riêng từng nhiệm vụ: "
            "xem, lập phiếu, duyệt phiếu, đối soát, xuất báo cáo hoặc tài liệu mật."
        )
    if bundle_code in CLUB_DUTY_PERMISSIONS:
        PermissionEngine.require(actor, "club.permission.delegate", target_user=nguoi_duoc_uy_quyen)
        if ma_chuc_vu == PositionCode.ADVISOR:
            raise GovernanceError("Cố vấn chỉ có quyền xem, không nhận nhiệm vụ này.")
        for cap in CONFLICTING_DUTIES:
            if bundle_code in cap and PermissionGrant.objects.filter(
                grantee=nguoi_duoc_uy_quyen,
                bundle_code__in=cap - {bundle_code},
                is_active=True,
                revoked_at__isnull=True,
            ).exists():
                raise GovernanceError(
                    "Một người không được vừa lập phiếu vừa duyệt phiếu thu chi."
                )
        loai_pham_vi, department = ScopeType.CLUB, None
    elif ma_chuc_vu in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER):
        ban_dich = bound_appointment.department
        PermissionEngine.require(
            actor,
            "dept.permission.delegate",
            department=ban_dich,
            target_user=nguoi_duoc_uy_quyen,
        )
        if ma_chuc_vu == PositionCode.CORE_MEMBER:
            if bundle_code not in CORE_MEMBER_BUNDLES:
                raise GovernanceError("Thành viên nòng cốt chỉ nhận gói công việc hoặc gói đào tạo.")
        elif bundle_code not in set(DEPUTY_HEAD_BUNDLE_PERMISSIONS) | {GrantBundleCode.CUSTOM}:
            raise GovernanceError("Gói quyền này không dành cho chức vụ Phó ban.")
        loai_pham_vi = ScopeType.DEPARTMENT
        department = ban_dich

        # INV-02: Nếu người cấp là Trưởng ban có thời hạn kết thúc nhiệm kỳ, thời hạn ủy quyền <= nhiệm kỳ Trưởng ban
        bo_nhiem_truong_uy_quyen = (
            Appointment.objects.filter(
                user=actor,
                position__code=PositionCode.DEPT_HEAD,
                department=ban_dich,
                is_active=True,
                ended_at__isnull=True,
            ).first()
        )
        if bo_nhiem_truong_uy_quyen and bo_nhiem_truong_uy_quyen.ends_at:
            if expires_at is None or expires_at > bo_nhiem_truong_uy_quyen.ends_at:
                expires_at = bo_nhiem_truong_uy_quyen.ends_at

    elif ma_chuc_vu == PositionCode.VICE_CHAIRMAN:
        PermissionEngine.require(
            actor, "club.permission.delegate", target_user=nguoi_duoc_uy_quyen
        )
        mang_hop_le = set(VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS.keys()) | {
            GrantBundleCode.CUSTOM
        }
        if bundle_code not in mang_hop_le:
            raise GovernanceError("Mảng phụ trách này không dành cho Phó chủ nhiệm.")
        loai_pham_vi = ScopeType.DEPARTMENT if department is not None else ScopeType.CLUB
    else:
        raise GovernanceError(
            "Chỉ giao gói quyền cho Phó ban, thành viên nòng cốt hoặc Phó chủ nhiệm."
        )

    if bound_appointment.ends_at and (
        expires_at is None or expires_at > bound_appointment.ends_at
    ):
        expires_at = bound_appointment.ends_at

    if expires_at is not None and expires_at <= timezone.now():
        raise GovernanceError("Thời hạn ủy quyền phải nằm ở tương lai.")

    uy_quyen = PermissionGrant.objects.create(
        grantee=nguoi_duoc_uy_quyen,
        bound_appointment=bound_appointment,
        bundle_code=bundle_code,
        scope_type=loai_pham_vi,
        department=department,
        reason=reason.strip()[:255] or "Phân công nhiệm vụ",
        expires_at=expires_at,
        granted_by=actor,
    )
    if custom_permission_codes:
        ds_quyen = Permission.objects.filter(code__in=custom_permission_codes)
        uy_quyen.custom_permissions.set(ds_quyen)

    record_lifecycle_event(
        user=nguoi_duoc_uy_quyen,
        event_type=LifecycleEventType.DELEGATION_GRANTED,
        actor=actor,
        department=department,
        title=f"Được cấp {uy_quyen.get_bundle_code_display()}",
        note=uy_quyen.reason,
        metadata={"grant_id": uy_quyen.id, "bundle_code": bundle_code},
    )
    nguoi_duoc_uy_quyen.bump_authz_version()
    AuditLog.write(
        actor,
        "Cấp quyền ủy quyền",
        f"{nguoi_duoc_uy_quyen.public_name} <- {uy_quyen.get_bundle_code_display()}",
        note=uy_quyen.reason,
    )
    return uy_quyen


@transaction.atomic
def revoke_permission_grant(
    actor: User,
    grant: PermissionGrant,
    reason: str = "Thu hồi ủy quyền",
) -> PermissionGrant:
    """Thu hồi gói quyền ủy quyền ngay lập tức."""
    if (
        grant.bound_appointment.position.code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER)
        and grant.bundle_code not in CLUB_DUTY_PERMISSIONS
    ):
        PermissionEngine.require(
            actor,
            "dept.permission.delegate",
            department=grant.department,
            target_user=grant.grantee,
        )
    else:
        PermissionEngine.require(
            actor, "club.permission.delegate", target_user=grant.grantee
        )

    grant.is_active = False
    grant.revoked_at = timezone.now()
    grant.revoked_by = actor
    grant.save(update_fields=["is_active", "revoked_at", "revoked_by"])

    record_lifecycle_event(
        user=grant.grantee,
        event_type=LifecycleEventType.DELEGATION_REVOKED,
        actor=actor,
        department=grant.department,
        title=f"Thu hồi {grant.get_bundle_code_display()}",
        note=reason[:255],
        metadata={"grant_id": grant.id},
    )
    grant.grantee.bump_authz_version()
    AuditLog.write(
        actor,
        "Thu hồi ủy quyền",
        f"{grant.grantee.public_name} ({grant.get_bundle_code_display()})",
        note=reason,
    )
    return grant


# ---------------------------------------------------------------------------
# TẠM KHOÁ, KHÔI PHỤC, RỜI CLB & XÁC MINH KỸ NĂNG (`WF23`, Chỉ thị 3.2 & 3.4)
# ---------------------------------------------------------------------------
@transaction.atomic
def suspend_club_member(
    actor: User,
    target_user: User,
    reason: str,
    suspended_until=None,
    on_leave: bool = False,
) -> ClubMembership:
    """
    Đình chỉ hoặc bảo lưu (`on_leave`) tư cách thành viên CLB, thu hồi quyền nội bộ tức thời.

    Tài khoản, vé hợp lệ, giao dịch và lịch sử được giữ nguyên.
    """
    PermissionEngine.require(
        actor, "club.member.suspend_temporary", target_user=target_user
    )
    cm = ClubMembership.objects.select_for_update().filter(user=target_user).first()
    if cm is None:
        raise GovernanceError("Người dùng chưa có hồ sơ thành viên CLB.")
    if not reason.strip():
        raise GovernanceError("Bắt buộc phải nêu rõ lý do tạm khoá tư cách thành viên.")
    if on_leave and cm.status != ClubMembershipStatus.ACTIVE:
        raise GovernanceError("Chỉ thành viên đang sinh hoạt mới được bảo lưu.")
    if on_leave and suspended_until is None:
        raise GovernanceError("Hãy chọn ngày dự kiến quay lại sinh hoạt.")
    if suspended_until is not None and suspended_until <= timezone.now():
        raise GovernanceError("Ngày kết thúc phải ở tương lai.")

    cm.status = ClubMembershipStatus.SUSPENDED
    cm.standing = MembershipStanding.LEAVE if on_leave else MembershipStanding.DISCIPLINE
    cm.suspended_reason = reason.strip()[:255]
    cm.suspended_until = suspended_until
    cm.save(update_fields=["status", "standing", "suspended_reason", "suspended_until", "updated_at"])

    record_lifecycle_event(
        user=target_user,
        event_type=LifecycleEventType.ON_LEAVE if on_leave else LifecycleEventType.SUSPENDED,
        actor=actor,
        title="Bảo lưu sinh hoạt" if on_leave else "Bị tạm khoá tư cách thành viên CLB",
        note=cm.suspended_reason,
    )
    target_user._state.fields_cache.pop("club_membership", None)
    target_user.bump_authz_version()
    from operations.models import EventAttendance, RsvpStatus
    from operations.services import flag_tasks_needing_reassignment
    from programs.services import revoke_bound_document_acls
    from social.services import leave_all_club_chats

    best_effort(
        "gắn cờ công việc cần bàn giao",
        flag_tasks_needing_reassignment,
        target_user=target_user,
        reason=f"{cm.state_label}: {cm.suspended_reason}",
    )
    # CF-02: Tự động miễn trừ RSVP cho các sự kiện sắp tới khi đang tạm khoá để không bị phạt kép
    EventAttendance.objects.filter(
        user=target_user,
        rsvp_status__in=[RsvpStatus.PENDING_RESPONSE, RsvpStatus.AUTO_COMMITTED],
        checkin_status="NOT_YET",
    ).update(rsvp_status=RsvpStatus.EXEMPT_SUSPENDED)
    revoke_bound_document_acls(
        target_user=target_user,
        actor=actor,
        reason=f"Thu hồi quyền tài liệu do {cm.state_label.lower()}: {cm.suspended_reason}",
    )
    leave_all_club_chats(target_user, include_direct=False)
    mirror_all_departments(target_user)
    AuditLog.write(actor, f"{cm.state_label} thành viên CLB", target_user.public_name, cm.suspended_reason)
    return cm


@transaction.atomic
def restore_club_member(
    actor: User,
    target_user: User,
    reason: str = "Khôi phục tư cách hoạt động",
) -> ClubMembership:
    """Khôi phục tư cách thành viên sau tạm khoá (chống tự mở khoá `INV-03`)."""
    PermissionEngine.require(
        actor, "club.member.suspend_temporary", target_user=target_user
    )
    if actor.pk == target_user.pk:
        raise GovernanceError("Không được tự khôi phục tư cách của chính mình.")
    cm = ClubMembership.objects.select_for_update().filter(user=target_user).first()
    if cm is None:
        raise GovernanceError("Người dùng chưa có hồ sơ thành viên CLB.")

    if cm.status != ClubMembershipStatus.SUSPENDED:
        raise GovernanceError("Thành viên này không ở trạng thái bảo lưu hoặc đình chỉ.")
    cm.status, cm.standing = ClubMembershipStatus.ACTIVE, ""
    cm.suspended_reason = ""
    cm.suspended_until = None
    cm.save(update_fields=["status", "standing", "suspended_reason", "suspended_until", "updated_at"])

    record_lifecycle_event(
        user=target_user,
        event_type=LifecycleEventType.RESTORED,
        actor=actor,
        title="Được khôi phục tư cách thành viên CLB",
        note=reason[:255],
    )
    target_user._state.fields_cache.pop("club_membership", None)
    target_user.bump_authz_version()
    from social.services import (
        sync_user_club_wide_membership,
        sync_user_department_chat_membership,
    )

    best_effort("vào nhóm chat CLB", sync_user_club_wide_membership, target_user, active=True)
    for dm in DepartmentMembership.objects.select_related("department").filter(
        user=target_user,
        status=DeptMembershipStatus.ACTIVE,
        department__is_active=True,
    ):
        best_effort(
            "vào nhóm chat Ban",
            sync_user_department_chat_membership,
            target_user,
            dm.department,
            joined=True,
        )
    mirror_all_departments(target_user)
    AuditLog.write(actor, "Khôi phục thành viên CLB", target_user.public_name, reason)
    return cm


@transaction.atomic
def mark_member_left_club(
    actor: User,
    target_user: User,
    as_alumni: bool = True,
    reason: str = "Tốt nghiệp / Kết thúc sinh hoạt",
    expelled: bool = False,
) -> ClubMembership:
    """Chuyển sang Cựu thành viên, Rời CLB hoặc Khai trừ (`expelled`). Lịch sử được giữ nguyên."""
    PermissionEngine.require(actor, "club.member.expel_permanent", target_user=target_user)
    cm = ClubMembership.objects.select_for_update().filter(user=target_user).first()
    if cm is None:
        raise GovernanceError("Người dùng chưa có hồ sơ thành viên CLB.")
    if cm.status in (ClubMembershipStatus.LEFT, ClubMembershipStatus.ALUMNI):
        raise GovernanceError("Người này đã kết thúc sinh hoạt tại CLB.")
    if actor.pk == target_user.pk:
        raise GovernanceError("Không được tự quyết định tư cách thành viên của chính mình.")
    if not (reason or "").strip():
        raise GovernanceError("Hãy ghi lý do.")
    as_alumni = as_alumni and not expelled

    bay_gio = timezone.now()
    # Thu hồi mọi chức vụ đang đương nhiệm
    for bo_nhiem in Appointment.objects.select_for_update().filter(
        user=target_user, is_active=True, ended_at__isnull=True
    ):
        end_appointment(actor=actor, appointment=bo_nhiem, reason=reason)

    DepartmentMembership.objects.filter(
        user=target_user, status=DeptMembershipStatus.ACTIVE
    ).update(status=DeptMembershipStatus.LEFT, left_at=timezone.localdate())

    cm.status = ClubMembershipStatus.ALUMNI if as_alumni else ClubMembershipStatus.LEFT
    cm.standing = MembershipStanding.EXPELLED if expelled else ""
    cm.left_at = timezone.localdate()
    cm.save(update_fields=["status", "standing", "left_at", "updated_at"])

    record_lifecycle_event(
        user=target_user,
        event_type=LifecycleEventType.EXPELLED if expelled else LifecycleEventType.LEFT_CLUB,
        actor=actor,
        title="Khai trừ khỏi CLB" if expelled else "Chuyển trạng thái Cựu thành viên" if as_alumni else "Rời CLB KMG",
        note=reason[:255],
    )
    target_user._state.fields_cache.pop("club_membership", None)
    target_user.bump_authz_version()
    from operations.services import flag_tasks_needing_reassignment
    from programs.services import revoke_bound_document_acls
    from social.services import leave_all_club_chats

    best_effort(
        "gắn cờ công việc cần bàn giao",
        flag_tasks_needing_reassignment,
        target_user=target_user,
        reason=f"Thành viên rời CLB / chuyển Cựu thành viên: {reason}",
    )
    revoke_bound_document_acls(
        target_user=target_user,
        actor=actor,
        reason=f"Thu hồi toàn bộ quyền truy cập tài liệu mật do rời CLB: {reason}",
    )
    leave_all_club_chats(target_user, include_direct=True)
    mirror_all_departments(target_user)
    AuditLog.write(actor, f"Kết thúc sinh hoạt: {cm.state_label}", target_user.public_name, reason)
    return cm


@transaction.atomic
def declare_user_skill(
    user: User,
    skill: Skill,
    proficiency: str,
    experience_note: str = "",
    evidence_url: str = "",
) -> UserSkill:
    """Thành viên tự khai báo / cập nhật kỹ năng (về trạng thái `SELF_DECLARED` chờ xác minh)."""
    us, _ = UserSkill.objects.update_or_create(
        user=user,
        skill=skill,
        defaults={
            "proficiency": proficiency,
            "verification_status": SkillVerificationStatus.SELF_DECLARED,
            "experience_note": experience_note.strip()[:255],
            "evidence_url": evidence_url.strip(),
            "verified_by": None,
            "verified_at": None,
        },
    )
    return us


@transaction.atomic
def verify_user_skill(
    actor: User,
    user_skill: UserSkill,
    department: Department,
    approved: bool = True,
    review_note: str = "",
) -> UserSkill:
    """Trưởng ban (hoặc Phó ban được ủy quyền Đào tạo) xác minh kỹ năng thành viên."""
    PermissionEngine.require(
        actor,
        "dept.skill.verify",
        department=department,
        target_user=user_skill.user,
    )
    user_skill.verification_status = (
        SkillVerificationStatus.VERIFIED
        if approved
        else SkillVerificationStatus.REJECTED
    )
    user_skill.verified_by = actor
    user_skill.verified_at = timezone.now()
    user_skill.review_note = review_note.strip()[:255]
    user_skill.save(
        update_fields=[
            "verification_status",
            "verified_by",
            "verified_at",
            "review_note",
        ]
    )
    AuditLog.write(
        actor,
        "Xác minh kỹ năng" if approved else "Từ chối xác minh kỹ năng",
        f"{user_skill.user.public_name} - {user_skill.skill.name}",
        note=user_skill.review_note,
    )
    return user_skill
