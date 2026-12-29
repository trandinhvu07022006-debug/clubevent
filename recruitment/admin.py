from django.contrib import admin

from .models import Application, CastingScore, RecruitmentRound


@admin.register(RecruitmentRound)
class RecruitmentRoundAdmin(admin.ModelAdmin):
    list_display = ("name", "opens_at", "closes_at")
    filter_horizontal = ("departments",)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("user", "round", "department", "status", "created_at")
    list_filter = ("round", "department", "status")
    search_fields = ("user__full_name", "user__mssv", "strengths")


@admin.register(CastingScore)
class CastingScoreAdmin(admin.ModelAdmin):
    """Chỉ đọc: phiếu chấm sửa tại trang duyệt đơn để giữ đúng quy tắc hội đồng."""

    list_display = ("application", "judge", "total", "updated_at")
    list_select_related = ("application__user", "judge")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
