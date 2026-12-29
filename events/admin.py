from django.contrib import admin

from core.admin_dates import DateNavigationAdmin

from .models import Event, EventStaff, TicketType


class TicketTypeInline(admin.TabularInline):
    """Hiện các loại vé ngay trong trang chi tiết sự kiện."""
    model = TicketType
    extra = 1


@admin.register(Event)
class EventAdmin(DateNavigationAdmin):
    list_display = ("name", "category", "status", "starts_at", "capacity", "created_by")
    list_filter = ("status", "category")
    search_fields = ("name", "location")
    date_hierarchy = "starts_at"
    inlines = [TicketTypeInline]


@admin.register(TicketType)
class TicketTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "event", "price", "quota", "sold")
    list_filter = ("event",)


@admin.register(EventStaff)
class EventStaffAdmin(admin.ModelAdmin):
    list_display = ("event", "user", "duty", "assigned_by", "created_at")
    list_filter = ("duty", "event")
