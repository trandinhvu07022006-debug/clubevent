"""Chấm casting: mỗi giám khảo một phiếu theo bộ tiêu chí của Ban, hệ thống tính điểm có trọng số.

Điểm chỉ hỗ trợ người duyệt, không tự nhận hay loại ứng viên.
"""
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction

from accounts.models import AuditLog

from .models import Application, ApplicationStatus, CastingScore
from .services import RecruitmentError

# (mã, tên, trọng số %). Ghi đè bằng settings.CASTING_RUBRICS với cùng cấu trúc.
RUBRICS = {
    "SPECIALTY": (("performance", "Kỹ năng biểu diễn", 35), ("ear", "Cảm âm và nhịp", 20),
                  ("learning", "Khả năng tiếp thu", 20), ("teamwork", "Phối hợp nhóm", 15), ("attitude", "Thái độ", 10)),
    "MEDIA_EVENT": (("creative", "Sáng tạo", 25), ("craft", "Kỹ năng chuyên trách", 25), ("communication", "Giao tiếp", 20),
                    ("situation", "Xử lý tình huống", 20), ("attitude", "Thái độ", 10)),
    "TECHNICAL": (("knowledge", "Kiến thức kỹ thuật", 30), ("practice", "Thực hành", 30),
                  ("incident", "Xử lý sự cố", 20), ("teamwork", "Làm việc nhóm", 10), ("attitude", "Thái độ", 10)),
}
DEFAULT = "SPECIALTY"
MAX_MARK = 10
MIN_JUDGES = 2
WIDE_SPREAD = 20  # Chênh lệch điểm giữa hai giám khảo cần trao đổi lại, trên thang 100


def rubric_for(application) -> list[dict]:
    """Bộ tiêu chí của Ban. Phiếu đã chấm giữ bộ tiêu chí lúc chấm nên đổi cấu hình không làm lệch điểm cũ."""
    dau_tien = application.current_scores.order_by("pk").first()
    if dau_tien:
        return dau_tien.rubric
    ban_chuan = getattr(application.department, "canonical", None)
    ds_tieu_chi = getattr(settings, "CASTING_RUBRICS", None) or RUBRICS
    ds_dong_du_lieu = ds_tieu_chi.get(ban_chuan.code if ban_chuan else DEFAULT) or ds_tieu_chi[DEFAULT]
    if sum(trong_so for _, _, trong_so in ds_dong_du_lieu) != 100:
        raise RecruitmentError("Tổng trọng số tiêu chí casting phải bằng 100%.")
    return [{"key": khoa, "label": nhan, "weight": trong_so} for khoa, nhan, trong_so in ds_dong_du_lieu]


def can_score(user, application) -> bool:
    """Người duyệt đơn, cán bộ nhân sự hoặc người xác minh kỹ năng của Ban đó."""
    from organization.permissions import PermissionEngine

    if not user.is_authenticated or user.is_locked or application.user_id == user.pk:
        return False
    if application.can_be_reviewed_by(user):
        return True
    ban_chuan = getattr(application.department, "canonical", None)
    return ban_chuan is not None and any(PermissionEngine.authorize(user, ma, department=ban_chuan)
                                         for ma in ("dept.member.manage", "dept.skill.verify"))


def total(rubric, marks) -> float:
    return round(sum(marks[dong_du_lieu["key"]] * dong_du_lieu["weight"] for dong_du_lieu in rubric) / MAX_MARK, 1)


@transaction.atomic
def save_score(judge, application, marks: dict, comment: str = "") -> CastingScore:
    """Lưu phiếu chấm của một giám khảo; phải chấm đủ tiêu chí và điểm nằm trong khung.
    Mỗi giám khảo có một phiếu cho mỗi đơn, chấm lại thì cập nhật phiếu cũ.
    """
    application = Application.objects.select_for_update().select_related("department__canonical", "user").get(pk=application.pk)
    if not can_score(judge, application):
        raise PermissionDenied("Bạn không thuộc hội đồng casting của Ban này.")
    if application.status not in (ApplicationStatus.INTERVIEW, ApplicationStatus.RESERVE):
        raise RecruitmentError("Chỉ chấm điểm khi đơn đang ở bước casting hoặc dự bị.")
    tieu_chi, da_lam_sach = rubric_for(application), {}
    for dong_du_lieu in tieu_chi:
        try:
            gia_tri = float(marks.get(dong_du_lieu["key"], ""))
        except (TypeError, ValueError):
            raise RecruitmentError(f"Chưa chấm tiêu chí {dong_du_lieu['label']}.") from None
        if not 0 <= gia_tri <= MAX_MARK:
            raise RecruitmentError(f"Điểm {dong_du_lieu['label']} phải từ 0 đến {MAX_MARK}.")
        da_lam_sach[dong_du_lieu["key"]] = round(gia_tri, 1)
    diem, _ = CastingScore.objects.update_or_create(application=application, department=application.department, judge=judge, defaults={
        "rubric": tieu_chi, "marks": da_lam_sach, "total": total(tieu_chi, da_lam_sach), "comment": (comment or "").strip()[:500]})
    AuditLog.write(judge, "Chấm casting", application.user.public_name, f"{diem.total}/100")
    return diem


def summary(application) -> dict:
    """Điểm trung bình theo tiêu chí và các điều người duyệt cần để ý."""
    ds_diem = list(application.current_scores.select_related("judge"))
    if not ds_diem:
        return {"scores": [], "average": None, "criteria": [], "warnings": []}
    cac_tong = [float(s.total) for s in ds_diem]
    ds_canh_bao = []
    if len(ds_diem) < MIN_JUDGES:
        ds_canh_bao.append(f"Mới có {len(ds_diem)} phiếu chấm, nên có ít nhất {MIN_JUDGES}.")
    if max(cac_tong) - min(cac_tong) >= WIDE_SPREAD:
        ds_canh_bao.append(f"Các giám khảo chênh nhau {max(cac_tong) - min(cac_tong):.1f} điểm. Nên trao đổi lại trước khi quyết định.")
    return {
        "scores": ds_diem, "average": round(sum(cac_tong) / len(cac_tong), 1), "warnings": ds_canh_bao,
        "criteria": [{**dong_du_lieu, "average": round(sum(s.marks[dong_du_lieu["key"]] for s in ds_diem) / len(ds_diem), 1)}
                     for dong_du_lieu in ds_diem[0].rubric],
    }
