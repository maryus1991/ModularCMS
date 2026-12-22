from django.contrib import admin
from django.utils.html import format_html

from common.admin import BaseModelAdmin

from .models import Site


@admin.register(Site)
class SiteAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'name',
        'tag',
        'logo_preview',
        'is_active',
        'is_deleted',
        'sort_number',
        'created_at',
    )
    list_display_links = ('id', 'name')
    search_fields = ('name', 'tag', 'short_description', 'seo_title', 'seo_description')
    list_editable = ('is_active', 'sort_number')
    readonly_fields = ('id', 'created_at', 'updated_at', 'logo_preview')

    @admin.display(description='پیش‌نمایش لوگو')
    def logo_preview(self, obj):
        if obj and obj.logo:
            return format_html(
                '<img src="{}" width="120" height="80" '
                'style="object-fit:contain;border-radius:8px;" />',
                obj.logo.url,
            )
        return '-'
