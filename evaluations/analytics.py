"""
Phân tích Vận hành & Đánh giá Cấp Ban & Toàn CLB (`evaluations.analytics`).

Tuân thủ:
- Chỉ thị 3.3: Tuyệt đối KHÔNG xếp hạng điểm số (no numeric leaderboard) giữa các thành viên.
- Phân quyền theo phạm vi:
  - Toàn CLB: Ban Chủ nhiệm & Cố vấn (Cố vấn ở chế độ Hard Read-Only `INV-04`, che thông tin cá nhân `PA-07`).
  - Cấp Ban: Trưởng ban & Phó ban trong phạm vi Ban quản lý.
- `SEC-02`: Xuất CSV an toàn bằng `safe_csv_row` chống Formula Injection.
"""
from __future__ import annotations

import csv
import io
from typing import Any

from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import User
from core.security import safe_csv_row
from operations.models import (
    CheckinStatus,
    ClubEventProfile,
    ClubTask,
    DisciplineCase,
    DisciplineStatus,
    EventAttendance,
    TaskWorkflowStatus,
)
from operations.services import redact_pii_for_advisor
from organization.models import (
    Appointment,
    ClubMembership,
    ClubMembershipStatus,
    Department,
    DepartmentMembership,
    DeptMembershipStatus,
    UserSkill,
)
from organization.permissions import PermissionEngine
from programs.models import (
    ConfidentialDocument,
    DepartmentProposal,
    PracticeParticipant,
    PracticeResponseStatus,
    PracticeSession,
    ProposalStatus,
    TrainingCourse,
    TrainingEnrollment,
    TrainingEnrollmentStatus,
)
from programs.services import _is_pure_advisor
from social.models import SocialPost

from .models import (
    EvaluationCycle,
    EvaluationCycleStatus,
    EvaluationStatus,
    MemberEvaluation,
    MemberRecognition,
    OverallRating,
    RecognitionStatus,
)
from .services import can_draft_in_department


def can_view_club_analytics(actor: User, *, _preloaded: dict | None = None) -> bool:
    if not actor or not getattr(actor, "is_authenticated", False):
        return False
    return any(
        PermissionEngine.authorize(actor, ma, _preloaded=_preloaded)
        for ma in (
            "club.overview.supervise",
            "club.report.export",
            "club.dept.supervise_ops",
            "club.evaluation.finalize",
        )
    )


def can_view_dept_analytics(actor: User, department: Department) -> bool:
    if not actor or not getattr(actor, "is_authenticated", False):
        return False
    if can_view_club_analytics(actor):
        return True
    return PermissionEngine.authorize(
        actor, "dept.progress.view_summary", department=department
    )


def accessible_departments_for_analytics(actor: User) -> list[Department]:
    tat_ca_ban = list(Department.objects.filter(is_active=True))
    if can_view_club_analytics(actor):
        return tat_ca_ban
    # Ban của chính người xem đứng đầu, vì trang mở sẵn Ban đầu tiên.
    rieng = set(DepartmentMembership.objects.filter(user=actor, status="ACTIVE").values_list("department_id", flat=True))
    ds_phu_trach = set(Appointment.objects.filter(user=actor, is_active=True, department__isnull=False).values_list("department_id", flat=True))
    return sorted((d for d in tat_ca_ban if can_view_dept_analytics(actor, d)), key=lambda d: (d.pk not in ds_phu_trach, d.pk not in rieng))


def build_department_analytics(actor: User, department: Department) -> dict[str, Any]:
    """Tổng hợp chỉ số vận hành & đánh giá trong phạm vi 1 Ban."""
    if not can_view_dept_analytics(actor, department):
        raise PermissionDenied(f"Bạn không có quyền xem thống kê của {department.name}.")
    tom_tat = _build_department_summaries([department])[0]
    # Ban ít người thì từ bảng đếm đoán ra được kết quả của từng người, nên chỉ người làm đánh giá mới nhận.
    if not (can_view_club_analytics(actor) or can_draft_in_department(actor, department)):
        tom_tat["evaluations"] = None
    return tom_tat


def _build_department_summaries(departments: list[Department]) -> list[dict[str, Any]]:
    """Chỉ gọi sau kiểm tra quyền; gom mỗi bảng một lần cho toàn bộ Ban được phép.

    Không JOIN nhiều quan hệ một-nhiều trong cùng phép đếm vì sẽ nhân số liệu.
    Không cache kết quả theo người dùng để tránh quyền vừa thu hồi còn hiệu lực.
    """
    if not departments:
        return []
    ds_ma_ban = [phong_ban.pk for phong_ban in departments]
    bay_gio = timezone.now()

    def grouped(queryset, field="department_id", **aggregates):
        return {
            dong_du_lieu[field]: dong_du_lieu
            for dong_du_lieu in queryset.filter(**{f"{field}__in": ds_ma_ban})
            .order_by().values(field).annotate(**(aggregates or {"total": Count("pk")}))
        }

    ds_thanh_vien = grouped(DepartmentMembership.objects.filter(status=DeptMembershipStatus.ACTIVE))
    viec_dang_mo = ~Q(workflow_status__in=[
        TaskWorkflowStatus.APPROVED, TaskWorkflowStatus.REJECTED, TaskWorkflowStatus.CANCELLED,
    ])
    ds_viec = grouped(
        ClubTask.objects.all(),
        total=Count("pk"),
        approved=Count("pk", filter=Q(workflow_status=TaskWorkflowStatus.APPROVED)),
        open=Count("pk", filter=viec_dang_mo),
        overdue=Count("pk", filter=viec_dang_mo & Q(deadline__lt=bay_gio)),
    )
    ds_su_kien = grouped(ClubEventProfile.objects.all(), "lead_department_id")
    luot_diem_danh = grouped(
        EventAttendance.objects.all(), "club_event__lead_department_id",
        total=Count("pk"),
        present=Count("pk", filter=Q(checkin_status__in=[CheckinStatus.PRESENT, CheckinStatus.LATE])),
    )
    ds_khoa_hoc = grouped(TrainingCourse.objects.all())
    luot_hoan_thanh = grouped(
        TrainingEnrollment.objects.filter(status=TrainingEnrollmentStatus.COMPLETED),
        "course__department_id",
    )
    ds_buoi_tap = grouped(PracticeSession.objects.all())
    buoi_tap_da_du = grouped(
        PracticeParticipant.objects.filter(response_status=PracticeResponseStatus.ATTENDED),
        "session__department_id",
    )
    ds_de_xuat = grouped(
        DepartmentProposal.objects.all(),
        total=Count("pk"),
        approved=Count("pk", filter=Q(status__in=[
            ProposalStatus.APPROVED, ProposalStatus.IN_PROGRESS, ProposalStatus.COMPLETED,
        ])),
    )
    ds_van_ban = grouped(ConfidentialDocument.objects.filter(is_archived=False))
    dot_moi_nhat = EvaluationCycle.objects.filter(status=EvaluationCycleStatus.OPEN).order_by("-starts_on").first()
    truy_van_danh_gia = MemberEvaluation.objects.all()
    if dot_moi_nhat:
        truy_van_danh_gia = truy_van_danh_gia.filter(cycle=dot_moi_nhat)
    ds_danh_gia = grouped(
        truy_van_danh_gia,
        total=Count("pk"),
        confirmed=Count("pk", filter=Q(status=EvaluationStatus.CONFIRMED)),
        draft=Count("pk", filter=Q(status=EvaluationStatus.DRAFT)),
        **{
            f"rating_{diem_sao}": Count("pk", filter=Q(status=EvaluationStatus.CONFIRMED, overall_rating=diem_sao))
            for diem_sao in OverallRating.values
        },
    )
    ds_ghi_nhan = grouped(MemberRecognition.objects.filter(status=RecognitionStatus.VERIFIED))

    def count(data, dept_id, key="total"):
        return data.get(dept_id, {}).get(key, 0)

    ds_tom_tat = []
    for phong_ban in departments:
        pk = phong_ban.pk
        so_viec = {khoa: count(ds_viec, pk, khoa) for khoa in ("total", "approved", "open", "overdue")}
        so_viec["rate"] = round(so_viec["approved"] / so_viec["total"] * 100, 1) if so_viec["total"] else 0.0
        tong_diem_danh = count(luot_diem_danh, pk)
        luot_co_mat = count(luot_diem_danh, pk, "present")
        ds_tom_tat.append({
            "department": phong_ban,
            "active_members_count": count(ds_thanh_vien, pk),
            "tasks": so_viec,
            "events": {
                "total": count(ds_su_kien, pk),
                "total_attendances": tong_diem_danh,
                "present_attendances": luot_co_mat,
                "attendance_rate": round(luot_co_mat / tong_diem_danh * 100, 1) if tong_diem_danh else 0.0,
            },
            "training": {
                "courses_count": count(ds_khoa_hoc, pk),
                "training_completions": count(luot_hoan_thanh, pk),
                "practices_count": count(ds_buoi_tap, pk),
                "practices_attended": count(buoi_tap_da_du, pk),
            },
            "proposals": {"total": count(ds_de_xuat, pk), "approved": count(ds_de_xuat, pk, "approved")},
            "documents_count": count(ds_van_ban, pk),
            "evaluations": {
                "cycle": dot_moi_nhat,
                "total": count(ds_danh_gia, pk),
                "confirmed": count(ds_danh_gia, pk, "confirmed"),
                "draft": count(ds_danh_gia, pk, "draft"),
                "distribution": {diem_sao: count(ds_danh_gia, pk, f"rating_{diem_sao}") for diem_sao in OverallRating.values},
            },
            "recognitions_count": count(ds_ghi_nhan, pk),
        })
    return ds_tom_tat


def build_executive_analytics(actor: User) -> dict[str, Any]:
    """Tổng quan phân tích toàn CLB dành cho Ban Chủ nhiệm và Cố vấn (`INV-04`)."""
    if not can_view_club_analytics(actor):
        raise PermissionDenied("Bạn không có quyền xem phân tích cấp toàn CLB.")

    la_co_van = _is_pure_advisor(actor)
    ds_phong_ban = list(Department.objects.filter(is_active=True))

    tom_tat_cac_ban = _build_department_summaries(ds_phong_ban)

    # Nhân sự CLB
    thanh_vien_clb_hieu_luc = ClubMembership.objects.filter(
        status=ClubMembershipStatus.ACTIVE
    ).count()
    thanh_vien_clb_tam_dinh_chi = ClubMembership.objects.filter(
        status=ClubMembershipStatus.SUSPENDED
    ).count()
    so_ky_nang_da_xac_nhan = UserSkill.objects.filter(verification_status="VERIFIED").count()

    # Kỷ luật
    ky_luat_bi_gan_co = DisciplineCase.objects.filter(
        status__in=[DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW]
    ).count()

    # Mạng xã hội & Tương tác
    tong_bai_dang = SocialPost.objects.filter(is_deleted=False).count()

    # Tài chính CLB (chỉ đọc)
    from finance.services import compute_club_fund_summary

    tom_tat_quy = compute_club_fund_summary()

    # Phần vinh danh
    ghi_nhan_cap_clb = list(
        MemberRecognition.objects.select_related("recipient", "department", "cycle")
        .filter(status=RecognitionStatus.VERIFIED)
        .order_by("-verified_at")[:10]
    )

    return {
        "is_advisor": la_co_van,
        "departments": ds_phong_ban,
        "dept_summaries": tom_tat_cac_ban,
        "club_kpis": {
            "active_members": thanh_vien_clb_hieu_luc,
            "suspended_members": thanh_vien_clb_tam_dinh_chi,
            "verified_skills": so_ky_nang_da_xac_nhan,
            "flagged_discipline": ky_luat_bi_gan_co,
            "total_posts": tong_bai_dang,
            "net_fund_balance": tom_tat_quy["net_club_balance"],
            "fund_confirmed_income": tom_tat_quy["confirmed_income"],
            "fund_confirmed_expense": tom_tat_quy["confirmed_expense"],
            "fund_pending_count": tom_tat_quy["pending_count"],
        },
        "recent_recognitions": [
            {
                "id": r.id,
                "title": r.title,
                "recipient_name": (
                    redact_pii_for_advisor(r.recipient.public_name)
                    if la_co_van
                    else r.recipient.public_name
                ),
                "scope": r.get_scope_display(),
                "department_name": r.department.name if r.department else "Toàn CLB",
                "is_public": r.is_public,
                "verified_at": r.verified_at,
            }
            for r in ghi_nhan_cap_clb
        ],
    }


def export_analytics_csv(actor: User) -> str:
    """Xuất báo cáo phân tích vận hành ra định dạng CSV an toàn (`SEC-02` + `PA-07`)."""
    if not (
        can_view_club_analytics(actor)
        or PermissionEngine.authorize(actor, "club.report.export")
    ):
        raise PermissionDenied("Bạn không có quyền xuất báo cáo tổng hợp.")

    la_co_van = _is_pure_advisor(actor)
    du_lieu = build_executive_analytics(actor)

    bo_dem_tam = io.StringIO()
    bo_dem_tam.write("\ufeff")
    bo_ghi = csv.writer(bo_dem_tam)

    # 1. Chỉ số cấp CLB
    bo_ghi.writerow(["BÁO CÁO PHÂN TÍCH VẬN HÀNH & ĐÁNH GIÁ CLB KMG"])
    bo_ghi.writerow([f"Thời điểm xuất: {timezone.localtime().strftime('%d/%m/%Y %H:%M')}"])
    if la_co_van:
        bo_ghi.writerow(["Chế độ xuất: Giám sát Độc lập (INV-04 / PA-07 che PII)"])
    bo_ghi.writerow([])

    bo_ghi.writerow(["CHỈ SỐ TOÀN CLB"])
    bo_ghi.writerow(["Thành viên chính thức (ACTIVE)", du_lieu["club_kpis"]["active_members"]])
    bo_ghi.writerow(["Thành viên tạm khoá (SUSPENDED)", du_lieu["club_kpis"]["suspended_members"]])
    bo_ghi.writerow(["Kỹ năng chuyên môn đã xác minh", du_lieu["club_kpis"]["verified_skills"]])
    bo_ghi.writerow(["Hồ sơ chuyên cần/kỷ luật đang mở", du_lieu["club_kpis"]["flagged_discipline"]])
    bo_ghi.writerow(["Số dư quỹ CLB đã ghi sổ (VND)", du_lieu["club_kpis"]["net_fund_balance"]])
    bo_ghi.writerow(["Tổng thu đã ghi sổ (VND)", du_lieu["club_kpis"]["fund_confirmed_income"]])
    bo_ghi.writerow(["Tổng chi đã ghi sổ (VND)", du_lieu["club_kpis"]["fund_confirmed_expense"]])
    bo_ghi.writerow(["Phiếu quỹ chờ duyệt", du_lieu["club_kpis"]["fund_pending_count"]])
    bo_ghi.writerow([])

    # 2. Chi tiết theo từng Ban
    bo_ghi.writerow(
        [
            "Ban",
            "Nhân sự ACTIVE",
            "Nhiệm vụ (Hoàn thành / Tổng)",
            "Tỉ lệ xong việc (%)",
            "Nhiệm vụ quá hạn",
            "Tỉ lệ có mặt sự kiện (%)",
            "Buổi tập đã tham gia",
            "Khoá đào tạo hoàn thành",
            "Đề xuất (Đã duyệt / Tổng)",
            "Tài liệu mật Ban",
            "Phiếu đánh giá kỳ này (Đã chốt / Tổng)",
            "Số lượt vinh danh",
        ]
    )
    for ds in du_lieu["dept_summaries"]:
        ban = ds["department"]
        t = ds["tasks"]
        ev = ds["events"]
        tr = ds["training"]
        p = ds["proposals"]
        cac_danh_gia = ds["evaluations"]
        bo_ghi.writerow(
            safe_csv_row(
                [
                    ban.name,
                    ds["active_members_count"],
                    f"{t['approved']}/{t['total']}",
                    t["rate"],
                    t["overdue"],
                    ev["attendance_rate"],
                    tr["practices_attended"],
                    tr["training_completions"],
                    f"{p['approved']}/{p['total']}",
                    ds["documents_count"],
                    f"{cac_danh_gia['confirmed']}/{cac_danh_gia['total']}",
                    ds["recognitions_count"],
                ]
            )
        )

    return bo_dem_tam.getvalue()
