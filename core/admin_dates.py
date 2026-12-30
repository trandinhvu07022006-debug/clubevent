"""Duyệt theo ngày, chạy được cả khi MySQL không có bảng múi giờ."""
from django.conf import settings
from django.contrib import admin
from django.db import connections, router


class DateNavigationAdmin(admin.ModelAdmin):
    """Trang quản trị lọc theo ngày vẫn chạy được khi MySQL chưa nạp bảng múi giờ: thay thanh ngày bằng bộ lọc khoảng."""
    def _use_range_filter(self):
        ket_noi = connections[router.db_for_read(self.model)]
        return settings.USE_TZ and ket_noi.vendor == "mysql" and not ket_noi.features.has_zoneinfo_database

    def get_list_filter(self, request):
        dieu_kien_loc = super().get_list_filter(request)
        if self._use_range_filter():
            return (*dieu_kien_loc, self.date_hierarchy)
        return dieu_kien_loc

    def get_changelist_instance(self, request):
        ds_thay_doi = super().get_changelist_instance(request)
        if self._use_range_filter():
            # MySQL trên máy này không cắt được mốc thời gian theo tên múi giờ.
            # DateFieldListFilter tự tính khoảng ngày có múi giờ bằng Python.
            ds_thay_doi.date_hierarchy = None
        return ds_thay_doi
