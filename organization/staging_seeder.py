"""
Trình sinh dữ liệu mô phỏng toàn diện cho Staging & Load Test KMG (`seed_staging`).

- Tái lập tuyệt đối theo `--seed` và `--scale` (`smoke | medium | full`).
- Quy mô `full`: 120 thành viên, 500 khách, 200 hồ sơ ứng tuyển, 40 sự kiện,
  2.500 vé, 800 công việc, 3.000 bản ghi điểm danh, 300 giao dịch tài chính,
  150 tài liệu, 500 bài đăng, 2.000 bình luận, 20.000 tin nhắn mã hoá,
  10.000 thông báo, 50.000 nhật ký (AuditLog + AIInteractionLog).
- Bị chặn tuyệt đối trên Production bởi `assert_non_production_seed_allowed`.
- Không dùng PII thật: mọi email dùng `.example.invalid`, SĐT giả định 099xxxxxxx.
"""
from __future__ import annotations

from datetime import timedelta
import hashlib
import os
import random
import uuid

from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils import timezone

from accounts.models import AccountStatus, Affiliation, AuditLog, Role, User
from aiassist.models import AIInteractionLog
from core.db_guard import assert_non_production_seed_allowed
from events.models import Event, EventCategory, EventStatus, EventVisibility, TicketType
from finance.models import (
    AdjustmentDirection,
    FinancialTransaction,
    FundCategory,
    FundCategoryType,
    TransactionStatus,
    TransactionType,
)
from notifications.models import Notification, NotificationKind
from operations.models import (
    CheckinStatus,
    ClubEventApprovalStatus,
    ClubEventProfile,
    ClubEventScope,
    ClubTask,
    ClubTaskAssignee,
    EventAttendance,
    RsvpStatus,
    TaskPriority,
    TaskWorkflowStatus,
)
from organization.models import (
    ApplicationStatus,
    ClubMembership,
    ClubMembershipStatus,
    DepartmentMembership,
    DeptMembershipStatus,
    MembershipApplication,
)
from organization.services import bootstrap_organization_catalog
from organizing.models import Department as LegacyDepartment
from organizing.models import Task as LegacyTask
from organizing.models import TaskStatus as LegacyTaskStatus
from programs.models import (
    ConfidentialDocument,
    DocumentCategory,
    DocumentClassification,
)
from recruitment.models import Application as LegacyApplication
from recruitment.models import ApplicationStatus as LegacyAppStatus
from recruitment.models import RecruitmentRound, SkillLevel
from registrations.models import Ticket, TicketStatus
from social.crypto import encrypt_message_text, generate_wrapped_dek, unwrap_dek
from social.models import (
    ChatMessage,
    Conversation,
    ConversationMember,
    ConversationMemberRole,
    ConversationType,
    SocialComment,
    SocialPost,
    SocialPostVisibility,
)

SCALE_PRESETS = {
    "smoke": {
        "members": 12,
        "guests": 30,
        "applications": 20,
        "events": 6,
        "tickets": 120,
        "tasks": 40,
        "attendances": 120,
        "finance_txs": 24,
        "documents": 15,
        "posts": 25,
        "comments": 80,
        "messages": 200,
        "notifications": 150,
        "logs": 300,
    },
    "medium": {
        "members": 40,
        "guests": 150,
        "applications": 60,
        "events": 15,
        "tickets": 600,
        "tasks": 200,
        "attendances": 750,
        "finance_txs": 80,
        "documents": 45,
        "posts": 120,
        "comments": 500,
        "messages": 4000,
        "notifications": 2000,
        "logs": 10000,
    },
    "full": {
        "members": 120,
        "guests": 500,
        "applications": 200,
        "events": 40,
        "tickets": 2500,
        "tasks": 800,
        "attendances": 3000,
        "finance_txs": 300,
        "documents": 150,
        "posts": 500,
        "comments": 2000,
        "messages": 20000,
        "notifications": 10000,
        "logs": 50000,
    },
}

_HO = ("Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương")
_DEM = ("Minh", "Quốc", "Thu", "Đức", "Ngọc", "Gia", "Khánh", "Tuấn", "Phương", "Thanh", "Hải", "Bảo")
_TEN = ("Anh", "Linh", "Trang", "Huy", "Lan", "Long", "Kiệt", "Thảo", "Hân", "Khoa", "Tâm", "Vy", "Nam", "Bình")
_EMOJI_SAMPLES = ("🎸", "🎶", "✨", "🎤", "🔥")


def _synth_name(rng: random.Random) -> str:
    return f"{rng.choice(_HO)} {rng.choice(_DEM)} {rng.choice(_TEN)}"


def generate_staging_dataset(
    *,
    seed: int = 2026,
    scale: str = "smoke",
    overrides: dict[str, int] | None = None,
) -> dict[str, int]:
    """Tạo bộ dữ liệu staging nhất quán, tái lập được theo seed và quy mô."""
    assert_non_production_seed_allowed("seed_staging")
    if scale not in SCALE_PRESETS:
        raise ValueError(f"Quy mô không hợp lệ: {scale}")

    cac_so_luong = dict(SCALE_PRESETS[scale])
    for khoa, gia_tri_don in (overrides or {}).items():
        if gia_tri_don is not None and khoa in cac_so_luong:
            cac_so_luong[khoa] = max(0, int(gia_tri_don))

    bo_sinh_ngau_nhien = random.Random(seed)
    bay_gio = timezone.now()
    ns = f"stg{seed}"
    mat_khau_bam = make_password("StagingMock!2026")

    danh_muc = bootstrap_organization_catalog()
    ds_ban = [danh_muc["departments"]["MEDIA_EVENT"], danh_muc["departments"]["SPECIALTY"], danh_muc["departments"]["TECHNICAL"]]

    # Đảm bảo 3 Ban legacy song song để hỗ trợ RecruitmentRound / LegacyTask
    ban_kieu_cu = []
    for d in ds_ban:
        ld, _ = LegacyDepartment.objects.get_or_create(
            slug=d.slug,
            defaults={"name": d.name, "description": d.short_description, "icon": d.icon, "order": d.display_order},
        )
        ban_kieu_cu.append(ld)

    # 1. Tạo thành viên CLB & Khách (dữ liệu tổng hợp an toàn, không PII thật)
    nguoi_dung_thanh_vien: list[User] = []
    nguoi_dung_khach: list[User] = []

    nguoi_dung_moi: list[User] = []
    ten_dang_nhap_da_co = set(User.objects.values_list("username", flat=True))
    dau_so_goc = 990000000 + (seed % 900) * 10000

    for i in range(cac_so_luong["members"]):
        ten_dang_nhap_mau = f"{ns}_m_{i:04d}"
        if ten_dang_nhap_mau in ten_dang_nhap_da_co:
            continue
        email = f"{ten_dang_nhap_mau}@staging.example.invalid"
        so_dien_thoai = f"0{(dau_so_goc + i):09d}"[-10:]
        ho_ten = _synth_name(bo_sinh_ngau_nhien)
        vai_tro = Role.LEAD if i < 2 else (Role.STAFF if i < max(6, cac_so_luong["members"] // 6) else Role.MEMBER)
        trang_thai = (
            AccountStatus.LOCKED if i % 40 == 39 else AccountStatus.ACTIVE
        )
        nguoi_dung_moi.append(
            User(
                username=ten_dang_nhap_mau,
                password=mat_khau_bam,
                full_name=ho_ten,
                display_name=ho_ten,
                email=email,
                normalized_email=email,
                email_canonical=email,
                phone=so_dien_thoai,
                normalized_phone=so_dien_thoai,
                mssv=f"STG{seed % 100:02d}{i:04d}",
                affiliation=Affiliation.KMA,
                role=vai_tro,
                account_status=trang_thai,
                is_locked=(trang_thai == AccountStatus.LOCKED),
                email_verified_at=bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(10, 300)),
            )
        )

    for i in range(cac_so_luong["guests"]):
        ten_dang_nhap_mau = f"{ns}_g_{i:04d}"
        if ten_dang_nhap_mau in ten_dang_nhap_da_co:
            continue
        email = f"{ten_dang_nhap_mau}@guest.example.invalid"
        so_dien_thoai = f"0{(dau_so_goc + 5000 + i):09d}"[-10:]
        ho_ten = _synth_name(bo_sinh_ngau_nhien)
        trang_thai_tai_khoan = AccountStatus.UNVERIFIED if i % 4 == 0 else AccountStatus.ACTIVE
        nguoi_dung_moi.append(
            User(
                username=ten_dang_nhap_mau,
                password=mat_khau_bam,
                full_name=ho_ten,
                display_name=ho_ten,
                email=email,
                normalized_email=email,
                email_canonical=email,
                phone=so_dien_thoai,
                normalized_phone=so_dien_thoai,
                affiliation=bo_sinh_ngau_nhien.choice([Affiliation.KMA, Affiliation.OTHER_SCHOOL, Affiliation.PUBLIC]),
                role=Role.GUEST,
                account_status=trang_thai_tai_khoan,
                email_verified_at=None if trang_thai_tai_khoan == AccountStatus.UNVERIFIED else bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(1, 90)),
            )
        )

    if nguoi_dung_moi:
        User.objects.bulk_create(nguoi_dung_moi, batch_size=500)

    nguoi_dung_thanh_vien = list(User.objects.filter(username__startswith=f"{ns}_m_").order_by("id"))
    nguoi_dung_khach = list(User.objects.filter(username__startswith=f"{ns}_g_").order_by("id"))
    moi_nguoi_thuc_hien = nguoi_dung_thanh_vien or list(User.objects.order_by("id")[:5])

    # 2. Tư cách thành viên CLB và thành viên Ban
    ma_tu_cach_da_co = set(ClubMembership.objects.filter(user__in=nguoi_dung_thanh_vien).values_list("user_id", flat=True))
    ds_tu_cach_mau = []
    ds_tu_cach_ban_mau = []
    cap_ban_da_co = set(
        DepartmentMembership.objects.filter(user__in=nguoi_dung_thanh_vien).values_list("user_id", "department_id")
    )
    for chi_so, u in enumerate(nguoi_dung_thanh_vien):
        if u.id not in ma_tu_cach_da_co:
            trang_thai_tu_cach = bo_sinh_ngau_nhien.choices(
                [ClubMembershipStatus.ACTIVE, ClubMembershipStatus.SUSPENDED, ClubMembershipStatus.ALUMNI, ClubMembershipStatus.LEFT],
                weights=[82, 6, 8, 4],
            )[0]
            ds_tu_cach_mau.append(
                ClubMembership(
                    user=u,
                    member_code=f"KMG-S{seed % 100:02d}-{chi_so + 1:04d}",
                    status=trang_thai_tu_cach,
                    joined_at=(bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(30, 700))).date(),
                    is_featured=(chi_so < 6),
                    featured_title="Thành viên nổi bật Staging" if chi_so < 6 else "",
                )
            )
        ban_chinh = ds_ban[chi_so % len(ds_ban)]
        if (u.id, ban_chinh.id) not in cap_ban_da_co:
            ds_tu_cach_ban_mau.append(
                DepartmentMembership(
                    user=u,
                    department=ban_chinh,
                    status=DeptMembershipStatus.ACTIVE,
                    joined_at=(bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(20, 400))).date(),
                )
            )
            cap_ban_da_co.add((u.id, ban_chinh.id))
        if chi_so % 4 == 0:
            thu_ky_ban = ds_ban[(chi_so + 1) % len(ds_ban)]
            if (u.id, thu_ky_ban.id) not in cap_ban_da_co:
                ds_tu_cach_ban_mau.append(
                    DepartmentMembership(
                        user=u,
                        department=thu_ky_ban,
                        status=DeptMembershipStatus.ACTIVE,
                        joined_at=(bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(5, 100))).date(),
                    )
                )
                cap_ban_da_co.add((u.id, thu_ky_ban.id))
    if ds_tu_cach_mau:
        ClubMembership.objects.bulk_create(ds_tu_cach_mau, batch_size=500)
    if ds_tu_cach_ban_mau:
        DepartmentMembership.objects.bulk_create(ds_tu_cach_ban_mau, batch_size=500)

    # 3. Hồ sơ ứng tuyển (MembershipApplication + Legacy Application)
    ds_tu_cach_tao = []
    nhom_ung_vien = nguoi_dung_khach or nguoi_dung_thanh_vien
    tu_cach_dang_co = MembershipApplication.objects.filter(motivation__startswith=f"[{ns}]").count()
    don_can_tao = max(0, cac_so_luong["applications"] - tu_cach_dang_co)
    nua_moi = don_can_tao // 2
    for i in range(nua_moi):
        u = nhom_ung_vien[i % len(nhom_ung_vien)]
        st = bo_sinh_ngau_nhien.choice([
            ApplicationStatus.SUBMITTED,
            ApplicationStatus.DEPT_SCREENED,
            ApplicationStatus.APPROVED,
            ApplicationStatus.REJECTED,
        ])
        ds_tu_cach_tao.append(
            MembershipApplication(
                user=u,
                primary_department=ds_ban[i % len(ds_ban)],
                secondary_department=ds_ban[(i + 1) % len(ds_ban)] if i % 3 == 0 else None,
                declared_skills_text=f"Guitar đệm hát, Vocal {bo_sinh_ngau_nhien.choice(_EMOJI_SAMPLES)}",
                motivation=f"[{ns}] Mong muốn giao lưu âm nhạc KMG #{i}",
                status=st,
            )
        )
    if ds_tu_cach_tao:
        MembershipApplication.objects.bulk_create(ds_tu_cach_tao, batch_size=500)

    vong_moi, _ = RecruitmentRound.objects.get_or_create(
        name=f"[{ns}] Đợt tuyển Staging {seed}",
        defaults={
            "opens_at": bay_gio - timedelta(days=20),
            "closes_at": bay_gio + timedelta(days=20),
            "created_by": moi_nguoi_thuc_hien[0],
        },
    )
    ma_ghi_nhan_da_co = set(LegacyApplication.objects.filter(round=vong_moi).values_list("user_id", flat=True))
    ds_ghi_nhan_mau = []
    for i in range(don_can_tao - nua_moi):
        if i >= len(nhom_ung_vien):
            break
        u = nhom_ung_vien[i]
        if u.id in ma_ghi_nhan_da_co:
            continue
        ma_ghi_nhan_da_co.add(u.id)
        ds_ghi_nhan_mau.append(
            LegacyApplication(
                round=vong_moi,
                user=u,
                department=ban_kieu_cu[i % len(ban_kieu_cu)],
                strengths="Guitar Acoustic & Sáng tác",
                level=bo_sinh_ngau_nhien.choice(SkillLevel.values),
                motivation=f"[{ns}] Ứng tuyển đợt {seed}",
                status=bo_sinh_ngau_nhien.choice(LegacyAppStatus.values),
            )
        )
    if ds_ghi_nhan_mau:
        LegacyApplication.objects.bulk_create(ds_ghi_nhan_mau, batch_size=500)

    # 4. Sự kiện & Loại vé & ClubEventProfile
    so_su_kien_da_co = Event.objects.filter(name__startswith=f"[{ns}]").count()
    su_kien_can_tao = max(0, cac_so_luong["events"] - so_su_kien_da_co)
    su_kien_moi = []
    for i in range(su_kien_can_tao):
        st = bo_sinh_ngau_nhien.choices(
            [EventStatus.OPEN, EventStatus.DONE, EventStatus.CLOSED, EventStatus.DRAFT, EventStatus.CANCELLED],
            weights=[35, 30, 15, 10, 10],
        )[0]
        so_ngay_lech = -bo_sinh_ngau_nhien.randint(5, 180) if st == EventStatus.DONE else bo_sinh_ngau_nhien.randint(2, 90)
        luc_bat_dau = bay_gio + timedelta(days=so_ngay_lech)
        su_kien_moi.append(
            Event(
                name=f"[{ns}] Đêm nhạc Acoustic KMG #{i + 1} {bo_sinh_ngau_nhien.choice(_EMOJI_SAMPLES)}",
                description=f"Sự kiện âm nhạc mô phỏng staging tiếng Việt có dấu #{i + 1}.",
                location=bo_sinh_ngau_nhien.choice(["Hội trường A - KMA", "Sân khấu ngoài trời KMA", "Acoustic Cafe Hà Nội"]),
                category=bo_sinh_ngau_nhien.choice(EventCategory.values),
                starts_at=luc_bat_dau,
                ends_at=luc_bat_dau + timedelta(hours=3),
                register_deadline=luc_bat_dau - timedelta(hours=6),
                capacity=bo_sinh_ngau_nhien.randint(60, 220),
                budget=bo_sinh_ngau_nhien.randint(15, 120) * 100000,
                status=st,
                visibility=EventVisibility.INTERNAL if i % 5 == 0 else EventVisibility.PUBLIC,
                created_by=moi_nguoi_thuc_hien[0],
            )
        )
    if su_kien_moi:
        Event.objects.bulk_create(su_kien_moi, batch_size=200)

    su_kien_dan_dung = list(Event.objects.filter(name__startswith=f"[{ns}]").order_by("id"))
    ma_loai_ve_da_co = set(TicketType.objects.filter(event__in=su_kien_dan_dung).values_list("event_id", flat=True))
    ds_loai_ve_mau = []
    ma_su_kien_da_co_ban = set(ClubEventProfile.objects.filter(event__in=su_kien_dan_dung).values_list("event_id", flat=True))
    ds_ban_tham_gia_mau = []
    for chi_so, ev in enumerate(su_kien_dan_dung):
        if ev.id not in ma_loai_ve_da_co:
            gia = 0 if chi_so % 3 == 0 else bo_sinh_ngau_nhien.choice([30000, 50000, 80000])
            ds_loai_ve_mau.append(TicketType(event=ev, name="Vé Tiêu chuẩn", price=gia, quota=max(ev.capacity, 80), sold=0))
        if ev.id not in ma_su_kien_da_co_ban:
            ds_ban_tham_gia_mau.append(
                ClubEventProfile(
                    event=ev,
                    event_scope=ClubEventScope.CLUB_WIDE if ev.visibility == EventVisibility.INTERNAL else ClubEventScope.PUBLIC_SHOW,
                    approval_status=ClubEventApprovalStatus.APPROVED if ev.status != EventStatus.DRAFT else ClubEventApprovalStatus.SUBMITTED,
                    lead_department=ds_ban[chi_so % len(ds_ban)],
                    proposed_by=moi_nguoi_thuc_hien[0],
                    approved_by=moi_nguoi_thuc_hien[min(1, len(moi_nguoi_thuc_hien) - 1)],
                )
            )
    if ds_loai_ve_mau:
        TicketType.objects.bulk_create(ds_loai_ve_mau, batch_size=200)
    if ds_ban_tham_gia_mau:
        ClubEventProfile.objects.bulk_create(ds_ban_tham_gia_mau, batch_size=200)

    loai_ve_dan_dung = list(TicketType.objects.filter(event__in=su_kien_dan_dung).select_related("event"))
    ho_so_dan_dung = list(ClubEventProfile.objects.filter(event__in=su_kien_dan_dung))

    # 5. Vé (Ticket)
    nhom_nguoi_mua = nguoi_dung_khach + nguoi_dung_thanh_vien
    ve_da_co = Ticket.objects.filter(booking_ref__startswith=f"S{seed % 100:02d}").count()
    ve_can_tao = max(0, cac_so_luong["tickets"] - ve_da_co)
    ds_ve_mau = []
    da_ban_theo_loai: dict[int, int] = {}
    for i in range(ve_can_tao):
        tt = loai_ve_dan_dung[i % len(loai_ve_dan_dung)]
        st = bo_sinh_ngau_nhien.choices(
            [TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN, TicketStatus.PENDING, TicketStatus.CANCELLED],
            weights=[40, 35, 15, 10],
        )[0]
        if st != TicketStatus.CANCELLED:
            da_ban_theo_loai[tt.id] = da_ban_theo_loai.get(tt.id, 0) + 1
        ma = f"S{seed % 100:02d}{i:09d}"[:12]
        ds_ve_mau.append(
            Ticket(
                code=ma,
                event=tt.event,
                ticket_type=tt,
                user=nhom_nguoi_mua[i % len(nhom_nguoi_mua)],
                status=st,
                booking_ref=f"S{seed % 100:02d}{i // 2:05d}"[:8],
                price=tt.price,
                confirmed_at=bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(1, 20)) if st in (TicketStatus.CONFIRMED, TicketStatus.CHECKED_IN) else None,
                checked_in_at=bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(1, 10)) if st == TicketStatus.CHECKED_IN else None,
                checked_in_by=moi_nguoi_thuc_hien[0] if st == TicketStatus.CHECKED_IN else None,
            )
        )
    if ds_ve_mau:
        Ticket.objects.bulk_create(ds_ve_mau, batch_size=1000)
        for tt in loai_ve_dan_dung:
            do_lech = da_ban_theo_loai.get(tt.id, 0)
            if do_lech:
                TicketType.objects.filter(pk=tt.pk).update(sold=tt.sold + do_lech)

    # 6. Công việc (ClubTask + Legacy Task)
    viec_da_co = ClubTask.objects.filter(title__startswith=f"[{ns}]").count()
    viec_can_tao = max(0, cac_so_luong["tasks"] - viec_da_co)
    so_chung_nhan = int(viec_can_tao * 0.8)
    so_ban_ghi_cu = viec_can_tao - so_chung_nhan
    ds_chung_nhan_mau = []
    for i in range(so_chung_nhan):
        trang_thai_quy_trinh = bo_sinh_ngau_nhien.choice(TaskWorkflowStatus.values)
        mau_tre_han = (i % 5 == 0 and trang_thai_quy_trinh in (TaskWorkflowStatus.ASSIGNED, TaskWorkflowStatus.IN_PROGRESS))
        han_chot = bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(1, 15)) if mau_tre_han else bay_gio + timedelta(days=bo_sinh_ngau_nhien.randint(1, 30))
        ds_chung_nhan_mau.append(
            ClubTask(
                title=f"[{ns}] Chuẩn bị tiết mục / hậu cần #{i + 1}",
                description="Mô tả công việc mô phỏng giai đoạn staging KMG.",
                department=ds_ban[i % len(ds_ban)],
                event=su_kien_dan_dung[i % len(su_kien_dan_dung)] if su_kien_dan_dung and i % 3 != 0 else None,
                priority=bo_sinh_ngau_nhien.choice(TaskPriority.values),
                workflow_status=trang_thai_quy_trinh,
                progress_percent=100 if trang_thai_quy_trinh == TaskWorkflowStatus.APPROVED else bo_sinh_ngau_nhien.choice([0, 25, 50, 75]),
                deadline=han_chot,
                reassignment_needed=(i % 25 == 0),
                created_by=moi_nguoi_thuc_hien[0],
            )
        )
    if ds_chung_nhan_mau:
        ClubTask.objects.bulk_create(ds_chung_nhan_mau, batch_size=500)
        luc_tao_tep = list(ClubTask.objects.filter(title__startswith=f"[{ns}]").order_by("-id")[:len(ds_chung_nhan_mau)])
        ds_nguoi_nhan_viec = [
            ClubTaskAssignee(task=t, user=moi_nguoi_thuc_hien[chi_so % len(moi_nguoi_thuc_hien)], assigned_by=moi_nguoi_thuc_hien[0])
            for chi_so, t in enumerate(luc_tao_tep)
        ]
        ClubTaskAssignee.objects.bulk_create(ds_nguoi_nhan_viec, batch_size=500)

    ds_ban_ghi_cu = [
        LegacyTask(
            event=su_kien_dan_dung[i % len(su_kien_dan_dung)] if su_kien_dan_dung else None,
            department=ban_kieu_cu[i % len(ban_kieu_cu)],
            title=f"[{ns}] Tác vụ cũ #{i + 1}",
            assignee=moi_nguoi_thuc_hien[i % len(moi_nguoi_thuc_hien)],
            deadline=bay_gio + timedelta(days=bo_sinh_ngau_nhien.randint(-5, 25)),
            status=bo_sinh_ngau_nhien.choice(LegacyTaskStatus.values),
            created_by=moi_nguoi_thuc_hien[0],
        )
        for i in range(so_ban_ghi_cu)
    ]
    if ds_ban_ghi_cu:
        LegacyTask.objects.bulk_create(ds_ban_ghi_cu, batch_size=500)

    # 7. Điểm danh sự kiện CLB (EventAttendance)
    diem_danh_da_co = EventAttendance.objects.filter(club_event__in=ho_so_dan_dung).count()
    diem_danh_can_tao = max(0, cac_so_luong["attendances"] - diem_danh_da_co)
    cap_diem_danh_da_co = set(
        EventAttendance.objects.filter(club_event__in=ho_so_dan_dung).values_list("club_event_id", "user_id")
    )
    ds_diem_danh_mau = []
    if ho_so_dan_dung:
        for ho_so_moi in ho_so_dan_dung:
            for u in moi_nguoi_thuc_hien:
                if len(ds_diem_danh_mau) >= diem_danh_can_tao:
                    break
                if (ho_so_moi.id, u.id) in cap_diem_danh_da_co:
                    continue
                cap_diem_danh_da_co.add((ho_so_moi.id, u.id))
                xac_nhan_tham_gia = bo_sinh_ngau_nhien.choices(
                    [RsvpStatus.CONFIRMED_ATTENDING, RsvpStatus.DECLINED_EXEMPTED, RsvpStatus.PENDING_RESPONSE],
                    weights=[70, 15, 15],
                )[0]
                chk = (
                    CheckinStatus.PRESENT
                    if xac_nhan_tham_gia == RsvpStatus.CONFIRMED_ATTENDING and bo_sinh_ngau_nhien.random() < 0.78
                    else (CheckinStatus.NO_SHOW if xac_nhan_tham_gia == RsvpStatus.CONFIRMED_ATTENDING else CheckinStatus.NOT_YET)
                )
                ds_diem_danh_mau.append(
                    EventAttendance(
                        club_event=ho_so_moi,
                        user=u,
                        rsvp_status=xac_nhan_tham_gia,
                        decline_reason="Bận lịch thi" if xac_nhan_tham_gia == RsvpStatus.DECLINED_EXEMPTED else "",
                        checkin_status=chk,
                        checked_in_by=moi_nguoi_thuc_hien[0] if chk == CheckinStatus.PRESENT else None,
                        checked_in_at=bay_gio - timedelta(days=1) if chk == CheckinStatus.PRESENT else None,
                    )
                )
            if len(ds_diem_danh_mau) >= diem_danh_can_tao:
                break
    if ds_diem_danh_mau:
        EventAttendance.objects.bulk_create(ds_diem_danh_mau, batch_size=1000)

    # 8. Giao dịch tài chính (FinancialTransaction — tuân thủ Maker != Checker & immutability)
    hang_muc_thu, _ = FundCategory.objects.get_or_create(
        code="STG_INCOME", defaults={"name": "Thu sự kiện Staging", "tx_type": FundCategoryType.INCOME}
    )
    hang_muc_chi, _ = FundCategory.objects.get_or_create(
        code="STG_EXPENSE", defaults={"name": "Chi tổ chức Staging", "tx_type": FundCategoryType.EXPENSE}
    )
    hang_muc_dieu_chinh, _ = FundCategory.objects.get_or_create(
        code="STG_ADJUST", defaults={"name": "Điều chỉnh Staging", "tx_type": FundCategoryType.ADJUSTMENT}
    )
    phieu_da_co = FinancialTransaction.objects.filter(tx_code__startswith=f"STG{seed % 100:02d}-").count()
    phieu_can_tao = max(0, cac_so_luong["finance_txs"] - phieu_da_co)
    nguoi_lap = moi_nguoi_thuc_hien[0]
    nguoi_kiem = moi_nguoi_thuc_hien[1] if len(moi_nguoi_thuc_hien) > 1 else moi_nguoi_thuc_hien[0]
    ma_da_xac_nhan: list[FinancialTransaction] = []
    for i in range(phieu_can_tao):
        ma_phieu = f"STG{seed % 100:02d}-{i + 1:05d}"
        if FinancialTransaction.objects.filter(tx_code=ma_phieu).exists():
            continue
        la_dieu_chinh = (i % 15 == 14 and bool(ma_da_xac_nhan))
        if la_dieu_chinh:
            phieu_goc = ma_da_xac_nhan[-1]
            FinancialTransaction.objects.create(
                tx_code=ma_phieu,
                tx_type=TransactionType.ADJUSTMENT,
                status=TransactionStatus.CONFIRMED,
                category=hang_muc_dieu_chinh,
                department=phieu_goc.department,
                title=f"Điều chỉnh bù trừ cho {phieu_goc.tx_code}",
                amount=50000,
                adjustment_direction=AdjustmentDirection.DEBIT,
                adjusted_from=phieu_goc,
                transaction_date=bay_gio.date(),
                created_by=nguoi_lap,
                approved_by=nguoi_kiem if nguoi_kiem.id != nguoi_lap.id else None,
                approved_at=bay_gio if nguoi_kiem.id != nguoi_lap.id else None,
            )
            continue
        loai_phieu = TransactionType.INCOME if i % 3 == 0 else TransactionType.EXPENSE
        trang_thai = bo_sinh_ngau_nhien.choices(
            [TransactionStatus.CONFIRMED, TransactionStatus.PENDING_APPROVAL, TransactionStatus.REJECTED],
            weights=[70, 20, 10],
        )[0]
        if nguoi_kiem.id == nguoi_lap.id and trang_thai == TransactionStatus.CONFIRMED:
            trang_thai = TransactionStatus.PENDING_APPROVAL
        doi_tuong = FinancialTransaction.objects.create(
            tx_code=ma_phieu,
            tx_type=loai_phieu,
            status=trang_thai,
            category=hang_muc_thu if loai_phieu == TransactionType.INCOME else hang_muc_chi,
            department=ds_ban[i % len(ds_ban)],
            club_event=ho_so_dan_dung[i % len(ho_so_dan_dung)] if ho_so_dan_dung else None,
            title=f"Giao dịch quỹ mô phỏng #{i + 1}",
            amount=bo_sinh_ngau_nhien.randint(10, 450) * 10000,
            transaction_date=(bay_gio - timedelta(days=bo_sinh_ngau_nhien.randint(0, 120))).date(),
            created_by=nguoi_lap,
            approved_by=nguoi_kiem if trang_thai == TransactionStatus.CONFIRMED else None,
            approved_at=bay_gio if trang_thai == TransactionStatus.CONFIRMED else None,
            rejection_reason="Thiếu hóa đơn hợp lệ" if trang_thai == TransactionStatus.REJECTED else "",
        )
        if trang_thai == TransactionStatus.CONFIRMED:
            ma_da_xac_nhan.append(doi_tuong)

    # 9. Tài liệu mật (ConfidentialDocument)
    loai_tai_lieu, _ = DocumentCategory.objects.get_or_create(
        department=ds_ban[0], code="STG_DOC", defaults={"name": "Tài liệu Staging"}
    )
    tai_lieu_da_co = ConfidentialDocument.objects.filter(code__startswith=f"DOC-{seed % 100:02d}-").count()
    tai_lieu_can_tao = max(0, cac_so_luong["documents"] - tai_lieu_da_co)
    ds_tai_lieu_mau = [
        ConfidentialDocument(
            code=f"DOC-{seed % 100:02d}-{i + 1:04d}",
            title=f"[{ns}] Hợp âm & Kịch bản Chương trình #{i + 1}",
            description="Tài liệu lưu kho kiểm thử phân quyền.",
            department=ds_ban[i % len(ds_ban)],
            category=loai_tai_lieu,
            classification=bo_sinh_ngau_nhien.choice(DocumentClassification.values),
            owner=moi_nguoi_thuc_hien[i % len(moi_nguoi_thuc_hien)],
        )
        for i in range(tai_lieu_can_tao)
    ]
    if ds_tai_lieu_mau:
        ConfidentialDocument.objects.bulk_create(ds_tai_lieu_mau, batch_size=500)

    # 10. Bài đăng & Bình luận mạng xã hội nội bộ (SocialPost & SocialComment)
    bai_dang_da_co = SocialPost.objects.filter(content__startswith=f"[{ns}]").count()
    bai_dang_can_tao = max(0, cac_so_luong["posts"] - bai_dang_da_co)
    ds_bai_dang_mau = [
        SocialPost(
            author=moi_nguoi_thuc_hien[i % len(moi_nguoi_thuc_hien)],
            department=ds_ban[i % len(ds_ban)],
            visibility=bo_sinh_ngau_nhien.choice(SocialPostVisibility.values),
            content=f"[{ns}] Chia sẻ buổi tập Guitar & Acoustic #{i + 1} {bo_sinh_ngau_nhien.choice(_EMOJI_SAMPLES)}. Âm nhạc gắn kết KMG!",
        )
        for i in range(bai_dang_can_tao)
    ]
    if ds_bai_dang_mau:
        SocialPost.objects.bulk_create(ds_bai_dang_mau, batch_size=500)

    bai_dan_dung = list(SocialPost.objects.filter(content__startswith=f"[{ns}]").order_by("id"))
    binh_luan_da_co = SocialComment.objects.filter(post__in=bai_dan_dung).count() if bai_dan_dung else 0
    binh_luan_can_tao = max(0, cac_so_luong["comments"] - binh_luan_da_co)
    if bai_dan_dung and binh_luan_can_tao > 0:
        ds_binh_luan_mau = [
            SocialComment(
                post=bai_dan_dung[i % len(bai_dan_dung)],
                author=moi_nguoi_thuc_hien[i % len(moi_nguoi_thuc_hien)],
                content=f"Bình luận staging #{i + 1}: Tiết mục quá cháy! {bo_sinh_ngau_nhien.choice(_EMOJI_SAMPLES)}",
            )
            for i in range(binh_luan_can_tao)
        ]
        SocialComment.objects.bulk_create(ds_binh_luan_mau, batch_size=1000)

    # 11. Tin nhắn mã hóa AES-256-GCM (20,000 bản ghi quy mô full)
    hoi_thoai, _ = Conversation.objects.get_or_create(
        channel_scope_key=f"STAGING:{seed}:CLUB",
        defaults={
            "conv_type": ConversationType.CLUB_WIDE,
            "title": f"[{ns}] Kênh Staging Toàn CLB",
            "encrypted_dek": generate_wrapped_dek(),
            "created_by": moi_nguoi_thuc_hien[0],
        },
    )
    tu_cach_clb_da_co = set(ConversationMember.objects.filter(conversation=hoi_thoai).values_list("user_id", flat=True))
    tu_cach_clb_moi = [
        ConversationMember(conversation=hoi_thoai, user=u, member_role=ConversationMemberRole.OWNER if chi_so == 0 else ConversationMemberRole.MEMBER)
        for chi_so, u in enumerate(moi_nguoi_thuc_hien[:50])
        if u.id not in tu_cach_clb_da_co
    ]
    if tu_cach_clb_moi:
        ConversationMember.objects.bulk_create(tu_cach_clb_moi, batch_size=200)

    tin_nhan_da_co = ChatMessage.objects.filter(conversation=hoi_thoai).count()
    tin_can_tao = max(0, cac_so_luong["messages"] - tin_nhan_da_co)
    if tin_can_tao > 0:
        dek = unwrap_dek(hoi_thoai.encrypted_dek)
        # Dùng 1 vòng lặp sạch: vẫn tạo AES-256-GCM ciphertext thực với nonce 12B độc lập mỗi tin nhắn
        nhom_nguoi_gui = moi_nguoi_thuc_hien[:20]
        lo_tin: list[ChatMessage] = []
        for i in range(tin_can_tao):
            nguoi_gui = nhom_nguoi_gui[i % len(nhom_nguoi_gui)]
            iv, ct = encrypt_message_text(
                dek=dek,
                plaintext=f"Tin nhắn luyện tập #{i + 1} KMG {bo_sinh_ngau_nhien.choice(_EMOJI_SAMPLES)}",
                conversation_id=hoi_thoai.id,
                sender_id=nguoi_gui.id,
            )
            lo_tin.append(ChatMessage(conversation=hoi_thoai, sender=nguoi_gui, ciphertext=ct, iv_nonce=iv))
            if len(lo_tin) >= 2000:
                ChatMessage.objects.bulk_create(lo_tin, batch_size=1000)
                lo_tin.clear()
        if lo_tin:
            ChatMessage.objects.bulk_create(lo_tin, batch_size=1000)

    # 12. Thông báo (10,000 bản ghi)
    thong_bao_da_co = Notification.objects.filter(title__startswith=f"[{ns}]").count()
    thong_bao_can_tao = max(0, cac_so_luong["notifications"] - thong_bao_da_co)
    if thong_bao_can_tao > 0:
        lo_thong_bao: list[Notification] = []
        vong_nguoi_dung = nguoi_dung_thanh_vien + nguoi_dung_khach
        for i in range(thong_bao_can_tao):
            lo_thong_bao.append(
                Notification(
                    user=vong_nguoi_dung[i % len(vong_nguoi_dung)],
                    kind=NotificationKind.ANNOUNCEMENT,
                    title=f"[{ns}] Thông báo lịch tập #{i + 1}",
                    message="Thông báo mô phỏng staging KMG.",
                    is_read=(i % 3 != 0),
                )
            )
            if len(lo_thong_bao) >= 2000:
                Notification.objects.bulk_create(lo_thong_bao, batch_size=1000)
                lo_thong_bao.clear()
        if lo_thong_bao:
            Notification.objects.bulk_create(lo_thong_bao, batch_size=1000)

    # 13. Nhật ký (50,000 bản ghi: AuditLog + AIInteractionLog — không PII thật)
    nua_nhat_ky = cac_so_luong["logs"] // 2
    nhat_ky_khac = cac_so_luong["logs"] - nua_nhat_ky
    nhat_ky_da_co = AuditLog.objects.filter(target__startswith=f"[{ns}]").count()
    nhat_ky_can_tao = max(0, nua_nhat_ky - nhat_ky_da_co)
    if nhat_ky_can_tao > 0:
        lo_nhat_ky: list[AuditLog] = []
        for i in range(nhat_ky_can_tao):
            lo_nhat_ky.append(
                AuditLog(
                    user=moi_nguoi_thuc_hien[i % len(moi_nguoi_thuc_hien)],
                    action="STAGING_CHECK",
                    target=f"[{ns}]:item:{i}",
                    note="Nhật ký mô phỏng staging",
                    ip_address="192.0.2.10",
                )
            )
            if len(lo_nhat_ky) >= 2500:
                AuditLog.objects.bulk_create(lo_nhat_ky, batch_size=1000)
                lo_nhat_ky.clear()
        if lo_nhat_ky:
            AuditLog.objects.bulk_create(lo_nhat_ky, batch_size=1000)

    xem_truoc_ai = f"s{seed % 10000:04d}-v1"
    nhat_ky_ai_da_co = AIInteractionLog.objects.filter(prompt_version=xem_truoc_ai).count()
    ai_can_tao = max(0, nhat_ky_khac - nhat_ky_ai_da_co)
    if ai_can_tao > 0:
        lo_ai: list[AIInteractionLog] = []
        for i in range(ai_can_tao):
            lo_ai.append(
                AIInteractionLog(
                    question=f"Lịch tập Guitar KMG tuần này #{i + 1}?",
                    intent="events_list",
                    source="rules",
                    answer_preview="Câu trả lời mô phỏng không chứa dữ liệu cá nhân.",
                    latency_ms=bo_sinh_ngau_nhien.randint(8, 120),
                    model_name="mock",
                    prompt_version=xem_truoc_ai,
                )
            )
            if len(lo_ai) >= 2500:
                AIInteractionLog.objects.bulk_create(lo_ai, batch_size=1000)
                lo_ai.clear()
        if lo_ai:
            AIInteractionLog.objects.bulk_create(lo_ai, batch_size=1000)

    return {
        "members": len(nguoi_dung_thanh_vien),
        "guests": len(nguoi_dung_khach),
        "applications": MembershipApplication.objects.filter(motivation__startswith=f"[{ns}]").count() + LegacyApplication.objects.filter(round=vong_moi).count(),
        "events": len(su_kien_dan_dung),
        "tickets": Ticket.objects.filter(booking_ref__startswith=f"S{seed % 100:02d}").count(),
        "tasks": ClubTask.objects.filter(title__startswith=f"[{ns}]").count() + LegacyTask.objects.filter(title__startswith=f"[{ns}]").count(),
        "attendances": EventAttendance.objects.filter(club_event__in=ho_so_dan_dung).count(),
        "finance_txs": FinancialTransaction.objects.filter(tx_code__startswith=f"STG{seed % 100:02d}-").count(),
        "documents": ConfidentialDocument.objects.filter(code__startswith=f"DOC-{seed % 100:02d}-").count(),
        "posts": len(bai_dan_dung),
        "comments": SocialComment.objects.filter(post__in=bai_dan_dung).count() if bai_dan_dung else 0,
        "messages": ChatMessage.objects.filter(conversation=hoi_thoai).count(),
        "notifications": Notification.objects.filter(title__startswith=f"[{ns}]").count(),
        "logs": AuditLog.objects.filter(target__startswith=f"[{ns}]").count() + AIInteractionLog.objects.filter(prompt_version=xem_truoc_ai).count(),
    }
