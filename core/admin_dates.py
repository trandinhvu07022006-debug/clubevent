"""Date navigation for databases with and without MySQL timezone tables."""
from django.conf import settings
from django.contrib import admin
from django.db import connections, router


class DateNavigationAdmin(admin.ModelAdmin):
    def _use_range_filter(self):
        connection = connections[router.db_for_read(self.model)]
        return settings.USE_TZ and connection.vendor == "mysql" and not connection.features.has_zoneinfo_database

    def get_list_filter(self, request):
        filters = super().get_list_filter(request)
        if self._use_range_filter():
            return (*filters, self.date_hierarchy)
        return filters

    def get_changelist_instance(self, request):
        changelist = super().get_changelist_instance(request)
        if self._use_range_filter():
            # MySQL cannot truncate timestamps to named local zones on this host.
            # DateFieldListFilter computes timezone-aware range bounds in Python.
            changelist.date_hierarchy = None
        return changelist
