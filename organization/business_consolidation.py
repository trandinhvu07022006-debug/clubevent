"""
Công cụ kiểm kê, ánh xạ và diễn tập chuyển đổi Hợp nhất Hệ thống Nghiệp vụ (`BUS-01`, `BUS-03`).

Chuyển đổi an toàn, idempotent từ 3 mô hình legacy sang Canonical Models:
  1. `organizing.Department` -> `organization.Department` (+ `DepartmentMembership`, `DEPT_HEAD`)
  2. `organizing.Task` -> `operations.ClubTask` (+ `TaskAssignee`)
  3. `recruitment.Application` -> `organization.MembershipApplication`

Nguyên tắc an toàn:
  - Không xóa hoặc sửa bản ghi ở các bảng cũ.
  - Mặc định `dry_run=True` (rollback giao dịch sau khi đối soát).
  - Hỗ trợ chạy lại idempotent: dùng natural key / `category_tag` marker để tránh nhân bản.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone


@dataclass
class ConsolidationReport:
    """Kết quả một lần hợp nhất dữ liệu cũ sang mô hình mới: đã tạo, bỏ qua vì trùng, chưa ghép được và lỗi."""
    dry_run: bool
    source_counts: dict[str, int] = field(default_factory=dict)
    created: dict[str, int] = field(default_factory=dict)
    skipped_duplicate: dict[str, int] = field(default_factory=dict)
    unmapped_notes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    target_counts_after: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "ok": self.ok,
            "source_counts": self.source_counts,
            "created": self.created,
            "skipped_duplicate": self.skipped_duplicate,
            "target_counts_after": self.target_counts_after,
            "unmapped_notes": self.unmapped_notes,
            "errors": self.errors,
        }


_TASK_PRIORITY_MAP = {
    "LOW": "LOW",
    "NORMAL": "MEDIUM",
    "HIGH": "HIGH",
    "URGENT": "URGENT",
}

_TASK_STATUS_MAP = {
    "TODO": "ASSIGNED",
    "DOING": "IN_PROGRESS",
    "DONE": "APPROVED",
}

_APP_STATUS_MAP = {
    "PENDING": "SUBMITTED",
    "INTERVIEW": "DEPT_SCREENED",
    "APPROVED": "APPROVED",
    "REJECTED": "REJECTED",
}


def _gen_dept_code(slug: str) -> str:
    tho = (slug or "DEPT").upper().replace("-", "_")
    du_lieu_hop_le = "".join(ch for ch in tho if ch.isalnum() or ch == "_")
    return (du_lieu_hop_le or "DEPT")[:32]


def run_unified_business_rehearsal(*, dry_run: bool = True) -> ConsolidationReport:
    """Chạy kiểm kê, ánh xạ và đối soát 3 cặp mô hình song song (`dry_run=True` mặc định)."""
    from operations.models import AssigneeRole, ClubTask, ClubTaskAssignee
    from organization.models import (
        Appointment,
        Department as OrgDepartment,
        DepartmentMembership,
        DeptMembershipStatus,
        MembershipApplication,
        Position,
        PositionCode,
        ScopeType,
    )
    from organizing.models import Department as LegacyDepartment, Task as LegacyTask
    from recruitment.models import Application as LegacyApplication

    bao_cao_tong_hop = ConsolidationReport(
        dry_run=dry_run,
        source_counts={
            "organizing.Department": LegacyDepartment.objects.count(),
            "organizing.Task": LegacyTask.objects.count(),
            "recruitment.Application": LegacyApplication.objects.count(),
        },
        created={"Department": 0, "DepartmentMembership": 0, "ClubTask": 0, "MembershipApplication": 0},
        skipped_duplicate={"Department": 0, "DepartmentMembership": 0, "ClubTask": 0, "MembershipApplication": 0},
    )

    with transaction.atomic():
        # 1. Chuyển organizing.Department sang organization.Department
        bang_tra_ban: dict[int, OrgDepartment] = {}
        for ban_cu in LegacyDepartment.objects.prefetch_related("members").select_related("lead").order_by("id"):
            dang_chuan = OrgDepartment.objects.filter(slug=ban_cu.slug).first()
            if dang_chuan is None:
                ma = _gen_dept_code(ban_cu.slug)
                if OrgDepartment.objects.filter(code=ma).exists():
                    ma = f"{ma[:26]}_{ban_cu.id}"[:32]
                dang_chuan = OrgDepartment.objects.create(
                    code=ma,
                    name=ban_cu.name[:120],
                    slug=ban_cu.slug[:80],
                    short_description=(ban_cu.description or "")[:255],
                    description=ban_cu.description or "",
                    icon=(ban_cu.icon or "bi-music-note-list")[:60],
                    display_order=ban_cu.order,
                    is_active=True,
                )
                bao_cao_tong_hop.created["Department"] += 1
            else:
                bao_cao_tong_hop.skipped_duplicate["Department"] += 1
            bang_tra_ban[ban_cu.id] = dang_chuan

            # Đồng bộ thành viên M2M sang DepartmentMembership
            for thanh_vien in ban_cu.members.all():
                _, tin_tao_luc = DepartmentMembership.objects.get_or_create(
                    user=thanh_vien,
                    department=dang_chuan,
                    defaults={"status": DeptMembershipStatus.ACTIVE},
                )
                if tin_tao_luc:
                    bao_cao_tong_hop.created["DepartmentMembership"] += 1
                else:
                    bao_cao_tong_hop.skipped_duplicate["DepartmentMembership"] += 1

            # Đồng bộ Trưởng ban nếu Ban đích chưa có Trưởng ban đương nhiệm
            if ban_cu.lead_id:
                chuc_vu_truong_ban = Position.objects.filter(code=PositionCode.DEPT_HEAD).first()
                if chuc_vu_truong_ban and not Appointment.objects.filter(
                    department=dang_chuan, position=chuc_vu_truong_ban, is_active=True
                ).exists():
                    Appointment.objects.create(
                        user=ban_cu.lead,
                        position=chuc_vu_truong_ban,
                        scope_type=ScopeType.DEPARTMENT,
                        department=dang_chuan,
                        title_note="Đồng bộ từ mô hình Ban cũ",
                    )

        # Ban dự phòng cho các Task chung không gắn Department
        ban_du_phong = OrgDepartment.objects.filter(is_active=True).order_by("display_order", "id").first()

        # 2. Chuyển organizing.Task sang operations.ClubTask
        for viec_cu in LegacyTask.objects.select_related("department", "event", "assignee", "created_by").order_by("id"):
            dau_hieu = f"legacy_task:{viec_cu.id}"
            if ClubTask.objects.filter(category_tag=dau_hieu).exists():
                bao_cao_tong_hop.skipped_duplicate["ClubTask"] += 1
                continue
            ban_dich = bang_tra_ban.get(viec_cu.department_id) if viec_cu.department_id else ban_du_phong
            if ban_dich is None:
                bao_cao_tong_hop.errors.append(f"organizing.Task#{viec_cu.id}: không có Ban đích hợp lệ.")
                continue
            if viec_cu.department_id is None:
                bao_cao_tong_hop.unmapped_notes.append(
                    f"organizing.Task#{viec_cu.id} ('{viec_cu.title}') không gắn Ban -> ánh xạ về Ban '{ban_dich.name}'."
                )

            mo_ta_ngan = viec_cu.description or ""
            if viec_cu.note:
                mo_ta_ngan = f"{mo_ta_ngan}\n[Ghi chú cũ]: {viec_cu.note}".strip()
            han_chot = viec_cu.deadline or (viec_cu.created_at + timedelta(days=7))
            viec_clb = ClubTask.objects.create(
                title=viec_cu.title[:200],
                description=mo_ta_ngan,
                department=ban_dich,
                event=viec_cu.event,
                category_tag=dau_hieu,
                priority=_TASK_PRIORITY_MAP.get(viec_cu.priority, "MEDIUM"),
                workflow_status=_TASK_STATUS_MAP.get(viec_cu.status, "ASSIGNED"),
                progress_percent=100 if viec_cu.status == "DONE" else (50 if viec_cu.status == "DOING" else 0),
                deadline=han_chot,
                created_by=viec_cu.created_by,
                completed_at=viec_cu.done_at if viec_cu.status == "DONE" else None,
            )
            if viec_cu.assignee_id:
                ClubTaskAssignee.objects.get_or_create(
                    task=viec_clb,
                    user=viec_cu.assignee,
                    defaults={"role": AssigneeRole.LEAD},
                )
            bao_cao_tong_hop.created["ClubTask"] += 1

        # 3. Chuyển recruitment.Application sang organization.MembershipApplication
        for don_cu in LegacyApplication.objects.select_related("user", "department", "reviewer").order_by("id"):
            ban_dich = bang_tra_ban.get(don_cu.department_id) if don_cu.department_id else ban_du_phong
            if ban_dich is None:
                bao_cao_tong_hop.errors.append(f"recruitment.Application#{don_cu.id}: không có Ban đích hợp lệ.")
                continue
            trang_thai_dich = _APP_STATUS_MAP.get(don_cu.status, "SUBMITTED")
            co_ton_tai = MembershipApplication.objects.filter(
                user=don_cu.user,
                primary_department=ban_dich,
                motivation=don_cu.motivation[:1500],
            ).exists()
            if co_ton_tai:
                bao_cao_tong_hop.skipped_duplicate["MembershipApplication"] += 1
                continue

            phan_sang_loc = []
            if don_cu.interview_at:
                phan_sang_loc.append(f"Lịch casting/PV: {timezone.localtime(don_cu.interview_at):%H:%M %d/%m/%Y}")
            if don_cu.review_note:
                phan_sang_loc.append(don_cu.review_note)

            MembershipApplication.objects.create(
                user=don_cu.user,
                primary_department=ban_dich,
                declared_skills_text=f"{don_cu.strengths} ({don_cu.get_level_display()})"[:255],
                motivation=(don_cu.motivation or "Đăng ký gia nhập KMG")[:1500],
                portfolio_url=don_cu.portfolio_url or "",
                status=trang_thai_dich,
                screening_note=" · ".join(phan_sang_loc)[:255],
                reviewed_by=don_cu.reviewer,
                reviewed_at=don_cu.reviewed_at,
                decision_note=(don_cu.review_note or "")[:255] if trang_thai_dich in ("APPROVED", "REJECTED") else "",
            )
            bao_cao_tong_hop.created["MembershipApplication"] += 1

        # Đối soát số lượng sau ánh xạ
        bao_cao_tong_hop.target_counts_after = {
            "organization.Department": OrgDepartment.objects.count(),
            "operations.ClubTask": ClubTask.objects.count(),
            "organization.MembershipApplication": MembershipApplication.objects.count(),
        }

        if dry_run:
            transaction.set_rollback(True)

    return bao_cao_tong_hop
