"""Tầng SERVICE cho tuyển thành viên: nộp đơn, rút đơn, duyệt đơn."""
from django.conf import settings
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog
from notifications.models import NotificationKind
from notifications.services import notify_on_commit

from .models import SECOND_CHOICE, Application, ApplicationStatus, RecruitmentRound


KMA_ONLY_REASON = ("Tuyển thành viên dành cho sinh viên Học viện Kỹ thuật Mật mã. "
                   "Nếu bạn là sinh viên Học viện, hãy cập nhật đối tượng và MSSV "
                   "trong Hồ sơ.")


class RecruitmentError(Exception):
    """Lỗi nghiệp vụ, view hiện thông điệp này cho người dùng."""


def reviewer_departments(user):
    """Ban mà user duyệt được đơn: người phụ trách nhân sự -> None (= tất cả)."""
    from organizing.models import Department
    if user.manages_recruitment:
        return None
    return Department.objects.filter(lead=user)


def can_review(user) -> bool:
    if not user.is_authenticated:
        return False
    ds_ban = reviewer_departments(user)
    return ds_ban is None or ds_ban.exists()


def applications_for_reviewer(user):
    qs = Application.objects.select_related("user", "department", "round", "reviewer")
    ds_ban = reviewer_departments(user)
    if ds_ban is not None:
        qs = qs.filter(department__in=ds_ban)
    return qs


def eligibility(user, rnd: RecruitmentRound | None) -> str:
    """Trả về "" nếu được nộp đơn, ngược lại là lý do không được."""
    if rnd is None or not rnd.is_open:
        return "Hiện CLB chưa mở đợt tuyển thành viên."
    if not user.is_authenticated:
        return "Bạn cần tạo tài khoản và đăng nhập để nộp đơn."
    if user.club_status == "SUSPENDED":
        return "Bạn đang bảo lưu hoặc bị đình chỉ. Hãy liên hệ Ban Chủ nhiệm."
    if getattr(user.club_membership_record, "standing", "") == "EXPELLED":
        return "Bạn đã bị khai trừ khỏi CLB. Hãy liên hệ Ban Chủ nhiệm nếu muốn được xem xét lại."
    if user.is_club_member:
        return "Bạn đã là thành viên CLB rồi."
    if settings.RECRUIT_KMA_ONLY and not (user.is_kma_student and user.mssv):
        return KMA_ONLY_REASON
    if Application.objects.filter(round=rnd, user=user).exists():
        return "Bạn đã nộp đơn trong đợt này."
    return ""


@transaction.atomic
def submit_application(user, rnd: RecruitmentRound, app: Application) -> Application:
    """Nộp đơn vào đợt tuyển đang mở; Ban được chọn phải đang nhận đơn.
    Mỗi người một đơn mỗi đợt: ràng buộc nằm ở cơ sở dữ liệu nên bấm hai lần cùng lúc cũng không tạo hai đơn.
    """
    ly_do = eligibility(user, rnd)
    if ly_do:
        raise RecruitmentError(ly_do)
    if app.department_id and not rnd.open_departments().filter(pk=app.department_id).exists():
        raise RecruitmentError("Ban này không nhận đơn trong đợt tuyển hiện tại.")
    if app.second_department_id:
        if app.second_department_id == app.department_id:
            raise RecruitmentError("Nguyện vọng 2 phải khác nguyện vọng 1.")
        if not rnd.open_departments().filter(pk=app.second_department_id).exists():
            raise RecruitmentError("Ban nguyện vọng 2 không nhận đơn trong đợt tuyển hiện tại.")
    app.round, app.user = rnd, user
    try:
        with transaction.atomic():
            app.save()
    except IntegrityError:
        raise RecruitmentError("Bạn đã nộp đơn trong đợt này.")
    AuditLog.write(user, "Nộp đơn ứng tuyển", rnd.name,
                   app.department.name if app.department_id else "")
    return app


@transaction.atomic
def withdraw_application(user, app: Application):
    app = Application.objects.select_for_update().get(pk=app.pk)
    if app.user_id != user.pk or not app.is_active:
        raise RecruitmentError("Không rút được đơn này.")
    app.status = ApplicationStatus.WITHDRAWN
    app.save(update_fields=["status"])


@transaction.atomic
def review_application(actor, app: Application, new_status: str,
                       note: str = "", interview_at=None, departments=None,
                       special_reason: str = "") -> Application:
    """
    Duyệt đơn. Khoá dòng để 2 người duyệt cùng lúc không đè nhau.

    ĐÃ NHẬN: Khách -> Thành viên (không hạ vai trò của ai đang cao hơn) và
    được thêm vào Ban đã chọn. Mọi bước đều báo cho ứng viên (thông báo + email).
    `departments`: các Ban nhận ứng viên, chọn trong nguyện vọng; để trống là Ban đang xét.
    `special_reason`: lý do nhận khi chưa có phiếu chấm, chỉ lưu nhật ký, không gửi ứng viên.
    """
    app = (Application.objects.select_for_update()
           .select_related("user", "round").get(pk=app.pk))
    if not app.can_be_reviewed_by(actor):
        raise RecruitmentError("Bạn không có quyền duyệt đơn này.")
    if new_status not in [s for s, _ in app.next_statuses()]:
        raise RecruitmentError("Không chuyển được sang trạng thái này.")
    if new_status == SECOND_CHOICE:
        return _move_to_second_choice(actor, app, note)
    if new_status == ApplicationStatus.INTERVIEW and not interview_at:
        raise RecruitmentError("Hãy chọn lịch casting / phỏng vấn.")
    if new_status == ApplicationStatus.NEED_INFO and not (note or "").strip():
        raise RecruitmentError("Hãy ghi rõ ứng viên cần bổ sung gì.")
    if (new_status == ApplicationStatus.ACCEPTED and app.interview_at and not app.current_scores.exists()
            and not (special_reason or "").strip()):
        raise RecruitmentError("Đơn đã hẹn casting nhưng chưa có phiếu chấm. Hãy chấm điểm hoặc ghi lý do đặc cách.")
    dang_gia_nhap = list(departments or ([app.department] if app.department_id else []))
    if any(d not in app.choices_made for d in dang_gia_nhap):
        raise RecruitmentError("Chỉ nhận vào Ban mà ứng viên đã đăng ký.")
    if not actor.manages_recruitment and any(d.lead_id != actor.pk for d in dang_gia_nhap):
        raise RecruitmentError("Trưởng ban chỉ nhận ứng viên vào Ban mình.")

    app.status = new_status
    app.review_note = (note or "")[:255]
    if interview_at:
        app.interview_at = interview_at
    app.reviewer = actor
    app.reviewed_at = timezone.now()
    app.save()

    nguoi_dung = app.user
    ten_ban = app.department.name if app.department_id else "CLB"
    if new_status == ApplicationStatus.ACCEPTED:
        from organization.services import GovernanceError, activate_membership
        from organization.sync import canonical_department_for

        chinh_thuc = [c for c in (canonical_department_for(d) for d in dang_gia_nhap) if c]
        try:
            activate_membership(actor, nguoi_dung, chinh_thuc, note=f"Nhận từ đợt tuyển {app.round.name}")
        except GovernanceError as exc:
            raise RecruitmentError(str(exc)) from exc
        for phong_ban in dang_gia_nhap:
            phong_ban.members.add(nguoi_dung)
        ten_ban = ", ".join(d.name for d in dang_gia_nhap) or ten_ban
        tieu_de = f"Chúc mừng! Bạn đã là thành viên {ten_ban}"
        tin_nhan = (f"Đơn ứng tuyển đợt \"{app.round.name}\" đã được nhận. "
                    f"Chào mừng bạn đến với {ten_ban}!")
    elif new_status == ApplicationStatus.INTERVIEW:
        khi_nao = timezone.localtime(app.interview_at).strftime("%H:%M %d/%m/%Y")
        tieu_de = f"Lịch casting / phỏng vấn {ten_ban}"
        tin_nhan = f"Bạn có lịch casting / phỏng vấn lúc {khi_nao}."
    elif new_status == ApplicationStatus.NEED_INFO:
        tieu_de = "Hồ sơ ứng tuyển cần bổ sung"
        tin_nhan = f"Hãy mở Đơn đăng ký để bổ sung hồ sơ gửi {ten_ban}."
    elif new_status == ApplicationStatus.RESERVE:
        tieu_de = "Kết quả casting: dự bị"
        tin_nhan = f"Bạn đang ở danh sách dự bị của {ten_ban}. CLB sẽ báo nếu có chỗ."
    else:
        tieu_de = "Kết quả ứng tuyển"
        tin_nhan = (f"Cảm ơn bạn đã ứng tuyển {ten_ban}. Đợt này bạn chưa phù hợp, "
                    f"hẹn gặp lại ở đợt tuyển sau nhé!")
    if app.review_note:
        tin_nhan = f"{tin_nhan} Lời nhắn: {app.review_note}"

    AuditLog.write(actor, f"Duyệt đơn: {app.get_status_display()}",
                   nguoi_dung.full_name or nguoi_dung.username,
                   f"{ten_ban}. Đặc cách: {special_reason.strip()}"[:255] if special_reason.strip() else ten_ban)
    url = reverse("recruitment:my_application")
    chi_tiet = [("Đợt tuyển", app.round.name), ("Ban", ten_ban),
                ("Trạng thái", app.get_status_display())]
    if new_status == ApplicationStatus.INTERVIEW:
        chi_tiet.append(("Lịch", timezone.localtime(app.interview_at)
                         .strftime("%H:%M %d/%m/%Y")))
    notify_on_commit(nguoi_dung, NotificationKind.APPLICATION, tieu_de, tin_nhan, url=url,
                     email_template="notice",
                     context={"title": tieu_de, "message": tin_nhan, "details": chi_tiet,
                              "note": app.review_note,
                              "cta_url": url, "cta_label": "Xem đơn của tôi"})
    return app


def _move_to_second_choice(actor, app: Application, note: str) -> Application:
    """Ban nguyện vọng 1 không nhận: đơn sang hàng chờ của Ban nguyện vọng 2, casting lại từ đầu."""
    lan_truoc, app.department, app.second_department = app.department, app.second_department, None
    app.status, app.interview_at, app.casting_absences = ApplicationStatus.PENDING, None, 0
    app.review_note = (note or "")[:255]
    app.reviewer, app.reviewed_at = actor, timezone.now()
    app.save()
    truoc = lan_truoc.name if lan_truoc else "CLB"
    AuditLog.write(actor, "Chuyển đơn sang nguyện vọng 2", app.user.public_name, f"{truoc} sang {app.department.name}")
    tieu_de = f"Đơn của bạn chuyển sang {app.department.name}"
    tin_nhan = f"{truoc} đã chuyển đơn sang nguyện vọng 2 của bạn. {app.department.name} sẽ xem và báo kết quả."
    if app.review_note:
        tin_nhan = f"{tin_nhan} Lời nhắn: {app.review_note}"
    url = reverse("recruitment:my_application")
    notify_on_commit(app.user, NotificationKind.APPLICATION, tieu_de, tin_nhan, url=url, email_template="notice",
                     context={"title": tieu_de, "message": tin_nhan, "details": [("Đợt tuyển", app.round.name)],
                              "note": app.review_note, "cta_url": url, "cta_label": "Xem đơn của tôi"})
    return app


@transaction.atomic
def supplement_application(user, app: Application, data: dict) -> Application:
    """Ứng viên bổ sung hồ sơ theo yêu cầu; đơn quay lại hàng chờ duyệt."""
    app = Application.objects.select_for_update().get(pk=app.pk)
    if app.user_id != user.pk or app.status != ApplicationStatus.NEED_INFO:
        raise RecruitmentError("Đơn này không ở bước bổ sung hồ sơ.")
    for truong_du_lieu in ("strengths", "portfolio_url", "motivation"):
        setattr(app, truong_du_lieu, data[truong_du_lieu])
    app.status = ApplicationStatus.PENDING
    app.save(update_fields=["strengths", "portfolio_url", "motivation", "status"])
    AuditLog.write(user, "Bổ sung hồ sơ ứng tuyển", app.round.name, "")
    return app


@transaction.atomic
def record_casting_absence(actor, app: Application) -> Application:
    """Ghi ứng viên vắng casting. Đơn vẫn mở để người duyệt đổi lịch hoặc kết luận."""
    app = Application.objects.select_for_update().select_related("user").get(pk=app.pk)
    if not app.can_be_reviewed_by(actor):
        raise RecruitmentError("Bạn không có quyền xử lý đơn này.")
    if app.status != ApplicationStatus.INTERVIEW or not app.interview_at or app.interview_at > timezone.now():
        raise RecruitmentError("Chỉ ghi vắng sau giờ casting đã hẹn.")
    app.casting_absences += 1
    app.save(update_fields=["casting_absences"])
    AuditLog.write(actor, "Ghi vắng casting", app.user.public_name, f"Lần {app.casting_absences}")
    return app
