from django.contrib import admin
from .models import ScCategory, ScCatalog, ScRequests


@admin.register(ScCategory)
class ScCategoryAdmin(admin.ModelAdmin):
    """Admin interface for Service Categories"""
    list_display = ['name', 'is_active', 'created_at', 'updated_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(ScCatalog)
class ScCatalogAdmin(admin.ModelAdmin):
    """Admin interface for Catalog Items"""
    list_display = ['name', 'sc_category', 'wf_id', 'is_active', 'created_at']
    list_filter = ['sc_category', 'is_active', 'created_at']
    search_fields = ['name', 'description', 'sc_category__name']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['wf_id']


@admin.register(ScRequests)
class ScRequestsAdmin(admin.ModelAdmin):
    """Admin interface for Service Requests"""
    list_display = ['id', 'catalog', 'status', 'assigned_type', 'created_at', 'completed_at']
    list_filter = ['status', 'assigned_type', 'created_at', 'catalog__sc_category']
    search_fields = ['catalog__name', 'notes']
    ordering = ['-created_at']
    readonly_fields = ['id', 'created_at', 'updated_at', 'completed_at']
    raw_id_fields = ['catalog']
    
    fieldsets = (
        ('Request Info', {
            'fields': ('id', 'catalog', 'status', 'assigned_type')
        }),
        ('Request Data', {
            'fields': ('request_data', 'notes'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
