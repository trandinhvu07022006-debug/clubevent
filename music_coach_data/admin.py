from django.contrib import admin
from . import models as m

class CatalogReadOnly(admin.ModelAdmin):
    # Sửa kết quả duyệt phải đi qua quy trình có kiểm tra, không sửa trực tiếp tại đây.
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False

@admin.register(m.Chord)
class ChordAdmin(CatalogReadOnly):
    list_display=('symbol','name','instrument','status')
    search_fields=('symbol','name')
    list_filter=('instrument','status')

@admin.register(m.Voicing)
class VoicingAdmin(CatalogReadOnly):
    list_display=('chord','code','source','status')
    list_filter=('status',)
    search_fields=('chord__symbol','code')

@admin.register(m.Dataset)
class DatasetAdmin(CatalogReadOnly):
    list_display=('code','version','modality','status')
    search_fields=('code','title')

@admin.register(m.ModelVersion)
class ModelVersionAdmin(CatalogReadOnly):
    list_display=('code','version','modality','status')

for cls in (m.Instrument,m.FingerPosition,m.ErrorType,m.Exercise,m.MetricDefinition):
    admin.site.register(cls,CatalogReadOnly)
# Cố ý không hiện lịch sử người dùng, mã đồng ý, mẫu hay tệp trong trang quản trị.
