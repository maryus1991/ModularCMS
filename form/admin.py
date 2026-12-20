
from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Count

from common.admin import BaseModelAdmin
from .models import (
    FormCategory,
    Form,
    FormField,
    FormFieldOptions,
)


@admin.register(FormCategory)
class FormCategoryAdmin(BaseModelAdmin):
    list_display = (
        "name",
        "slug",
        "forms_count",
        "is_active",
        "is_deleted",
        "sort_number",
    )

    list_display_links = ("name",)

    list_filter = (
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "name",
        "slug",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    list_editable = (
        "is_active",
        "sort_number",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "forms_count",
    )

    @admin.display(description="تعداد فرم‌ها", ordering="_forms_count")
    def forms_count(self, obj):
        return obj._forms_count

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _forms_count=Count("forms")
        )


class FormFieldInline(admin.TabularInline):
    model = FormField
    extra = 0
    show_change_link = True

    fields = (
        "name",
        "field_type",
        "required",
        "is_active",
        "sort_number",
    )

    ordering = ("sort_number", "id")


@admin.register(Form)
class FormAdmin(BaseModelAdmin):
    list_display = (
        "name",
        "category",
        "department",
        "event",
        "complication_time",
        "published_at",
        "finished_at",
        "fields_count",
        "seo_status",
        "is_active",
        "is_deleted",
        "sort_number",
    )

    list_display_links = ("name",)

    list_filter = (
        "category",
        "department",
        "event",
        "is_active",
        "is_deleted",
        "published_at",
        "finished_at",
    )

    search_fields = (
        "name",
        "slug",
        "tag",
        "short_description",
        "description",
        "seo_title",
        "seo_description",
        "focus_keyword",
        "category__name",
        "department__name",
        "event__name",
    )

    autocomplete_fields = (
        "category",
        "department",
        "event",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    list_editable = (
        "is_active",
        "sort_number",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "fields_count",
        "seo_preview",
    )

    inlines = (
        FormFieldInline,
    )

    fieldsets = (
        ("اطلاعات اصلی", {
            "fields": (
                "name",
                "slug",
                "tag",
                "category",
                "department",
                "event",
            )
        }),

        ("توضیحات فرم", {
            "fields": (
                "short_description",
                "description",
                "complication_time",
            )
        }),

        ("زمان‌بندی انتشار", {
            "fields": (
                "published_at",
                "finished_at",
            )
        }),

        ("بهینه‌سازی موتورهای جستجو (SEO)", {
            "fields": (
                "seo_title",
                "seo_description",
                "focus_keyword",
                "seo_preview",
            )
        }),

        ("اطلاعات سیستمی", {
            "fields": (
                "id",
                "fields_count",
                "created_at",
                "updated_at",
                "is_active",
                "is_deleted",
                "sort_number",
            )
        }),
    )

    @admin.display(description="تعداد فیلدها", ordering="_fields_count")
    def fields_count(self, obj):
        return obj._fields_count

    @admin.display(description="وضعیت سئو")
    def seo_status(self, obj):
        if obj.seo_title and obj.seo_description:
            return format_html(
                '<span style="color:green;font-weight:bold;">کامل</span>'
            )

        return format_html(
            '<span style="color:red;font-weight:bold;">ناقص</span>'
        )

    @admin.display(description="پیش‌نمایش سئو")
    def seo_preview(self, obj):
        if not obj.pk:
            return "-"

        return format_html(
            """
            <div style="max-width:600px;padding:12px;border:1px solid #ddd;border-radius:8px;">
                <div style="color:#1a0dab;font-size:18px;">
                    {}
                </div>
                <div style="color:#006621;font-size:13px;">
                    /{}
                </div>
                <div style="color:#545454;font-size:13px;">
                    {}
                </div>
            </div>
            """,
            obj.seo_title or obj.name,
            obj.slug,
            obj.seo_description or obj.short_description,
        )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related(
                "category",
                "department",
                "event",
            )
            .annotate(
                _fields_count=Count("fields", distinct=True)
            )
        )


class FormFieldOptionsInline(admin.TabularInline):
    model = FormFieldOptions
    extra = 1
    fields = (
        "name",
        "is_active",
        "sort_number",
    )


@admin.register(FormField)
class FormFieldAdmin(BaseModelAdmin):
    list_display = (
        "name",
        "form",
        "field_type",
        "required",
        "options_count",
        "is_active",
        "is_deleted",
        "sort_number",
    )

    list_display_links = ("name",)

    list_filter = (
        "field_type",
        "required",
        "form",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "name",
        "form__name",
    )

    autocomplete_fields = (
        "form",
    )

    list_editable = (
        "required",
        "is_active",
        "sort_number",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "options_count",
    )

    inlines = (
        FormFieldOptionsInline,
    )

    fieldsets = (
        ("اطلاعات فیلد", {
            "fields": (
                "form",
                "name",
                "field_type",
                "required",
            )
        }),

        ("اطلاعات سیستمی", {
            "fields": (
                "id",
                "options_count",
                "created_at",
                "updated_at",
                "is_active",
                "is_deleted",
                "sort_number",
            )
        }),
    )

    @admin.display(description="تعداد گزینه‌ها", ordering="_options_count")
    def options_count(self, obj):
        return obj._options_count

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("form")
            .annotate(
                _options_count=Count("options", distinct=True)
            )
        )


@admin.register(FormFieldOptions)
class FormFieldOptionsAdmin(BaseModelAdmin):
    list_display = (
        "name",
        "field",
        "form_name",
        "is_active",
        "is_deleted",
        "sort_number",
    )

    list_display_links = ("name",)

    list_filter = (
        "field__field_type",
        "field__form",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "name",
        "field__name",
        "field__form__name",
    )

    autocomplete_fields = (
        "field",
    )

    list_editable = (
        "is_active",
        "sort_number",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    @admin.display(description="فرم")
    def form_name(self, obj):
        return obj.field.form.name

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "field",
            "field__form",
        )
