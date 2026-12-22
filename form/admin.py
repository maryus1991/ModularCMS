
import json

import nested_admin

from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from django.utils.text import Truncator
from jalali_suite.admin import JalaliDateFieldListFilter

from common.admin import BaseModelAdmin, DepartmentRelatedFieldListFilter
from common.jalali import format_json_date_preview, parse_and_format_start_date

from .models import (
    FormCategory,
    Form,
    FormField,
    FormFieldOptions,
    FormAnswer,
)


# =========================================================
# Form Category
# =========================================================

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
        ("created_at", JalaliDateFieldListFilter),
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
    def forms_count(self, obj, *args, **kwargs):
        return obj._forms_count

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(_forms_count=Count("forms", distinct=True))
        )


# =========================================================
# Form Field Options - Nested Inline
# =========================================================

class FormFieldOptionsInline(nested_admin.NestedTabularInline):
    model = FormFieldOptions
    extra = 0
    min_num = 0

    fields = (
        "name",
        "is_active",
        "sort_number",
    )

    ordering = (
        "sort_number",
        "id",
    )


# =========================================================
# Form Fields - Nested Inline
# =========================================================

class FormFieldInline(nested_admin.NestedStackedInline):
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

    ordering = (
        "sort_number",
        "id",
    )

    inlines = (
        FormFieldOptionsInline,
    )


# =========================================================
# Form
# =========================================================

@admin.register(Form)
class FormAdmin(nested_admin.NestedModelAdmin, BaseModelAdmin):

    list_display = (
        "name",
        "category",
        "department",
        "event",
        "complication_time",
        "published_at",
        "finished_at",
        "fields_count",
        "answers_count",
        "seo_status",
        "is_active",
        "is_deleted",
        "sort_number",
    )

    list_display_links = ("name",)

    list_filter = (
        "category",
        ("department", DepartmentRelatedFieldListFilter),
        "event",
        "is_active",
        "is_deleted",
        ("published_at", JalaliDateFieldListFilter),
        ("finished_at", JalaliDateFieldListFilter),
        ("created_at", JalaliDateFieldListFilter),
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
        "answers_count",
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

        ("بهینه‌سازی موتورهای جستجو", {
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
                "answers_count",
                "created_at",
                "updated_at",
                "is_active",
                "is_deleted",
                "sort_number",
            )
        }),
    )

    @admin.display(description="تعداد فیلدها", ordering="_fields_count")
    def fields_count(self, obj, *args, **kwargs):
        return obj._fields_count

    @admin.display(description="تعداد پاسخ‌ها", ordering="_answers_count")
    def answers_count(self, obj, *args, **kwargs):
        return obj._answers_count

    @admin.display(description="وضعیت سئو")
    def seo_status(self, obj, *args, **kwargs):
        if obj.seo_title and obj.seo_description:
            return format_html(
                '<span style="color:green;font-weight:bold;">{}</span>',
                "کامل",
            )

        return format_html(
            '<span style="color:red;font-weight:bold;">{}</span>',
            "ناقص",
        )

    @admin.display(description="پیش‌نمایش سئو")
    def seo_preview(self, obj, *args, **kwargs):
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

    def get_queryset(self, request, *args, **kwargs):
        return (
            super()
            .get_queryset(request)
            .select_related(
                "category",
                "department",
                "department__parent",
                "event",
            )
            .annotate(
                _fields_count=Count("fields", distinct=True),
                _answers_count=Count("fields__answers", distinct=True),
            )
        )


# =========================================================
# Form Field
# =========================================================

@admin.register(FormField)
class FormFieldAdmin(nested_admin.NestedModelAdmin, BaseModelAdmin):

    list_display = (
        "name",
        "form",
        "field_type",
        "required",
        "options_count",
        "answers_count",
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
        ("created_at", JalaliDateFieldListFilter),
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
        "answers_count",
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
                "answers_count",
                "created_at",
                "updated_at",
                "is_active",
                "is_deleted",
                "sort_number",
            )
        }),
    )

    @admin.display(description="تعداد گزینه‌ها", ordering="_options_count")
    def options_count(self, obj, *args, **kwargs):
        return obj._options_count

    @admin.display(description="تعداد پاسخ‌ها", ordering="_answers_count")
    def answers_count(self, obj, *args, **kwargs):
        return obj._answers_count

    def get_queryset(self, request, *args, **kwargs):
        return (
            super()
            .get_queryset(request)
            .select_related("form")
            .annotate(
                _options_count=Count("options", distinct=True),
                _answers_count=Count("answers", distinct=True),
            )
        )


# =========================================================
# Form Field Options
# =========================================================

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
        ("created_at", JalaliDateFieldListFilter),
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
        return (
            super()
            .get_queryset(request)
            .select_related(
                "field",
                "field__form",
            )
        )


# =========================================================
# Form Answers
# =========================================================

@admin.register(FormAnswer)
class FormAnswerAdmin(BaseModelAdmin):

    list_display = (
        "id",
        "form_name",
        "field",
        "field_type",
        "answer_preview",
        "file_link",
        "created_at",
        "is_active",
        "is_deleted",
    )

    list_display_links = (
        "id",
        "field",
    )

    list_filter = (
        "field__form",
        "field__field_type",
        "is_active",
        "is_deleted",
        ("created_at", JalaliDateFieldListFilter),
    )

    search_fields = (
        "field__name",
        "field__form__name",
        "description",
    )

    autocomplete_fields = (
        "field",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "answer_preview",
        "file_link",
    )

    fieldsets = (
        ("اطلاعات پاسخ", {
            "fields": (
                "field",
                "json",
                "description",
                "file",
            )
        }),

        ("پیش‌نمایش", {
            "fields": (
                "answer_preview",
                "file_link",
            )
        }),

        ("اطلاعات سیستمی", {
            "fields": (
                "id",
                "created_at",
                "updated_at",
                "is_active",
                "is_deleted",
                "sort_number",
            )
        }),
    )

    @admin.display(description="فرم")
    def form_name(self, obj):
        return obj.field.form.name

    @admin.display(description="نوع فیلد")
    def field_type(self, obj):
        return obj.field.get_field_type_display()

    @admin.display(description="پاسخ")
    def answer_preview(self, obj):
        is_date_field = getattr(obj.field, "field_type", None) == "date"
        if obj.json is not None and obj.json != {}:
            display_payload = (
                format_json_date_preview(obj.json) if is_date_field else obj.json
            )
            value = json.dumps(
                display_payload,
                ensure_ascii=False,
            )
        else:
            raw = obj.description or "-"
            value = parse_and_format_start_date(raw) if is_date_field else raw

        return Truncator(value).chars(150)

    @admin.display(description="فایل ضمیمه")
    def file_link(self, obj):
        if not obj.file:
            return "-"

        try:
            return format_html(
                '<a href="{}" target="_blank" rel="noopener noreferrer">مشاهده فایل</a>',
                obj.file.url,
            )
        except (ValueError, OSError):
            return "-"

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related(
                "field",
                "field__form",
            )
        )
