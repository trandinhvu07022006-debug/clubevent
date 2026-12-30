"""Tầng SERVICE cho M3 - Công việc BTC, các Ban và ngân sách sự kiện."""
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, User
from notifications.models import NotificationKind
from notifications.services import notify_many, notify_on_commit

from .models import Department, Expense, Task, TaskStatus

_UNSET = object()


def _fmt_deadline(task: Task) -> str:
    return (timezone.localtime(task.deadline).strftime("%H:%M %d/%m/%Y")
            if task.deadline else "Chưa đặt")


@transaction.atomic
def save_task(actor, task: Task, old_assignee_id=None, old_department_id=None,
              old_deadline=_UNSET) -> Task:
    """
    Lưu công việc và F7.1 - báo cho người được giao.

    - Giao cho MỘT NGƯỜI: báo người đó khi người phụ trách THỰC SỰ đổi (so với
      giá trị cũ), không báo khi chỉ sửa mô tả; không báo khi tự giao cho mình.
    - Giao cho CẢ BAN (chưa chỉ định người): báo mọi thành viên Ban để ai rảnh
      thì nhận việc. Chỉ báo khi Ban đổi, tránh spam mỗi lần sửa.
    - Đổi deadline: xoá dấu "đã nhắc" để lệnh định kỳ nhắc lại theo hạn mới.
    """
    if old_deadline is not _UNSET and old_deadline != task.deadline:
        task.due_reminded_at = None
        task.overdue_reminded_at = None
    task.save()

    han_chot = _fmt_deadline(task)
    pham_vi = f"của sự kiện {task.event.name}" if task.event_id else "(việc chung của CLB)"
    khan_cap = " [GẤP]" if task.priority == "URGENT" else ""
    ten_nguoi_thuc_hien = actor.full_name or actor.username
    url = reverse("organizing:my_tasks")

    ma_moi = task.assignee_id
    if ma_moi and ma_moi != old_assignee_id and ma_moi != actor.pk:
        tieu_de = f"Việc mới: {task.title}"
        tin_nhan = (f"{ten_nguoi_thuc_hien} giao cho bạn công việc "
                    f"\"{task.title}\"{khan_cap} {pham_vi}. Deadline: {han_chot}.")
        notify_on_commit(
            task.assignee, NotificationKind.TASK_ASSIGNED, tieu_de, tin_nhan,
            url=url, email_template="notice",
            context={"title": tieu_de, "message": tin_nhan,
                     "details": [("Công việc", task.title),
                                 ("Thuộc", task.scope_label),
                                 ("Ban", task.department.name if task.department_id else "-"),
                                 ("Mức ưu tiên", task.get_priority_display()),
                                 ("Người giao", ten_nguoi_thuc_hien),
                                 ("Deadline", han_chot)],
                     "note": task.description[:300] if task.description else "",
                     "cta_url": url, "cta_label": "Mở việc của tôi"})
    elif (not ma_moi and task.department_id
          and task.department_id != old_department_id):
        ban = task.department
        ds_nguoi_dung = [u for u in department_people(ban) if u.pk != actor.pk]
        tieu_de = f"Việc mới cho {ban.name}: {task.title}"
        tin_nhan = (f"{ten_nguoi_thuc_hien} giao cho {ban.name} công việc \"{task.title}\""
                    f"{khan_cap} {pham_vi}. Chưa có ai nhận - vào trang Ban để nhận việc. "
                    f"Deadline: {han_chot}.")
        dia_chi_trang_ban = ban.get_absolute_url()
        transaction.on_commit(lambda: notify_many(
            ds_nguoi_dung, NotificationKind.TASK_ASSIGNED, tieu_de, tin_nhan, url=dia_chi_trang_ban))
    return task


@transaction.atomic
def claim_task(user, task: Task) -> bool:
    """
    Thành viên Ban tự nhận một việc đang treo của Ban.

    Khoá dòng để 2 người bấm "Nhận" cùng lúc thì chỉ 1 người được (cùng cách
    chống bán vượt vé). Trả về False nếu việc đã có người nhận trước.
    """
    task = (Task.objects.select_for_update().select_related("department")
            .get(pk=task.pk))
    if not task.can_be_claimed_by(user):
        return False
    task.assignee = user
    task.save(update_fields=["assignee"])
    AuditLog.write(user, "Nhận việc của Ban", task.title,
                   task.department.name if task.department_id else "")
    return True


# ---------------------------------------------------------------------------
# CÁC BAN
# ---------------------------------------------------------------------------
def department_people(dept: Department) -> list[User]:
    """Trưởng ban và thành viên, không trùng, bỏ tài khoản bị khoá."""
    moi_nguoi = {u.pk: u for u in dept.members.filter(is_locked=False)}
    if dept.lead_id and not dept.lead.is_locked:
        moi_nguoi.setdefault(dept.lead_id, dept.lead)
    return list(moi_nguoi.values())


def departments_with_stats(qs=None):
    """
    Danh sách Ban kèm số liệu tiến độ của cả hai nguồn công việc, ba truy vấn cho mọi Ban
    (không lặp truy vấn theo từng Ban). Việc của sự kiện đã huỷ không tính.
    """
    from operations.worklist import department_counts

    qs = qs if qs is not None else Department.objects.active()
    ds_dong_du_lieu = list(qs.select_related("lead").annotate(member_count=Count("members", distinct=True)))
    cac_so_luong = department_counts(ds_dong_du_lieu)
    for d in ds_dong_du_lieu:
        d.task_total, d.task_done, d.task_unclaimed, d.task_overdue = cac_so_luong[d.pk]
        d.progress = round(d.task_done * 100 / d.task_total) if d.task_total else 0
    return ds_dong_du_lieu


# ---------------------------------------------------------------------------
# NHẮC HẠN CÔNG VIỆC - chạy trong run_periodic (mỗi 15 phút)
# ---------------------------------------------------------------------------
def send_task_reminders() -> int:
    """
    Nhắc việc sắp đến hạn (trong 24h tới) và báo việc vừa quá hạn.

    - Mỗi việc nhắc tối đa 1 lần "sắp đến hạn" + 1 lần "quá hạn": đánh dấu
      due_reminded_at / overdue_reminded_at TRƯỚC khi gửi, trong transaction
      có khoá dòng, nên lệnh chạy 2 lần cũng không gửi trùng.
    - Người nhận: người phụ trách; việc chưa ai nhận thì gửi cả Ban.
    - Quá hạn thì báo thêm cho người giao việc, để Ban chủ nhiệm nắm được.
    - Việc của sự kiện đã huỷ / đã diễn ra thì bỏ qua.
    Trả về số việc đã nhắc.
    """
    bay_gio = timezone.now()
    goc = (Task.objects.exclude(status=TaskStatus.DONE)
           .filter(deadline__isnull=False)
           .filter(Q(event__isnull=True)
                   | ~Q(event__status__in=["CANCELLED", "DONE"])))
    ma_den_han = list(goc.filter(deadline__gt=bay_gio,
                                 deadline__lte=bay_gio + timezone.timedelta(hours=24),
                                 due_reminded_at__isnull=True)
                      .values_list("pk", flat=True))
    ma_qua_han = list(goc.filter(deadline__lte=bay_gio,
                                 overdue_reminded_at__isnull=True)
                      .values_list("pk", flat=True))

    da_gui = 0
    for pk in ma_den_han:
        da_gui += _remind_one(pk, overdue=False, now=bay_gio)
    for pk in ma_qua_han:
        da_gui += _remind_one(pk, overdue=True, now=bay_gio)
    return da_gui


def _remind_one(pk, overdue: bool, now) -> int:
    """Nhắc hạn cho một công việc, trả về 1 nếu đã gửi và 0 nếu không gửi.
    Khóa dòng rồi ghi mốc đã nhắc trước khi gửi, nên nhiều tiến trình chạy cùng lúc cũng không nhắc hai lần.
    Việc quá hạn thì báo thêm cho người giao.
    """
    truong_du_lieu = "overdue_reminded_at" if overdue else "due_reminded_at"
    with transaction.atomic():
        viec = (Task.objects.select_for_update()
                .select_related("assignee", "department__lead", "created_by", "event")
                .get(pk=pk))
        if getattr(viec, truong_du_lieu):
            return 0                                   # tiến trình khác đã gửi
        setattr(viec, truong_du_lieu, now)
        # Đã quá hạn thì không cần nhắc "sắp đến hạn" nữa
        if overdue and not viec.due_reminded_at:
            viec.due_reminded_at = now
        viec.save(update_fields=["due_reminded_at", "overdue_reminded_at"])

        if viec.assignee_id:
            ds_nguoi_dung = [viec.assignee]
            url = reverse("organizing:my_tasks")
        elif viec.department_id:
            ds_nguoi_dung = department_people(viec.department)
            url = viec.department.get_absolute_url()
        else:
            ds_nguoi_dung = []
            url = reverse("organizing:my_tasks")
        if overdue and viec.created_by_id and viec.created_by not in ds_nguoi_dung:
            ds_nguoi_dung.append(viec.created_by)
        ds_nguoi_dung = [u for u in ds_nguoi_dung if not u.is_locked]
        if not ds_nguoi_dung:
            return 0

        han_chot = _fmt_deadline(viec)
        if overdue:
            tieu_de = f"Quá hạn: {viec.title}"
            tin_nhan = (f"Công việc \"{viec.title}\" ({viec.scope_label}) đã quá hạn "
                        f"lúc {han_chot} mà chưa xong. Cập nhật tiến độ hoặc báo người giao.")
        else:
            tieu_de = f"Sắp đến hạn: {viec.title}"
            tin_nhan = (f"Công việc \"{viec.title}\" ({viec.scope_label}) đến hạn lúc "
                        f"{han_chot}. Đừng quên hoàn thành nhé!")
        boi_canh = {"title": tieu_de, "message": tin_nhan,
                    "details": [("Công việc", viec.title), ("Thuộc", viec.scope_label),
                                ("Deadline", han_chot)],
                    "cta_url": url, "cta_label": "Mở công việc"}
        transaction.on_commit(lambda: notify_many(
            ds_nguoi_dung, NotificationKind.TASK_DUE, tieu_de, tin_nhan, url=url,
            email_template="notice", context=boi_canh))
    return 1


def is_legacy_expense_locked(expense: Expense) -> bool:
    """`CM-03`: Khóa sửa/xóa khoản chi sự kiện cũ sau khi giao dịch sổ cái liên kết đã CONFIRMED."""
    if not expense or not expense.pk:
        return False
    from finance.models import FinancialTransaction, TransactionStatus
    return FinancialTransaction.objects.using(expense._state.db).filter(
        legacy_expense_id=expense.pk, status=TransactionStatus.CONFIRMED
    ).exists()


def save_expense(actor, expense: Expense, is_new: bool) -> Expense:
    if not is_new and is_legacy_expense_locked(expense):
        raise PermissionDenied(
            "Khoản chi này đã được duyệt ghi sổ, không thể chỉnh sửa."
        )
    expense.save()
    AuditLog.write(actor, "Thêm khoản chi" if is_new else "Sửa khoản chi",
                   expense.event.name, f"{expense.title} - {expense.amount}đ")
    return expense


def delete_expense(actor, expense: Expense):
    if is_legacy_expense_locked(expense):
        raise PermissionDenied(
            "Khoản chi này đã được duyệt ghi sổ, không thể xoá."
        )
    AuditLog.write(actor, "Xoá khoản chi", expense.event.name,
                   f"{expense.title} - {expense.amount}đ")
    expense.delete()


# ---------------------------------------------------------------------------
# SỐ LIỆU BÁO CÁO TỔNG KẾT - trang xem trước và báo cáo AI dùng chung
# ---------------------------------------------------------------------------
def event_report_stats(event) -> dict:
    """Số liệu cho báo cáo sự kiện: đăng ký, check-in, công việc, đánh giá của khách và thu chi."""
    from django.db.models import Avg

    from events.services import budget_summary
    from operations.worklist import event_progress
    from registrations.models import TicketStatus

    da_dang_ky = event.tickets.exclude(status=TicketStatus.CANCELLED).count()
    da_vao_cua = event.tickets.filter(status=TicketStatus.CHECKED_IN).count()
    tien = budget_summary(event)
    so_du = tien["balance"]
    cong_viec = event_progress([event.pk])[event.pk]
    diem_sao = event.feedbacks.aggregate(avg=Avg("rating"), n=Count("id"))
    dung_dau = ", ".join(f"{c['label']}: {c['total']:,}đ".replace(",", ".")
                         for c in tien["by_category"][:4])
    return {
        "total_registered": da_dang_ky,
        "checked_in_count": da_vao_cua,
        "attendance_rate": da_vao_cua * 100 // da_dang_ky if da_dang_ky else 0,
        "income": tien["income"],
        "spent": tien["spent"],
        "balance": so_du,
        "balance_status": "Thặng dư" if so_du > 0 else "Thâm hụt" if so_du else "Hòa vốn",
        "expense_breakdown": dung_dau or "Không có khoản chi",
        "total_tasks": cong_viec["total"],
        "done_tasks": cong_viec["done"],
        "task_rate": cong_viec["done"] * 100 // cong_viec["total"] if cong_viec["total"] else 0,
        "feedback_count": diem_sao["n"],
        "avg_rating": round(diem_sao["avg"], 1) if diem_sao["avg"] is not None else 0.0,
    }
