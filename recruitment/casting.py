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
    first = application.current_scores.order_by("pk").first()
    if first:
        return first.rubric
    canonical = getattr(application.department, "canonical", None)
    rubrics = getattr(settings, "CASTING_RUBRICS", None) or RUBRICS
    rows = rubrics.get(canonical.code if canonical else DEFAULT) or rubrics[DEFAULT]
    if sum(weight for _, _, weight in rows) != 100:
        raise RecruitmentError("Tổng trọng số tiêu chí casting phải bằng 100%.")
    return [{"key": key, "label": label, "weight": weight} for key, label, weight in rows]


def can_score(user, application) -> bool:
    """Người duyệt đơn, cán bộ nhân sự hoặc người xác minh kỹ năng của Ban đó."""
    from organization.permissions import PermissionEngine

    if not user.is_authenticated or user.is_locked or application.user_id == user.pk:
        return False
    if application.can_be_reviewed_by(user):
        return True
    canonical = getattr(application.department, "canonical", None)
    return canonical is not None and any(PermissionEngine.authorize(user, code, department=canonical)
                                         for code in ("dept.member.manage", "dept.skill.verify"))


def total(rubric, marks) -> float:
    return round(sum(marks[row["key"]] * row["weight"] for row in rubric) / MAX_MARK, 1)


@transaction.atomic
def save_score(judge, application, marks: dict, comment: str = "") -> CastingScore:
    application = Application.objects.select_for_update().select_related("department__canonical", "user").get(pk=application.pk)
    if not can_score(judge, application):
        raise PermissionDenied("Bạn không thuộc hội đồng casting của Ban này.")
    if application.status not in (ApplicationStatus.INTERVIEW, ApplicationStatus.RESERVE):
        raise RecruitmentError("Chỉ chấm điểm khi đơn đang ở bước casting hoặc dự bị.")
    rubric, clean = rubric_for(application), {}
    for row in rubric:
        try:
            value = float(marks.get(row["key"], ""))
        except (TypeError, ValueError):
            raise RecruitmentError(f"Chưa chấm tiêu chí {row['label']}.") from None
        if not 0 <= value <= MAX_MARK:
            raise RecruitmentError(f"Điểm {row['label']} phải từ 0 đến {MAX_MARK}.")
        clean[row["key"]] = round(value, 1)
    score, _ = CastingScore.objects.update_or_create(application=application, department=application.department, judge=judge, defaults={
        "rubric": rubric, "marks": clean, "total": total(rubric, clean), "comment": (comment or "").strip()[:500]})
    AuditLog.write(judge, "Chấm casting", application.user.public_name, f"{score.total}/100")
    return score


def summary(application) -> dict:
    """Điểm trung bình theo tiêu chí và các điều người duyệt cần để ý."""
    scores = list(application.current_scores.select_related("judge"))
    if not scores:
        return {"scores": [], "average": None, "criteria": [], "warnings": []}
    totals = [float(s.total) for s in scores]
    warnings = []
    if len(scores) < MIN_JUDGES:
        warnings.append(f"Mới có {len(scores)} phiếu chấm, nên có ít nhất {MIN_JUDGES}.")
    if max(totals) - min(totals) >= WIDE_SPREAD:
        warnings.append(f"Các giám khảo chênh nhau {max(totals) - min(totals):.1f} điểm. Nên trao đổi lại trước khi quyết định.")
    return {
        "scores": scores, "average": round(sum(totals) / len(totals), 1), "warnings": warnings,
        "criteria": [{**row, "average": round(sum(s.marks[row["key"]] for s in scores) / len(scores), 1)}
                     for row in scores[0].rubric],
    }
