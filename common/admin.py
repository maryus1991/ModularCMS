from django import forms
from django.contrib import admin
from jalali_suite.admin import JalaliDateAdminMixin, JalaliDateFieldListFilter


class DepartmentRelatedFieldListFilter(admin.RelatedFieldListFilter):
    """Avoid N+1 queries caused by Department.__str__ accessing self.parent."""

    def field_choices(self, field, request, model_admin):
        ordering = self.field_admin_ordering(field, request, model_admin)
        qs = field.related_model._default_manager.select_related("parent")
        if ordering:
            qs = qs.order_by(*ordering)
        limit_choices_to = field.get_limit_choices_to()
        if limit_choices_to:
            qs = qs.filter(**limit_choices_to)
        return [(obj.pk, str(obj)) for obj in qs]


class DepartmentFKSelectOptimizationMixin:
    """Eager-load parent when rendering Department foreign-key widgets."""

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if (
            db_field.name in ("department", "parent")
            and db_field.related_model._meta.label_lower == "department.department"
            and "queryset" not in kwargs
        ):
            kwargs["queryset"] = db_field.related_model._default_manager.select_related(
                "parent"
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class BaseModelAdmin(
    DepartmentFKSelectOptimizationMixin,
    JalaliDateAdminMixin,
    admin.ModelAdmin,
):
    jalali_widgets_for_gregorian_fields = True
    jalali_date_hierarchy = True

    readonly_fields = ("id", "created_at", "updated_at")

    list_filter = (
        "is_active",
        "is_deleted",
        ("created_at", JalaliDateFieldListFilter),
    )

    list_per_page = 25
    save_on_top = True
    date_hierarchy = "created_at"

    ordering = ("-sort_number", "-id", "-created_at")

    @property
    def media(self):
        return super().media + forms.Media(
            css={"all": ("css/ckeditor_rtl.css",)},
            js=("django_ckeditor_5/dist/translations/fa.js",),
        )
