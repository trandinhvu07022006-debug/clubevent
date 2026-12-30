"""Trung tâm phê duyệt: gom việc đang chờ một người quyết định.

Trang này chỉ đọc và dẫn tới phân hệ gốc. Quyết định vẫn do service của từng phân hệ thực hiện
nên không có trạng thái duyệt thứ hai để lệch. Mỗi hàng chờ lọc đúng điều kiện mà service đó
kiểm tra, kể cả quy tắc không tự duyệt việc của mình.
"""
from dataclasses import dataclass, field
from datetime import timedelta

from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from events.templatetags.ui import vnd

from organization.models import Department
from organization.permissions import PermissionEngine

MAX_ROWS = 10


@dataclass(frozen=True)
class Row:
    title: str
    meta: str
    url: str
    since: object = None


@dataclass
class Queue:
    key: str
    label: str
    url: str
    count: int = 0
    rows: list[Row] = field(default_factory=list)

    @property
    def more(self) -> int:
        return self.count - len(self.rows)


class _Reviewer:
    def __init__(self, user, preloaded=None):
        self.user = user
        self.preloaded = preloaded or PermissionEngine.preload_actor_permissions(user)
        self.departments = list(Department.objects.filter(is_active=True))

    def can(self, code, department=None) -> bool:
        return PermissionEngine.authorize(self.user, code, department=department, _preloaded=self.preloaded)

    def where(self, *codes) -> list[Department]:
        return [d for d in self.departments if any(self.can(ma, d) for ma in codes)]


def _queue(key, label, url, rows, make) -> Queue:
    """`rows` là queryset hoặc list đã lọc đúng quyền."""
    so_luong = len(rows) if isinstance(rows, list) else rows.count()
    return Queue(key, label, url, so_luong, [make(dong_du_lieu) for dong_du_lieu in rows[:MAX_ROWS]] if so_luong else [])


def _applications(r):
    """Đơn gia nhập và đơn casting đang chờ người này xử lý."""
    from organization.models import ApplicationStatus as JoinStatus, MembershipApplication
    from recruitment.models import Application, ApplicationStatus
    from recruitment.services import applications_for_reviewer, can_review

    if r.user.is_staff_btc and can_review(r.user):
        ds_dong_du_lieu = applications_for_reviewer(r.user).filter(
            status__in=(ApplicationStatus.PENDING, ApplicationStatus.INTERVIEW, ApplicationStatus.RESERVE)).order_by("created_at")
        yield _queue("applications", "Đơn ứng tuyển", reverse("recruitment:review_list"), ds_dong_du_lieu, lambda a: Row(
            a.user.public_name, f"{a.department.name if a.department else 'Chưa chọn Ban'}, {a.get_status_display()}",
            reverse("recruitment:review_detail", args=[a.pk]), a.created_at))
    elif ds_phong_ban := r.where("dept.member.manage", "dept.skill.verify"):
        ds_dong_du_lieu = (Application.objects.filter(status=ApplicationStatus.INTERVIEW, department__canonical__in=ds_phong_ban)
                           .exclude(user=r.user).exclude(scores__judge=r.user, scores__department=F("department"))
                           .select_related("user", "department").order_by("interview_at"))
        yield _queue("casting", "Casting cần chấm", reverse("operations:approvals"), ds_dong_du_lieu, lambda a: Row(
            a.user.public_name, a.department.name, reverse("recruitment:review_detail", args=[a.pk]), a.created_at))
    ds_gia_nhap = MembershipApplication.objects.select_related("user", "primary_department").order_by("created_at")
    if r.can("club.member.approve"):
        ds_dong_du_lieu = ds_gia_nhap.filter(status__in=(JoinStatus.SUBMITTED, JoinStatus.DEPT_SCREENED))
        yield _queue("memberships", "Đơn gia nhập CLB", reverse("organization:governance_center"), ds_dong_du_lieu, lambda a: Row(
            a.user.public_name, f"{a.primary_department.name}, {a.get_status_display()}",
            reverse("organization:governance_center"), a.created_at))
    elif ds_phong_ban := r.where("dept.member.manage"):
        ds_dong_du_lieu = ds_gia_nhap.filter(status=JoinStatus.SUBMITTED, primary_department__in=ds_phong_ban)
        yield _queue("memberships", "Đơn gia nhập chờ Ban sơ duyệt", reverse("organization:workspace_home"), ds_dong_du_lieu,
                     lambda a: Row(a.user.public_name, a.primary_department.name,
                                   reverse("organization:department_detail", args=[a.primary_department.slug]), a.created_at))


def _transfers(r):
    from organization.transfers import waiting_for

    ds_dong_du_lieu = waiting_for(r.user, _preloaded=r.preloaded)
    if ds_dong_du_lieu or r.can("club.member.transfer_dept") or r.where("dept.member.manage"):
        url = reverse("organization:transfer_requests")
        yield _queue("transfers", "Chuyển Ban", url, ds_dong_du_lieu, lambda t: Row(
            t.member.public_name, f"{t.from_department.name} sang {t.to_department.name}, {t.get_status_display()}",
            url, t.created_at))


def _terms(r):
    """Nhiệm kỳ sắp hết trong 30 ngày mà người này có quyền bổ nhiệm lại."""
    from organization.models import Appointment
    from organization.services import appointing_permission

    if not (r.can("club.officer.appoint_head") or r.can("server.leadership.manage")):
        return
    bay_gio = timezone.now()
    ds_dong_du_lieu = [a for a in Appointment.objects.select_related("user", "position", "department").filter(
        is_active=True, ended_at__isnull=True, ends_at__gte=bay_gio, ends_at__lte=bay_gio + timedelta(days=30)).order_by("ends_at")
        if r.can(appointing_permission(a.position.code)) and a.user_id != r.user.pk]
    url = reverse("organization:governance_center")
    yield _queue("terms", "Nhiệm kỳ hết trong 30 ngày", url, ds_dong_du_lieu, lambda a: Row(
        a.user.public_name, f"{a.position.name}{', ' + a.department.name if a.department else ''}, "
        f"hết hạn {timezone.localtime(a.ends_at):%d/%m/%Y}", url))


def _proposals(r):
    """Đề xuất của Ban đang chờ người này xem xét."""
    from programs.models import DepartmentProposal, ProposalStatus

    clb = r.can("club.event.approve") or r.can("club.dept.supervise_ops")
    ds_phong_ban = r.where("dept.proposal.submit_to_bcn")
    if not clb and not ds_phong_ban:
        return
    pham_vi = Q(status=ProposalStatus.SUBMITTED, department__in=ds_phong_ban)
    if clb:
        pham_vi |= Q(status__in=(ProposalStatus.SUBMITTED, ProposalStatus.UNDER_REVIEW))
    ds_dong_du_lieu = DepartmentProposal.objects.filter(pham_vi).exclude(proposer=r.user).select_related(
        "department", "proposer").order_by("submitted_at")
    yield _queue("proposals", "Đề xuất", reverse("programs:proposal_hub"), ds_dong_du_lieu, lambda p: Row(
        p.title, f"{p.department.name}, {p.proposer.public_name}, {p.get_status_display()}",
        reverse("programs:proposal_detail", args=[p.pk]), p.submitted_at))


def _events(r):
    """Sự kiện chờ duyệt và đơn xin vắng chờ trả lời."""
    from .models import ClubEventApprovalStatus, ClubEventProfile, ClubEventScope, EventAttendance, RsvpStatus

    clb, dang_quan_ly = r.can("club.event.approve"), r.where("dept.event.manage_internal")
    url = reverse("operations:event_hub")
    if clb or dang_quan_ly:
        ds_dong_du_lieu = ClubEventProfile.objects.filter(approval_status__in=(
            ClubEventApprovalStatus.SUBMITTED, ClubEventApprovalStatus.UNDER_REVIEW,
            ClubEventApprovalStatus.APPROVED)).select_related("event", "lead_department").order_by("event__starts_at")
        if not clb:
            ds_dong_du_lieu = ds_dong_du_lieu.filter(event_scope=ClubEventScope.DEPT_INTERNAL, lead_department__in=dang_quan_ly)
        yield _queue("events", "Sự kiện chờ duyệt hoặc ban hành", url, ds_dong_du_lieu, lambda e: Row(
            e.event.name, f"{e.lead_department.name}, {e.get_approval_status_display()}",
            reverse("operations:event_detail", args=[e.pk])))
    if clb or dang_quan_ly or r.can("club.event.configure_rsvp"):
        ds_dong_du_lieu = EventAttendance.objects.filter(rsvp_status=RsvpStatus.DECLINED_PENDING).exclude(
            user=r.user).select_related("user", "club_event__event").order_by("club_event__event__starts_at")
        if not (clb or r.can("club.event.configure_rsvp")):
            ds_dong_du_lieu = ds_dong_du_lieu.filter(club_event__lead_department__in=dang_quan_ly)
        yield _queue("absences", "Xin vắng sự kiện", url, ds_dong_du_lieu, lambda a: Row(
            a.user.public_name, a.club_event.event.name, reverse("operations:event_detail", args=[a.club_event_id])))


def _tasks(r):
    """Bài nộp chờ nghiệm thu và đơn xin gia hạn công việc."""
    from .models import ClubTask, ExtensionStatus, TaskExtensionRequest, TaskWorkflowStatus

    ds_phong_ban = r.departments if r.can("club.dept.supervise_ops") else r.where("dept.task.approve")
    if not ds_phong_ban:
        return
    cua_toi = ClubTask.objects.filter(assignees__user=r.user, assignees__is_active=True).values("pk")
    url = reverse("operations:task_list")
    ds_dong_du_lieu = ClubTask.objects.filter(department__in=ds_phong_ban, workflow_status__in=(
        TaskWorkflowStatus.SUBMITTED, TaskWorkflowStatus.UNDER_REVIEW)).exclude(pk__in=cua_toi).select_related(
        "department").order_by("deadline")
    yield _queue("submissions", "Bài nộp chờ nghiệm thu", url, ds_dong_du_lieu, lambda t: Row(
        t.title, f"{t.department.name}, hạn {timezone.localtime(t.deadline):%H:%M %d/%m}",
        reverse("operations:task_detail", args=[t.pk])))
    ds_dong_du_lieu = TaskExtensionRequest.objects.filter(task__department__in=ds_phong_ban, status=ExtensionStatus.PENDING).exclude(
        Q(task__in=cua_toi) | Q(requested_by=r.user)).select_related("task", "requested_by").order_by("created_at")
    yield _queue("extensions", "Xin gia hạn công việc", url, ds_dong_du_lieu, lambda e: Row(
        e.task.title, f"{e.requested_by.public_name} xin tới {timezone.localtime(e.requested_deadline):%H:%M %d/%m}",
        reverse("operations:task_detail", args=[e.task_id]), e.created_at))


def _money(r):
    """Việc về tiền đang chờ: phiếu quỹ (trừ phiếu do chính mình lập), đơn vé chờ xác nhận thanh toán, hoàn tiền."""
    from events.access import events_for_duty
    from events.models import EventDuty
    from finance.models import FinancialTransaction, TransactionStatus
    from registrations.models import RefundStatus, Ticket, TicketStatus
    from registrations.payments import refund_actions, refunds_for

    if r.can("club.finance.approve_transaction"):
        ds_dong_du_lieu = FinancialTransaction.objects.filter(status=TransactionStatus.PENDING_APPROVAL).exclude(
            created_by=r.user).select_related("created_by").order_by("created_at")
        yield _queue("finance", "Phiếu quỹ", reverse("finance:hub"), ds_dong_du_lieu, lambda t: Row(
            t.title, f"{t.tx_code}, {vnd(t.amount)}đ, {t.created_by.public_name if t.created_by else ''}",
            reverse("finance:transaction_detail", args=[t.pk]), t.created_at))
    ds_su_kien = events_for_duty(r.user, EventDuty.PAYMENT)
    ve_cho_thu_tien = list(Ticket.objects.filter(status=TicketStatus.PENDING, event__in=ds_su_kien).order_by(
        "event__name").values_list("event__name", "booking_ref").distinct())
    if ve_cho_thu_tien:
        url = reverse("registrations:payment_list")
        ds_ten = {}
        for ten, _ in ve_cho_thu_tien:
            ds_ten[ten] = ds_ten.get(ten, 0) + 1
        yield Queue("payments", "Đơn vé chờ xác nhận thanh toán", url, len(ve_cho_thu_tien),
                    [Row(ten, f"{n} đơn", url) for ten, n in list(ds_ten.items())[:MAX_ROWS]])
    ds_hoan_tien = [f for f in refunds_for(r.user).exclude(status__in=(RefundStatus.DONE, RefundStatus.REJECTED))[:200]
                    if refund_actions(r.user, f)]
    if ds_hoan_tien:
        url = reverse("registrations:refund_list")
        yield _queue("refunds", "Hoàn tiền vé", url, ds_hoan_tien, lambda f: Row(
            f.user.public_name, f"{f.event.name if f.event else 'Vé'}, {f.get_status_display()}", url, f.created_at))


def _contacts(r):
    from public_portal.models import ContactStatus, ContactSubmission
    from public_portal.services import can_answer

    if can_answer(r.user, r.preloaded):
        url = reverse("public_portal:inbox")
        ds_dong_du_lieu = ContactSubmission.objects.exclude(status=ContactStatus.RESOLVED).order_by("created_at")
        yield _queue("contacts", "Tin liên hệ từ khách", url, ds_dong_du_lieu, lambda m: Row(
            m.full_name, m.get_topic_display(), url, m.created_at))


def _people(r):
    """Việc về con người: chuyên cần, khiếu nại, xác minh kỹ năng, phiếu đánh giá và đề cử vinh danh."""
    from evaluations.models import EvaluationStatus, MemberEvaluation, MemberRecognition, RecognitionScope, RecognitionStatus
    from organization.models import SkillVerificationStatus, UserSkill

    from .models import Appeal, AppealStatus, AppealTargetType, DisciplineCase, DisciplineStatus

    url = reverse("operations:discipline_center")
    co_xu_ly_vu_viec = r.can("club.member.suspend_temporary")
    if co_xu_ly_vu_viec:
        ds_dong_du_lieu = DisciplineCase.objects.filter(status__in=(DisciplineStatus.FLAGGED, DisciplineStatus.UNDER_REVIEW)).exclude(
            target_user=r.user).select_related("target_user").order_by("created_at")
        yield _queue("discipline", "Hồ sơ chuyên cần và kỷ luật", url, ds_dong_du_lieu, lambda c: Row(
            c.target_user.public_name, c.get_status_display(), url, c.created_at))
    if co_xu_ly_vu_viec or r.can("club.dept.supervise_ops"):
        ds_dong_du_lieu = Appeal.objects.filter(status__in=(AppealStatus.SUBMITTED, AppealStatus.UNDER_REVIEW)).exclude(
            appellant=r.user).select_related("appellant").order_by("created_at")
        if not r.user.is_server_admin:
            ds_dong_du_lieu = ds_dong_du_lieu.exclude(original_actor=r.user)
        if not co_xu_ly_vu_viec:
            ds_dong_du_lieu = ds_dong_du_lieu.filter(target_type=AppealTargetType.TASK_REVIEW)
        yield _queue("appeals", "Giải trình và khiếu nại", url, ds_dong_du_lieu, lambda a: Row(
            a.appellant.public_name, a.get_target_type_display(), url, a.created_at))
    if ds_phong_ban := r.where("dept.skill.verify"):
        ds_dong_du_lieu = UserSkill.objects.filter(
            verification_status=SkillVerificationStatus.SELF_DECLARED,
            user__department_memberships__department__in=ds_phong_ban,
            user__department_memberships__status="ACTIVE").exclude(user=r.user).select_related("user", "skill").distinct()
        ds_duong_dan_ngan = {d.pk: d.slug for d in ds_phong_ban}

        def skill_row(item):
            trang_nha = next((m.department_id for m in item.user.department_memberships.all()
                              if m.status == "ACTIVE" and m.department_id in ds_duong_dan_ngan), ds_phong_ban[0].pk)
            return Row(item.user.public_name, f"{item.skill.name}, {item.get_proficiency_display()}",
                       reverse("organization:department_detail", args=[ds_duong_dan_ngan[trang_nha]]) + "?tab=specialty")

        yield _queue("skills", "Kỹ năng chờ xác minh", reverse("organization:workspace_home"),
                     ds_dong_du_lieu.prefetch_related("user__department_memberships"), skill_row)
    clb = r.can("club.evaluation.finalize")
    ds_phong_ban = r.where("dept.evaluation.finalize")
    if clb or ds_phong_ban:
        hub = reverse("evaluations:hub")
        ds_dong_du_lieu = MemberEvaluation.objects.filter(status=EvaluationStatus.DRAFT).exclude(member=r.user).select_related(
            "member", "department", "cycle").order_by("pk")
        ds_huy_chuong = MemberRecognition.objects.filter(status=RecognitionStatus.PROPOSED).exclude(
            recipient=r.user).exclude(proposed_by=r.user).select_related("recipient").order_by("pk")
        if not clb:
            ds_dong_du_lieu = ds_dong_du_lieu.filter(department__in=ds_phong_ban)
            ds_huy_chuong = ds_huy_chuong.filter(scope=RecognitionScope.DEPARTMENT, department__in=ds_phong_ban)
        yield _queue("evaluations", "Phiếu đánh giá chờ chốt", hub, ds_dong_du_lieu, lambda e: Row(
            e.member.public_name, f"{e.department.name}, {e.cycle.name}", reverse("evaluations:detail", args=[e.pk])))
        yield _queue("recognitions", "Đề cử vinh danh", hub, ds_huy_chuong, lambda m: Row(m.recipient.public_name, m.title, hub))


def queues(user, *, preloaded=None) -> list[Queue]:
    """Các hàng chờ người này có quyền xử lý, kể cả hàng đang trống. Cố vấn chỉ đọc nhận danh sách rỗng."""
    from programs.services import _is_pure_advisor

    if user.is_locked or _is_pure_advisor(user):
        return []
    nguoi_xet = _Reviewer(user, preloaded)
    return [hang_cho for phan in (_applications, _transfers, _proposals, _events, _tasks, _money, _people, _contacts, _terms)
            for hang_cho in phan(nguoi_xet)]
