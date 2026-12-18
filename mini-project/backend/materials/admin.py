from django.contrib import admin
from .models import Material


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'original_filename', 'page_count', 'processing_status', 'created_at')
    list_filter = ('processing_status', 'created_at')
    search_fields = ('title', 'original_filename', 'owner__email')
    readonly_fields = ('file_size', 'page_count', 'created_at', 'updated_at')
    ordering = ('-created_at',)
