from django.contrib import admin

from core.admin_dates import DateNavigationAdmin

from .models import PaymentRecord, RefundRequest, Ticket, TicketTransfer, WaitlistEntry


@admin.register(Ticket)
class TicketAdmin(DateNavigationAdmin):
    list_display = ("code", "booking_ref", "event", "user", "ticket_type", "status", "price", "created_at")
    list_filter = ("status", "event")
    search_fields = ("code", "booking_ref", "user__full_name", "user__mssv")
    readonly_fields = ("code",)
    date_hierarchy = "created_at"


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = ("user", "ticket_type", "status", "created_at", "resolved_at")
    list_filter = ("status", "ticket_type__event")
    search_fields = ("user__full_name", "user__mssv")


@admin.register(TicketTransfer)
class TicketTransferAdmin(admin.ModelAdmin):
    list_display = ("created_at", "ticket", "old_code", "from_user", "to_user", "status")
    search_fields = ("old_code", "ticket__code", "from_user__full_name", "to_user__full_name")


class ReadOnlyAdmin(admin.ModelAdmin):
    """Dữ liệu tiền chỉ thay đổi qua quy trình đối soát và hoàn tiền trên web."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentRecord)
class PaymentRecordAdmin(ReadOnlyAdmin):
    list_display = ("received_at", "booking_ref", "event", "amount", "expected", "state")
    list_filter = ("state", "event")
    search_fields = ("booking_ref", "external_id")


@admin.register(RefundRequest)
class RefundRequestAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "user", "event", "amount", "reason", "status")
    list_filter = ("status", "reason")
