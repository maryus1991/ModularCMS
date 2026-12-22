from django.contrib import admin
from django.utils.html import format_html
from jalali_suite.admin import JalaliDateFieldListFilter

from common.admin import BaseModelAdmin, DepartmentRelatedFieldListFilter

from .models import (
    Department,
    DepartmentSpecializedWorkingGroup,
    DepartmentCoreObjective,
)


# =========================================================
# Inlines
# =========================================================

class DepartmentSpecializedWorkingGroupInline(admin.TabularInline):
    model = DepartmentSpecializedWorkingGroup
    extra = 0
    show_change_link = True

    fields = (
        'name',
        'short_description',
        'is_active',
        'sort_number',
    )

    ordering = ('-sort_number', '-id')


class DepartmentCoreObjectiveInline(admin.TabularInline):
    model = DepartmentCoreObjective
    extra = 0
    show_change_link = True

    fields = (
        'title',
        'description',
        'is_active',
        'sort_number',
    )

    ordering = ('-sort_number', '-id')


# =========================================================
# Department Admin
# =========================================================

@admin.register(Department)
class DepartmentAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'name',
        'parent',
        'logo_preview',
        'is_active',
        'is_deleted',
        'sort_number',
        'created_at',
    )

    list_display_links = ('id', 'name')

    list_select_related = (
        'parent',
        'parent__parent',
    )

    list_filter = (
        ('parent', DepartmentRelatedFieldListFilter),
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    search_fields = (
        'name',
        'short_description',
        'description',
        'parent__name',
    )

    list_editable = (
        'is_active',
        'sort_number',
    )

    autocomplete_fields = ('parent',)

    inlines = (
        DepartmentSpecializedWorkingGroupInline,
        DepartmentCoreObjectiveInline,
    )

    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': (
                'name',
                'short_description',
                'description',
            )
        }),

        ('ساختار سازمانی', {
            'fields': (
                'parent',
            )
        }),

        ('لوگو', {
            'fields': (
                'logo',
                'logo_preview',
            )
        }),

        ('تنظیمات', {
            'fields': (
                'is_active',
                'is_deleted',
                'sort_number',
            )
        }),

        ('اطلاعات سیستمی', {
            'classes': ('collapse',),
            'fields': (
                'id',
                'created_at',
                'updated_at',
                'show_in_main_page',
            )
        }),
    )

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
        'logo_preview',
    )

    @admin.display(description='پیش‌نمایش لوگو')
    def logo_preview(self, obj):
        if obj and obj.logo:
            return format_html(
                '<img src="{}" width="100" height="60" '
                'style="object-fit:contain;border-radius:8px;" />',
                obj.logo.url
            )
        return '-'


# =========================================================
# Specialized Working Group Admin
# =========================================================

@admin.register(DepartmentSpecializedWorkingGroup)
class DepartmentSpecializedWorkingGroupAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'name',
        'department',
        'short_description',
        'is_active',
        'is_deleted',
        'sort_number',
    )

    list_display_links = ('id', 'name')

    list_select_related = (
        'department',
        'department__parent',
    )

    list_filter = (
        ('department', DepartmentRelatedFieldListFilter),
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    search_fields = (
        'name',
        'short_description',
        'department__name',
    )

    autocomplete_fields = ('department',)

    list_editable = (
        'is_active',
        'sort_number',
    )


# =========================================================
# Core Objective Admin
# =========================================================

@admin.register(DepartmentCoreObjective)
class DepartmentCoreObjectiveAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'title',
        'department',
        'description',
        'is_active',
        'is_deleted',
        'sort_number',
    )

    list_display_links = ('id', 'title')

    list_select_related = (
        'department',
        'department__parent',
    )

    list_filter = (
        ('department', DepartmentRelatedFieldListFilter),
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    search_fields = (
        'title',
        'description',
        'department__name',
    )

    autocomplete_fields = ('department',)

    list_editable = (
        'is_active',
        'sort_number',
    )
