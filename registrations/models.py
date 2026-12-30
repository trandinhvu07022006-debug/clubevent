"""
M4 + M5 - Đăng ký tham gia / vé và Check-in.

Máy trạng thái của vé:
    Chờ thanh toán -> Đã xác nhận -> Đã check-in
    Chờ thanh toán / Đã xác nhận -> Đã huỷ
Vé miễn phí được Đã xác nhận ngay khi đăng ký.
"""
import secrets
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from events.models import Event, TicketType


class TicketStatus(models.TextChoices):
    PENDING = "PENDING", "Chờ thanh toán"
    CONFIRMED = "CONFIRMED", "Đã xác nhận"
    CHECKED_IN = "CHECKED_IN", "Đã check-in"
    CANCELLED = "CANCELLED", "Đã huỷ"


def make_ticket_code():
    """
    F4.2 - Mã vé ngẫu nhiên, KHÔNG dùng ID tăng dần.

    Nếu dùng ID tăng dần thì ai cũng đoán được mã vé của người khác rồi
    check-in hộ. UUID4 có 122 bit ngẫu nhiên nên không đoán được.
    Lấy 12 ký tự hoa cho dễ đọc và dễ nhập tay khi quét QR lỗi.
    """
    return uuid.uuid4().hex[:12].upper()


# Bỏ các ký tự dễ nhầm khi đọc/gõ: 0/O, 1/I/L
BOOKING_REF_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def make_booking_ref():
    """
    F4.7 - Mã giao dịch cho MỘT lần đặt (có thể gồm tới 4 vé).

    Người dùng chuyển khoản một lần cho cả nhóm vé, nội dung CK ngân hàng
    chỉ ~25 ký tự không dấu nên không nhét nổi 4 mã vé 12 ký tự. Mã 8 ký tự
    gom cả nhóm lại: nội dung CK là "KMG <mã>".
    """
    return "".join(secrets.choice(BOOKING_REF_ALPHABET) for _ in range(8))


class Ticket(models.Model):
    """Một vé / một suất đăng ký tham gia."""

    code = models.CharField("Mã vé", max_length=12, unique=True,
                            default=make_ticket_code, db_index=True)
    event = models.ForeignKey(Event, on_delete=models.CASCADE,
                              related_name="tickets", verbose_name="Sự kiện")
    ticket_type = models.ForeignKey(TicketType, on_delete=models.PROTECT,
                                    related_name="tickets", verbose_name="Loại vé")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="tickets", verbose_name="Người đăng ký")
    status = models.CharField("Trạng thái", max_length=11,
                              choices=TicketStatus.choices,
                              default=TicketStatus.PENDING)
    booking_ref = models.CharField("Mã giao dịch", max_length=8, blank=True,
                                   db_index=True)
    price = models.PositiveIntegerField("Giá lúc đặt (VNĐ)", default=0)
    created_at = models.DateTimeField("Ngày đặt", auto_now_add=True)
    hold_until = models.DateTimeField("Giữ chỗ đến", null=True, blank=True, db_index=True)
    payment_claimed_at = models.DateTimeField("Người mua báo đã chuyển khoản lúc",
                                              null=True, blank=True)
    confirmed_at = models.DateTimeField("Xác nhận lúc", null=True, blank=True)
    checked_in_at = models.DateTimeField("Check-in lúc", null=True, blank=True)
    checked_in_by = models.ForeignKey(settings.AUTH_USER_MODEL,
                                      on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name="checkins_done",
                                      verbose_name="Người check-in")

    class Meta:
        verbose_name = "Vé"
        verbose_name_plural = "Vé"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["event", "status"])]

    def __str__(self):
        return f"{self.code} - {self.user} - {self.event}"

    # --- Thuộc tính suy diễn ---
    @property
    def is_active(self):
        """Vé còn hiệu lực, tức là đang chiếm 1 chỗ."""
        return self.status in (TicketStatus.PENDING, TicketStatus.CONFIRMED,
                              TicketStatus.CHECKED_IN)

    @property
    def payment_deadline(self):
        """F4.5 - hết thời gian giữ chỗ. Vé đặt trước V8 chưa có `hold_until` thì tính 24h."""
        if self.status != TicketStatus.PENDING:
            return None
        giu_cho = self.hold_until or (
            self.created_at + timezone.timedelta(hours=settings.PAYMENT_DEADLINE_HOURS))
        return min(giu_cho, self.event.starts_at)

    @property
    def is_payment_expired(self):
        han_chot = self.payment_deadline
        return bool(han_chot and timezone.now() > han_chot)

    @property
    def can_cancel(self):
        """F4.3 - huỷ được nếu chưa check-in và còn hơn 24h tới giờ diễn ra."""
        if self.status not in (TicketStatus.PENDING, TicketStatus.CONFIRMED):
            return False
        gioi_han = self.event.starts_at - timezone.timedelta(
            hours=settings.CANCEL_BEFORE_HOURS)
        return timezone.now() < gioi_han


class WaitlistStatus(models.TextChoices):
    WAITING = "WAITING", "Đang chờ"
    PROMOTED = "PROMOTED", "Đã có vé"
    SKIPPED = "SKIPPED", "Bỏ qua"          # tới lượt nhưng không đủ điều kiện
    CANCELLED = "CANCELLED", "Đã rời"
    EXPIRED = "EXPIRED", "Hết hạn"         # sự kiện kết thúc/đóng mà chưa tới lượt


class WaitlistEntry(models.Model):
    """
    F4.8 - Một lượt chờ = 1 vé.

    Không dùng UniqueConstraint(condition=...) để chặn chờ trùng vì MySQL bỏ
    qua loại ràng buộc này. Việc chặn làm ở service, dưới khoá dòng TicketType.
    """

    ticket_type = models.ForeignKey(TicketType, on_delete=models.CASCADE,
                                    related_name="waitlist", verbose_name="Loại vé")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="waitlist_entries", verbose_name="Người chờ")
    status = models.CharField("Trạng thái", max_length=10,
                              choices=WaitlistStatus.choices,
                              default=WaitlistStatus.WAITING)
    ticket = models.OneToOneField(Ticket, on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name="waitlist_entry",
                                  verbose_name="Vé được cấp")
    note = models.CharField("Ghi chú", max_length=255, blank=True)
    created_at = models.DateTimeField("Vào hàng lúc", auto_now_add=True, db_index=True)
    resolved_at = models.DateTimeField("Kết thúc lúc", null=True, blank=True)

    class Meta:
        verbose_name = "Lượt chờ"
        verbose_name_plural = "Danh sách chờ"
        ordering = ["created_at", "id"]   # id phá thế hoà khi created_at trùng

    def __str__(self):
        return f"{self.user} chờ {self.ticket_type}"

    @property
    def position(self):
        """Vị trí hiện tại trong hàng (1 = đầu hàng). Chỉ có nghĩa khi WAITING."""
        if self.status != WaitlistStatus.WAITING:
            return None
        phia_truoc = WaitlistEntry.objects.filter(
            ticket_type_id=self.ticket_type_id, status=WaitlistStatus.WAITING,
        ).filter(
            models.Q(created_at__lt=self.created_at)
            | models.Q(created_at=self.created_at, id__lt=self.id)
        ).count()
        return phia_truoc + 1


class TransferStatus(models.TextChoices):
    PENDING = "PENDING", "Chờ người nhận đồng ý"
    ACCEPTED = "ACCEPTED", "Đã chuyển"
    DECLINED = "DECLINED", "Người nhận từ chối"
    CANCELLED = "CANCELLED", "Người gửi rút lại"
    EXPIRED = "EXPIRED", "Quá hạn trả lời"


class TicketTransfer(models.Model):
    """
    F4.10 - Lời mời và lịch sử chuyển nhượng vé.

    Vé chỉ đổi chủ khi người nhận đồng ý. Lúc đó vé được cấp MÃ MỚI: ảnh QR cũ người bán đã gửi đi không
    còn dùng được. Giữ lại mã cũ để quầy check-in báo đúng lý do khi có
    người mang mã cũ tới.
    """
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE,
                               related_name="transfers", verbose_name="Vé")
    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  related_name="tickets_given", verbose_name="Người chuyển")
    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="tickets_received", verbose_name="Người nhận")
    status = models.CharField("Trạng thái", max_length=10, choices=TransferStatus.choices,
                              default=TransferStatus.ACCEPTED, db_index=True)
    expires_at = models.DateTimeField("Hạn trả lời", null=True, blank=True)
    responded_at = models.DateTimeField("Trả lời lúc", null=True, blank=True)
    old_code = models.CharField("Mã vé cũ", max_length=12, db_index=True)
    created_at = models.DateTimeField("Chuyển lúc", auto_now_add=True)

    class Meta:
        verbose_name = "Chuyển nhượng vé"
        verbose_name_plural = "Chuyển nhượng vé"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.old_code}: {self.from_user} -> {self.to_user}"

    @property
    def is_open(self):
        return (self.status == TransferStatus.PENDING
                and (self.expires_at is None or timezone.now() < self.expires_at))


class PaymentState(models.TextChoices):
    MATCHED = "MATCHED", "Khớp"
    UNDERPAID = "UNDERPAID", "Chuyển thiếu"
    OVERPAID = "OVERPAID", "Chuyển thừa"
    DUPLICATE = "DUPLICATE", "Chuyển trùng"
    LATE = "LATE", "Chuyển muộn"
    UNMATCHED = "UNMATCHED", "Sai nội dung"
    RESOLVED = "RESOLVED", "Đã xử lý"


class PaymentRecord(models.Model):
    """Một khoản tiền vào, kể cả khoản không khớp vé nào. Không xoá, chỉ đổi trạng thái đối soát."""

    booking_ref = models.CharField("Mã giao dịch", max_length=8, blank=True, db_index=True)
    event = models.ForeignKey(Event, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name="payments", verbose_name="Sự kiện")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             null=True, blank=True, related_name="ticket_payments",
                             verbose_name="Người mua")
    external_id = models.CharField("Mã giao dịch ngân hàng", max_length=64,
                                   unique=True, null=True, blank=True)
    amount = models.PositiveIntegerField("Số tiền nhận (VNĐ)")
    expected = models.PositiveIntegerField("Số tiền cần (VNĐ)", default=0)
    content = models.CharField("Nội dung chuyển khoản", max_length=160, blank=True)
    state = models.CharField("Đối soát", max_length=10, choices=PaymentState.choices, db_index=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="+",
                                    verbose_name="Người xác nhận")
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="+",
                                    verbose_name="Người xử lý")
    note = models.CharField("Ghi chú xử lý", max_length=255, blank=True)
    received_at = models.DateTimeField("Nhận lúc", default=timezone.now)
    resolved_at = models.DateTimeField("Xử lý lúc", null=True, blank=True)

    class Meta:
        verbose_name = "Khoản tiền vé"
        verbose_name_plural = "Khoản tiền vé"
        ordering = ["-received_at", "-id"]

    def __str__(self):
        return f"{self.booking_ref or 'không rõ mã'} · {self.amount} · {self.get_state_display()}"

    @property
    def needs_action(self):
        return self.state not in (PaymentState.MATCHED, PaymentState.RESOLVED)


class RefundStatus(models.TextChoices):
    REQUESTED = "REQUESTED", "Chờ kiểm tra"
    CHECKED = "CHECKED", "Chờ duyệt"
    APPROVED = "APPROVED", "Chờ chuyển tiền"
    DONE = "DONE", "Đã hoàn tiền"
    REJECTED = "REJECTED", "Không hoàn"


class RefundReason(models.TextChoices):
    BUYER_CANCEL = "BUYER", "Người mua huỷ vé"
    EVENT_CANCEL = "EVENT", "Sự kiện bị huỷ"
    EXCESS = "EXCESS", "Chuyển thừa, trùng hoặc muộn"


class RefundRequest(models.Model):
    """
    Yêu cầu hoàn tiền: kiểm tra, duyệt độc lập, rồi ghi nhận việc chuyển tiền thủ công.

    Hệ thống không tự chuyển tiền. Tiền hoàn về tài khoản đã chuyển đến nên không cần
    thu thập và lưu số tài khoản của người mua.
    """

    ticket = models.OneToOneField(Ticket, on_delete=models.PROTECT, null=True, blank=True,
                                  related_name="refund", verbose_name="Vé")
    payment = models.OneToOneField(PaymentRecord, on_delete=models.PROTECT, null=True, blank=True,
                                   related_name="refund", verbose_name="Khoản tiền")
    event = models.ForeignKey(Event, on_delete=models.PROTECT, null=True, blank=True,
                              related_name="refunds", verbose_name="Sự kiện")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             null=True, blank=True, related_name="refunds",
                             verbose_name="Người nhận")
    amount = models.PositiveIntegerField("Số tiền hoàn (VNĐ)")
    reason = models.CharField("Lý do", max_length=8, choices=RefundReason.choices)
    status = models.CharField("Trạng thái", max_length=10, choices=RefundStatus.choices,
                              default=RefundStatus.REQUESTED, db_index=True)
    checked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name="+",
                                   verbose_name="Người kiểm tra")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="+",
                                    verbose_name="Người duyệt")
    executed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="+",
                                    verbose_name="Người chuyển tiền")
    transfer_reference = models.CharField("Mã giao dịch chuyển hoàn", max_length=64, blank=True)
    note = models.CharField("Ghi chú", max_length=255, blank=True)
    created_at = models.DateTimeField("Yêu cầu lúc", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    executed_at = models.DateTimeField("Chuyển lúc", null=True, blank=True)

    class Meta:
        verbose_name = "Yêu cầu hoàn tiền"
        verbose_name_plural = "Yêu cầu hoàn tiền"
        ordering = ["status", "created_at"]

    def __str__(self):
        return f"Hoàn {self.amount} · {self.get_status_display()}"
