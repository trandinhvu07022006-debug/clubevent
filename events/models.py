"""
M2 - Quản lý sự kiện.

Event có máy trạng thái hữu hạn (FSM):
    Đang chuẩn bị -> Mở đăng ký -> Đóng đăng ký -> Đã diễn ra
    và bất kỳ trạng thái nào (trừ Đã diễn ra) -> Đã huỷ
Xem state diagram trong docs/.
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


# Sự kiện không ghi giờ kết thúc thì coi như kéo dài 2 tiếng
DEFAULT_EVENT_HOURS = 2


class EventStatus(models.TextChoices):
    DRAFT = "DRAFT", "Đang chuẩn bị"
    OPEN = "OPEN", "Mở đăng ký"
    CLOSED = "CLOSED", "Đóng đăng ký"
    DONE = "DONE", "Đã diễn ra"
    CANCELLED = "CANCELLED", "Đã huỷ"


class EventVisibility(models.TextChoices):
    """INT-01 - Phân tách sự kiện công khai (Guest đặt vé) với sự kiện nội bộ CLB."""
    PUBLIC = "PUBLIC", "Công khai"
    INTERNAL = "INTERNAL", "Nội bộ CLB"


def can_view_internal_events(user) -> bool:
    """Chỉ thành viên CLB đang hoạt động, cán bộ/cố vấn hoặc BTC mới xem được sự kiện nội bộ."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return bool(
        getattr(user, "is_staff_btc", False)
        or getattr(user, "has_active_club_access", False)
    )


class EventCategory(models.TextChoices):
    """
    F2.5 - Danh mục sự kiện.

    Dùng TextChoices thay vì bảng riêng: CLB rất ít khi thêm danh mục, bảng
    riêng kéo theo CRUD và phân quyền không cần thiết.
    """
    MUSIC = "MUSIC", "Âm nhạc"
    ACADEMIC = "ACADEMIC", "Học thuật"
    VOLUNTEER = "VOLUNTEER", "Thiện nguyện"
    SPORT = "SPORT", "Thể thao"
    SOCIAL = "SOCIAL", "Giao lưu"
    OTHER = "OTHER", "Khác"


# Icon Bootstrap cho từng danh mục, dùng ở bộ lọc và thẻ sự kiện
CATEGORY_ICONS = {
    EventCategory.MUSIC: "bi-music-note-beamed",
    EventCategory.ACADEMIC: "bi-mortarboard",
    EventCategory.VOLUNTEER: "bi-heart",
    EventCategory.SPORT: "bi-trophy",
    EventCategory.SOCIAL: "bi-people",
    EventCategory.OTHER: "bi-stars",
}


# Bảng chuyển trạng thái hợp lệ. Mọi thay đổi trạng thái đều phải đi qua đây
# để không có trường hợp nhảy trạng thái sai (ví dụ Đã huỷ -> Mở đăng ký).
ALLOWED_TRANSITIONS = {
    EventStatus.DRAFT: [EventStatus.OPEN, EventStatus.CANCELLED],
    EventStatus.OPEN: [EventStatus.CLOSED, EventStatus.DONE, EventStatus.CANCELLED],
    EventStatus.CLOSED: [EventStatus.DONE, EventStatus.OPEN, EventStatus.CANCELLED],
    EventStatus.DONE: [],
    EventStatus.CANCELLED: [],
}


class Event(models.Model):
    """Một sự kiện của CLB."""

    name = models.CharField("Tên sự kiện", max_length=200)
    description = models.TextField("Mô tả", blank=True)
    location = models.CharField("Địa điểm", max_length=200)
    category = models.CharField("Danh mục", max_length=10,
                                choices=EventCategory.choices,
                                default=EventCategory.OTHER, db_index=True)
    starts_at = models.DateTimeField("Thời gian diễn ra")
    # B4 - giờ kết thúc, cần cho file lịch .ics và tính "đang diễn ra".
    # Để trống thì coi như sự kiện kéo dài DEFAULT_EVENT_HOURS giờ.
    ends_at = models.DateTimeField("Thời gian kết thúc", null=True, blank=True)
    register_deadline = models.DateTimeField("Hạn đăng ký")
    capacity = models.PositiveIntegerField("Sức chứa", default=100)
    budget = models.PositiveIntegerField("Ngân sách dự kiến (VNĐ)", default=0,
                                         help_text="Để 0 nếu chưa lập ngân sách.")
    cover = models.ImageField("Ảnh bìa", upload_to="events/", null=True, blank=True)
    status = models.CharField("Trạng thái", max_length=10,
                              choices=EventStatus.choices, default=EventStatus.DRAFT)
    visibility = models.CharField("Phạm vi hiển thị", max_length=12,
                                  choices=EventVisibility.choices,
                                  default=EventVisibility.PUBLIC, db_index=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,
                                   on_delete=models.SET_NULL, null=True,
                                   related_name="events_created",
                                   verbose_name="Người tạo")
    # F7.2 - đánh dấu đã gửi nhắc lịch, chặn gửi trùng khi lệnh chạy lại
    reminder_sent_at = models.DateTimeField("Đã nhắc lịch lúc", null=True, blank=True)
    # F5.5 - Vé ghi danh: BTC đối chiếu giấy tờ với tên trên vé trước khi cho
    # vào. Vé gom bằng tài khoản ảo / bán lại qua ảnh QR sẽ không vào được.
    require_id_check = models.BooleanField(
        "Vé ghi danh - đối chiếu giấy tờ khi check-in", default=False,
        help_text="Nên bật cho show đông, dễ bị phe vé. Người tham gia phải mang "
                  "thẻ sinh viên hoặc CCCD trùng tên trên vé.")
    max_tickets_per_user = models.PositiveSmallIntegerField(
        "Số vé tối đa mỗi người", null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        help_text="Để trống thì dùng mức chung của CLB.")
    payment_hold_minutes = models.PositiveSmallIntegerField(
        "Thời gian giữ vé chờ thanh toán (phút)", null=True, blank=True,
        validators=[MinValueValidator(5), MaxValueValidator(1440)],
        help_text="Để trống thì dùng mức chung của CLB.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sự kiện"
        verbose_name_plural = "Sự kiện"
        ordering = ["-starts_at"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("events:detail", args=[self.pk])

    @property
    def ticket_limit(self):
        return self.max_tickets_per_user or settings.MAX_TICKETS_PER_USER_PER_EVENT

    @property
    def hold_minutes(self):
        return self.payment_hold_minutes or settings.PAYMENT_HOLD_MINUTES

    # --- Máy trạng thái ---
    def can_change_to(self, new_status):
        """Kiểm tra chuyển trạng thái có hợp lệ không."""
        return new_status in ALLOWED_TRANSITIONS.get(self.status, [])

    def status_block_reason(self, new_status):
        """Lý do chưa chuyển được sang trạng thái mới; chuỗi rỗng là chuyển được."""
        if not self.can_change_to(new_status):
            return f"Không thể chuyển từ '{self.get_status_display()}' sang trạng thái này."
        bay_gio = timezone.now()
        if new_status == EventStatus.OPEN:
            if not any(t.quota > 0 for t in self.ticket_types.all()):
                return "Hãy thêm ít nhất một loại vé có số lượng trước khi mở đăng ký."
            if self.effective_ends_at <= bay_gio:
                return "Sự kiện đã kết thúc, không mở đăng ký được."
            if self.register_deadline <= bay_gio:
                return "Hạn đăng ký đã qua. Hãy sửa hạn đăng ký trước khi mở."
            ho_so = getattr(self, "club_profile", None)
            if ho_so and ho_so.approval_status not in ("PUBLISHED", "ONGOING"):
                return ("Ban Chủ nhiệm cần duyệt sự kiện này trước khi mở đăng ký. "
                        f"Hiện tại: {ho_so.get_approval_status_display()}.")
        if new_status == EventStatus.DONE and self.starts_at > bay_gio:
            return "Sự kiện chưa diễn ra nên chưa thể đánh dấu là đã diễn ra."
        return ""

    def next_statuses(self):
        """Các trạng thái chuyển tới được ngay lúc này, dùng để hiện nút trên giao diện."""
        return [(s, EventStatus(s).label) for s in ALLOWED_TRANSITIONS.get(self.status, [])
                if not self.status_block_reason(s)]

    # --- Thuộc tính suy diễn ---
    @property
    def is_registerable(self):
        """F4.1 - chỉ đăng ký được khi đang Mở đăng ký và chưa quá hạn."""
        return (self.status == EventStatus.OPEN
                and timezone.now() <= self.register_deadline and not self.is_past)

    @property
    def category_icon(self):
        return CATEGORY_ICONS.get(self.category, "bi-stars")

    @property
    def effective_ends_at(self):
        """Giờ kết thúc thực tế: ends_at, hoặc mặc định sau giờ bắt đầu 2 tiếng."""
        return self.ends_at or (self.starts_at + timezone.timedelta(
            hours=DEFAULT_EVENT_HOURS))

    @staticmethod
    def ended_by(now):
        return (models.Q(ends_at__lte=now) | models.Q(
            ends_at__isnull=True, starts_at__lte=now - timezone.timedelta(hours=DEFAULT_EVENT_HOURS)))

    @classmethod
    def nearest_first(cls, events, now):
        """Sự kiện đang và sắp diễn ra, gần nhất trước; rồi tới sự kiện đã qua hoặc đã huỷ, mới nhất trước."""
        da_ket_thuc = models.Q(status__in=[EventStatus.DONE, EventStatus.CANCELLED]) | cls.ended_by(now)
        return events.annotate(
            is_over=models.Case(models.When(da_ket_thuc, then=1), default=0, output_field=models.IntegerField()),
            next_start=models.Case(models.When(da_ket_thuc, then=None), default=models.F("starts_at"),
                                   output_field=models.DateTimeField()),
        ).order_by("is_over", "next_start", "-starts_at", "id")

    @classmethod
    def in_period(cls, events, period, now):
        """Khoảng thời gian tính cả đầu, không tính cuối. Sự kiện đã hủy và bản nháp không có thời gian diễn ra."""
        dang_hoat_dong = models.Q(status__in=[EventStatus.OPEN, EventStatus.CLOSED])
        if period == "upcoming":
            return events.filter(dang_hoat_dong, starts_at__gt=now).order_by("starts_at")
        da_ket_thuc = cls.ended_by(now)
        if period == "ongoing":
            return events.filter(dang_hoat_dong, ~da_ket_thuc, starts_at__lte=now)
        if period == "past":
            return events.filter(models.Q(status=EventStatus.DONE) | (dang_hoat_dong & da_ket_thuc))
        raise ValueError("Unknown event period")

    @property
    def is_happening(self):
        return (self.status in (EventStatus.OPEN, EventStatus.CLOSED)
                and self.starts_at <= timezone.now() < self.effective_ends_at)

    @property
    def is_past(self):
        return self.status == EventStatus.DONE or (
            self.status in (EventStatus.OPEN, EventStatus.CLOSED)
            and timezone.now() >= self.effective_ends_at
        )

    @property
    def lifecycle_label(self):
        if self.is_past:
            return "Đã kết thúc"
        if self.is_happening:
            return "Đang diễn ra"
        return self.get_status_display()

    @property
    def total_quota(self):
        """Tổng số vé của mọi loại vé."""
        return sum(t.quota for t in self.ticket_types.all())

    @property
    def total_sold(self):
        return sum(t.sold for t in self.ticket_types.all())

    @property
    def price_label(self):
        """Giá ghi trên thẻ sự kiện. Có cả vé mời lẫn vé bán thì nói rõ, không ghi cả đêm là miễn phí."""
        ds_gia = [t.price for t in self.ticket_types.all()]
        gia_co_phi = [gia for gia in ds_gia if gia]
        if not ds_gia:
            return "Chưa mở bán"
        if not gia_co_phi:
            return "Miễn phí"
        so_tien = f"{min(gia_co_phi):,}đ".replace(",", ".")
        return f"Vé bán từ {so_tien}" if len(ds_gia) > 1 else so_tien

    @property
    def seats_left(self):
        return max(self.total_quota - self.total_sold, 0)

    @property
    def task_progress(self):
        """F3.5 - % công việc đã xong ở cả hai nguồn. Trang danh sách nên gọi `load_progress` trước."""
        from operations.worklist import event_progress

        cong_viec = self.__dict__.get("_work") or event_progress([self.pk])[self.pk]
        return cong_viec["percent"]

    @staticmethod
    def load_progress(events):
        from operations.worklist import event_progress

        ds_dong_du_lieu = event_progress(e.pk for e in events)
        for su_kien in events:
            su_kien._work = ds_dong_du_lieu[su_kien.pk]
        return events


class TicketType(models.Model):
    """
    F2.2 - Loại vé của một sự kiện. Giá 0 nghĩa là vé miễn phí.

    Cột `sold` lưu sẵn số vé đã bán thay vì COUNT bảng ticket mỗi lần.
    Nhờ vậy khi đặt vé chỉ cần khoá 1 dòng này (SELECT ... FOR UPDATE) là
    chặn được race condition.
    """

    event = models.ForeignKey(Event, on_delete=models.CASCADE,
                              related_name="ticket_types", verbose_name="Sự kiện")
    name = models.CharField("Tên loại vé", max_length=100)
    price = models.PositiveIntegerField("Giá (VNĐ)", default=0)
    quota = models.PositiveIntegerField("Số lượng", default=50)
    sold = models.PositiveIntegerField("Đã bán", default=0)

    class Meta:
        verbose_name = "Loại vé"
        verbose_name_plural = "Loại vé"
        ordering = ["price", "id"]

    def __str__(self):
        return f"{self.name} - {self.event.name}"

    @property
    def is_free(self):
        return self.price == 0

    @property
    def remaining(self):
        return max(self.quota - self.sold, 0)

    @property
    def is_sold_out(self):
        return self.remaining == 0


class EventDuty(models.TextChoices):
    MANAGER = "MANAGER", "Quản lý sự kiện"
    CHECKIN = "CHECKIN", "Check-in"
    PAYMENT = "PAYMENT", "Đối soát thanh toán"


class EventStaff(models.Model):
    """Phân công BTC cho đúng một sự kiện, không kèm quyền ở sự kiện khác."""

    event = models.ForeignKey(Event, on_delete=models.CASCADE,
                              related_name="staff", verbose_name="Sự kiện")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="event_duties", verbose_name="Người phụ trách")
    duty = models.CharField("Nhiệm vụ", max_length=10, choices=EventDuty.choices)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, related_name="+", verbose_name="Người phân công")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Phân công BTC sự kiện"
        verbose_name_plural = "Phân công BTC sự kiện"
        ordering = ["duty", "user__full_name"]
        constraints = [models.UniqueConstraint(
            fields=["event", "user", "duty"], name="uniq_event_staff_duty")]

    def __str__(self):
        return f"{self.user} · {self.get_duty_display()} · {self.event}"
