from django.contrib import admin
from django.utils.html import format_html
from jalali_suite.admin import JalaliDateFieldListFilter

from common.admin import BaseModelAdmin, DepartmentRelatedFieldListFilter
from common.jalali import parse_and_format_start_date

from .models import (
    Event,
    EventComment,
    EventGallery,
    EventNotification,
    EventGoals,
    EventModules,
)


# =========================================================
# Event Inlines
# =========================================================

class EventCommentInline(admin.TabularInline):
    model = EventComment
    extra = 0
    show_change_link = True

    fields = (
        'name',
        'text',
        'person',
        'person_title',
        'is_active',
        'sort_number',
    )

    ordering = ('-sort_number', '-id')


class EventGalleryInline(admin.TabularInline):
    model = EventGallery
    extra = 1
    show_change_link = True

    fields = (
        'image',
        'image_preview',
        'is_active',
        'sort_number',
    )

    readonly_fields = ('image_preview',)

    ordering = ('-sort_number', '-id')

    @admin.display(description='پیش‌نمایش تصویر')
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" width="100" height="70" '
                'style="object-fit:cover;border-radius:8px;" />',
                obj.image.url
            )
        return '-'


class EventNotificationInline(admin.StackedInline):
    model = EventNotification
    extra = 0
    show_change_link = True

    fields = (
        'name',
        'text',
        'importance',
        'is_active',
        'sort_number',
    )

    ordering = ('-sort_number', '-id')


# =========================================================
# Event Admin
# =========================================================

@admin.register(Event)
class EventAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'name',
        'department',
        'presenter',
        'location',
        'start_date_display',
        'logo_preview',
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
        'description',
        'location',
        'presenter',
    )

    list_editable = (
        'is_active',
        'sort_number',
    )

    autocomplete_fields = ('department',)

    inlines = (
        EventCommentInline,
        EventGalleryInline,
        EventNotificationInline,
    )

    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': (
                'name',
                'short_description',
                'description',
            )
        }),

        ('اطلاعات برگزاری', {
            'fields': (
                'location',
                'start_date',
                'presenter',
                'department',
            )
        }),

        ('تصویر رویداد', {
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
            )
        }),
    )

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
        'logo_preview',
    )

    @admin.display(description='زمان شروع', ordering='start_date')
    def start_date_display(self, obj):
        return parse_and_format_start_date(obj.start_date) or '-'

    @admin.display(description='لوگو')
    def logo_preview(self, obj):
        if obj and obj.logo:
            return format_html(
                '<img src="{}" width="100" height="100" '
                'style="object-fit:contain;border-radius:8px;" />',
                obj.logo.url
            )
        return '-'


# =========================================================
# Event Comment Admin
# =========================================================

@admin.register(EventComment)
class EventCommentAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'name',
        'event',
        'person',
        'person_title',
        'is_active',
        'is_deleted',
        'sort_number',
    )

    list_display_links = ('id', 'name')

    list_select_related = ('event',)

    search_fields = (
        'name',
        'text',
        'person',
        'person_title',
        'event__name',
    )

    list_filter = (
        'event',
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    autocomplete_fields = ('event',)

    list_editable = (
        'is_active',
        'sort_number',
    )

    fieldsets = (
        ('اطلاعات نظر', {
            'fields': (
                'event',
                'name',
                'text',
                'person',
                'person_title',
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
            )
        }),
    )


# =========================================================
# Event Gallery Admin
# =========================================================

@admin.register(EventGallery)
class EventGalleryAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'event',
        'image_preview',
        'is_active',
        'is_deleted',
        'sort_number',
    )

    list_display_links = ('id', 'event')

    list_select_related = ('event',)

    search_fields = ('event__name',)

    list_filter = (
        'event',
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    autocomplete_fields = ('event',)

    list_editable = (
        'is_active',
        'sort_number',
    )

    fields = (
        'event',
        'image',
        'image_preview',
        'is_active',
        'is_deleted',
        'sort_number',
        'id',
        'created_at',
        'updated_at',
    )

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
        'image_preview',
    )

    @admin.display(description='تصویر')
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" width="120" height="90" '
                'style="object-fit:cover;border-radius:8px;" />',
                obj.image.url
            )
        return '-'


# =========================================================
# Event Notification Admin
# =========================================================

@admin.register(EventNotification)
class EventNotificationAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'name',
        'event',
        'importance',
        'is_active',
        'is_deleted',
        'sort_number',
    )

    list_display_links = ('id', 'name')

    list_select_related = ('event',)

    search_fields = (
        'name',
        'text',
        'event__name',
    )

    list_filter = (
        'event',
        'importance',
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    autocomplete_fields = ('event',)

    list_editable = (
        'importance',
        'is_active',
        'sort_number',
    )

    fieldsets = (
        ('اطلاعات اطلاعیه', {
            'fields': (
                'event',
                'name',
                'text',
                'importance',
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
            )
        }),
    )


# =========================================================
# Event Goals Admin
# =========================================================

@admin.register(EventGoals)
class EventGoalsAdmin(BaseModelAdmin):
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

    search_fields = (
        'name',
        'short_description',
        'department__name',
    )

    list_filter = (
        ('department', DepartmentRelatedFieldListFilter),
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    autocomplete_fields = ('department',)

    list_editable = (
        'is_active',
        'sort_number',
    )

    fields = (
        'name',
        'short_description',
        'department',
        'is_active',
        'is_deleted',
        'sort_number',
        'id',
        'created_at',
        'updated_at',
    )


# =========================================================
# Event Modules Admin
# =========================================================

@admin.register(EventModules)
class EventModulesAdmin(BaseModelAdmin):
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

    search_fields = (
        'title',
        'description',
        'department__name',
    )

    list_filter = (
        ('department', DepartmentRelatedFieldListFilter),
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    autocomplete_fields = ('department',)

    list_editable = (
        'is_active',
        'sort_number',
    )

    fields = (
        'title',
        'description',
        'department',
        'is_active',
        'is_deleted',
        'sort_number',
        'id',
        'created_at',
        'updated_at',
    )
