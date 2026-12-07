from django.contrib import admin
from . import models as m

class CatalogReadOnly(admin.ModelAdmin):
    # Review edits should use a validated management workflow, not direct ad-hoc changes.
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
# Deliberately do not expose user histories, consent references, samples or media in admin.
