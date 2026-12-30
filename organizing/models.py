"""
M3 - Phân công công việc BTC.

Task có máy trạng thái: Chưa làm -> Đang làm -> Xong (và lùi lại được).
Đây là module làm nên ý nghĩa "hỗ trợ tổ chức" của đề tài.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, router, transaction
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.utils import timezone

from core.storage import private_vault_storage
from events.models import Event


class TaskStatus(models.TextChoices):
    TODO = "TODO", "Chưa làm"
    DOING = "DOING", "Đang làm"
    DONE = "DONE", "Xong"


class TaskPriority(models.TextChoices):
    LOW = "LOW", "Thấp"
    NORMAL = "NORMAL", "Bình thường"
    HIGH = "HIGH", "Cao"
    URGENT = "URGENT", "Gấp"


class DepartmentQuerySet(models.QuerySet):
    def active(self):
        """Bỏ Ban mà cơ cấu chính thức đã cho ngừng hoạt động."""
        return self.exclude(canonical__is_active=False)


class Department(models.Model):
    """
    Một BAN trong CLB (Truyền thông, Hậu cần, Đối ngoại...).

    Là đơn vị TỔ CHỨC: việc có thể giao cho cả Ban (chưa chỉ định người),
    thành viên trong Ban tự "nhận việc". Trưởng ban được giao việc trong Ban
    của mình mà không cần là Trưởng BTC - đúng cách CLB thật vận hành.
    Thành viên Ban là Thành viên CHÍNH THỨC trở lên (Khách thì chưa). Nhưng
    chỉ người trong Ban tổ chức (TV BTC trở lên) mới nhận/được nhắc việc,
    vì chỉ họ vào được các trang công việc.
    """

    name = models.CharField("Tên ban", max_length=80, unique=True)
    slug = models.SlugField("Đường dẫn", max_length=80, unique=True,
                            help_text="Chữ không dấu, nối bằng gạch ngang. Vd: truyen-thong")
    canonical = models.OneToOneField(
        "organization.Department", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="legacy_department", verbose_name="Ban chính thức tương ứng",
        help_text="Danh sách thành viên và Trưởng ban được đồng bộ từ Ban chính thức.")
    description = models.CharField("Giới thiệu ngắn", max_length=255, blank=True)
    icon = models.CharField("Icon", max_length=40, default="bi-people",
                            help_text="Tên icon Bootstrap Icons, vd bi-megaphone")
    lead = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             null=True, blank=True, related_name="led_departments",
                             verbose_name="Trưởng ban")
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True,
                                     related_name="departments",
                                     verbose_name="Thành viên")
    order = models.PositiveSmallIntegerField("Thứ tự hiển thị", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = DepartmentQuerySet.as_manager()

    class Meta:
        verbose_name = "Ban"
        verbose_name_plural = "Các ban"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("organizing:department_detail", args=[self.slug])

    def is_managed_by(self, user):
        """Người điều phối toàn CLB giao việc cho mọi Ban; Trưởng ban giao trong Ban mình."""
        return user.is_authenticated and (self.lead_id == user.pk or user.manages_club_work)

    def has_member(self, user):
        return (self.lead_id == user.pk
                or self.members.filter(pk=user.pk).exists())


class Task(models.Model):
    """
    Một công việc giao cho 1 thành viên BTC, hoặc cho cả một Ban.

    Gắn với một sự kiện (chuẩn bị sự kiện), hoặc để trống sự kiện = VIỆC CHUNG
    của CLB do Ban chủ nhiệm giao (họp định kỳ, tuyển thành viên, quyết toán...).
    """

    event = models.ForeignKey(Event, on_delete=models.CASCADE, null=True, blank=True,
                              related_name="tasks", verbose_name="Sự kiện",
                              help_text="Để trống nếu là việc chung của CLB.")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name="tasks",
                                   verbose_name="Ban phụ trách",
                                   help_text="Giao cho cả Ban; để trống người "
                                             "phụ trách thì thành viên Ban tự nhận.")
    title = models.CharField("Tên công việc", max_length=200)
    description = models.TextField("Mô tả", blank=True)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL,
                                 on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="tasks_assigned",
                                 verbose_name="Người phụ trách")
    deadline = models.DateTimeField("Deadline", null=True, blank=True)
    status = models.CharField("Trạng thái", max_length=6,
                              choices=TaskStatus.choices, default=TaskStatus.TODO)
    priority = models.CharField("Mức ưu tiên", max_length=6,
                                choices=TaskPriority.choices,
                                default=TaskPriority.NORMAL)
    note = models.CharField("Ghi chú tiến độ", max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,
                                   on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="tasks_created",
                                   verbose_name="Người giao")
    created_by_ai = models.BooleanField("Do AI gợi ý", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    done_at = models.DateTimeField("Hoàn thành lúc", null=True, blank=True)
    # Nhắc hạn: đánh dấu đã gửi để lệnh định kỳ chạy lại không nhắc trùng.
    # Đổi deadline thì xoá dấu (xem save_task) để được nhắc lại theo hạn mới.
    due_reminded_at = models.DateTimeField("Đã nhắc sắp đến hạn", null=True, blank=True)
    overdue_reminded_at = models.DateTimeField("Đã báo quá hạn", null=True, blank=True)

    class Meta:
        verbose_name = "Công việc"
        verbose_name_plural = "Công việc"
        ordering = ["deadline", "id"]

    def __str__(self):
        return self.title

    @property
    def scope_label(self):
        """Tên sự kiện, hoặc 'Việc chung CLB' khi không gắn sự kiện."""
        return self.event.name if self.event_id else "Việc chung CLB"

    @property
    def is_overdue(self):
        """F3.3 - task quá hạn thì tô đỏ trên giao diện."""
        if self.status == TaskStatus.DONE or not self.deadline:
            return False
        return self.deadline < timezone.now()

    @property
    def is_done_on_time(self):
        """Dùng cho thống kê F6.3 - tỉ lệ hoàn thành đúng hạn."""
        if self.status != TaskStatus.DONE or not self.deadline or not self.done_at:
            return None
        return self.done_at <= self.deadline

    def can_be_edited_by(self, user):
        """F3.4 - người phụ trách, Trưởng ban của Ban phụ trách, hoặc Trưởng BTC."""
        if self.assignee_id == user.id or (self.department_id and self.department.lead_id == user.id):
            return True
        return user.manages_club_work

    def can_be_claimed_by(self, user):
        """Việc giao cho Ban mà chưa có người nhận: thành viên Ban được tự nhận."""
        return (self.assignee_id is None and self.department_id is not None
                and self.status != TaskStatus.DONE and (user.is_staff_btc or user.has_active_club_access)
                and self.department.has_member(user))

    def mark(self, new_status):
        """Đổi trạng thái, tự ghi nhận thời điểm hoàn thành."""
        self.status = new_status
        self.done_at = timezone.now() if new_status == TaskStatus.DONE else None
        self.save(update_fields=["status", "done_at"])


class ExpenseCategory(models.TextChoices):
    VENUE = "VENUE", "Địa điểm"
    EQUIPMENT = "EQUIP", "Âm thanh - thiết bị"
    PRINTING = "PRINT", "In ấn - truyền thông"
    FOOD = "FOOD", "Ăn uống"
    GIFT = "GIFT", "Quà tặng"
    TRANSPORT = "TRANS", "Di chuyển"
    OTHER = "OTHER", "Khác"


def _lock_editable_expenses(using, ids):
    """Khóa Expense rồi phiếu liên kết, không tin reverse relation đã cache."""
    try:
        from finance.models import FinancialTransaction, TransactionStatus
    except ImportError:
        return

    ids = list(ids)
    list(Expense.objects.using(using).select_for_update().filter(pk__in=ids).order_by("pk").values_list("pk", flat=True))
    ds_trang_thai = FinancialTransaction.objects.using(using).select_for_update().filter(
        legacy_expense_id__in=ids
    ).order_by("pk").values_list("status", flat=True)
    if TransactionStatus.CONFIRMED in ds_trang_thai:
        raise ValidationError("Không thể sửa hoặc xoá khoản chi đã ghi sổ.")


class ExpenseQuerySet(models.QuerySet):
    """Chặn đường tắt sửa hàng loạt: khoản chi đã kết chuyển vào sổ quỹ thì không sửa hay xóa được qua update, bulk hoặc delete."""
    def update(self, **kwargs):
        with transaction.atomic(using=self.db):
            ds_id = list(self.order_by("pk").values_list("pk", flat=True))
            _lock_editable_expenses(self.db, ds_id)
            ban_da_khoa = self.filter(pk__in=ds_id)
            return super(ExpenseQuerySet, ban_da_khoa).update(**kwargs)

    def bulk_update(self, objs, fields, batch_size=None):
        objs = tuple(objs)
        with transaction.atomic(using=self.db):
            _lock_editable_expenses(self.db, [doi_tuong.pk for doi_tuong in objs])
            return super().bulk_update(objs, fields, batch_size=batch_size)

    def bulk_create(self, objs, **kwargs):
        if kwargs.get("update_conflicts"):
            raise ValidationError("Không upsert khoản chi; hãy dùng dịch vụ nghiệp vụ.")
        return super().bulk_create(objs, **kwargs)

    def delete(self):
        with transaction.atomic(using=self.db):
            ds_id = list(self.order_by("pk").values_list("pk", flat=True))
            _lock_editable_expenses(self.db, ds_id)
            ban_da_khoa = self.filter(pk__in=ds_id)
            return super(ExpenseQuerySet, ban_da_khoa).delete()


class Expense(models.Model):
    """
    Ngân sách sự kiện - một khoản chi.

    Thu tính tự động từ vé đã xác nhận/đã check-in, nên chỉ cần ghi khoản
    chi. Chỉ Trưởng BTC trở lên được xem vì đây là dữ liệu tài chính.
    """

    objects = ExpenseQuerySet.as_manager()

    event = models.ForeignKey(Event, on_delete=models.CASCADE,
                              related_name="expenses", verbose_name="Sự kiện")
    title = models.CharField("Khoản chi", max_length=200)
    category = models.CharField("Hạng mục", max_length=6,
                                choices=ExpenseCategory.choices,
                                default=ExpenseCategory.OTHER)
    amount = models.PositiveIntegerField("Số tiền (VNĐ)")
    paid_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                null=True, blank=True, related_name="expenses_paid",
                                verbose_name="Người chi")
    spent_on = models.DateField("Ngày chi", default=timezone.localdate)
    note = models.CharField("Ghi chú", max_length=255, blank=True)
    receipt = models.ImageField("Ảnh hoá đơn", upload_to="receipts/",
                                storage=private_vault_storage,
                                null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, related_name="+", verbose_name="Người ghi")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Khoản chi"
        verbose_name_plural = "Khoản chi"
        ordering = ["-spent_on", "-id"]

    def __str__(self):
        return f"{self.title} - {self.amount}đ"

    def save(self, *args, **kwargs):
        ket_noi_dung = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=ket_noi_dung):
            if self.pk:
                _lock_editable_expenses(ket_noi_dung, [self.pk])
            return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        ket_noi_dung = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=ket_noi_dung):
            _lock_editable_expenses(ket_noi_dung, [self.pk])
            return super().delete(*args, **kwargs)


@receiver(pre_delete, sender=Expense)
def _protect_confirmed_expense(sender, instance, using, **kwargs):
    _lock_editable_expenses(using, [instance.pk])


class EventPostMortem(models.Model):
    """
    Báo cáo Tổng kết Sự kiện Tự động (Post-Mortem Executive Report) do AI phân tích.
    Tổng hợp 4 nguồn dữ liệu: vé/tham dự, tài chính (thu-chi), tiến độ công việc, phản hồi người tham gia.
    """

    event = models.OneToOneField(Event, on_delete=models.CASCADE,
                                 related_name="post_mortem", verbose_name="Sự kiện")
    executive_summary = models.TextField("Tóm tắt điều hành", blank=True)
    highlights = models.JSONField("Điểm nổi bật / Thành tựu", default=list, blank=True)
    financial_analysis = models.TextField("Đánh giá tài chính & ngân sách", blank=True)
    feedback_analysis = models.TextField("Phân tích phản hồi khán giả", blank=True)
    lessons_learned = models.JSONField("Bài học kinh nghiệm", default=list, blank=True)
    action_items = models.JSONField("Khuyến nghị cho sự kiện kế tiếp", default=list, blank=True)
    stats_snapshot = models.JSONField("Số liệu tổng hợp tại thời điểm tạo", default=dict, blank=True)
    markdown_content = models.TextField("Nội dung Markdown hoàn chỉnh", blank=True)
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name="+",
                                     verbose_name="Người tạo")
    generated_at = models.DateTimeField("Tạo lúc", auto_now=True)

    class Meta:
        verbose_name = "Báo cáo tổng kết sự kiện (AI)"
        verbose_name_plural = "Báo cáo tổng kết sự kiện (AI)"

    def __str__(self):
        return f"Báo cáo tổng kết - {self.event.name}"
