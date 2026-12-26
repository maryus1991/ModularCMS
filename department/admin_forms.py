"""Admin panel form for Department with cycle prevention and 50KB logo check."""

from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError
from django_ckeditor_5.widgets import CKEditor5Widget

from common.admin_forms import DarkGlassFormMixin
from department.models import Department


def _collect_descendant_ids(department_id: int) -> set[int]:
    """Return all descendant department IDs to prevent parent cycles."""
    children_map: dict[int | None, list[int]] = {}
    for pk, parent_id in Department.objects.values_list("id", "parent_id"):
        children_map.setdefault(parent_id, []).append(pk)

    descendants: set[int] = set()
    stack = list(children_map.get(department_id, []))
    while stack:
        current = stack.pop()
        if current in descendants:
            continue
        descendants.add(current)
        stack.extend(children_map.get(current, []))
    return descendants


class DepartmentAdminForm(DarkGlassFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = (
            "name",
            "parent",
            "short_description",
            "description",
            "logo",
            "show_in_main_page",
            "sort_number",
            "is_active",
        )
        widgets = {
            "description": CKEditor5Widget(config_name="default"),
            "short_description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        parent_qs = Department.objects.filter(is_deleted=False).order_by("-sort_number", "name")
        if self.instance and self.instance.pk:
            blocked = _collect_descendant_ids(self.instance.pk)
            blocked.add(self.instance.pk)
            parent_qs = parent_qs.exclude(pk__in=blocked)
        self.fields["parent"].queryset = parent_qs
        self.fields["parent"].empty_label = "بدون والد (ریشه)"
        self.fields["logo"].help_text = "نسبت پیشنهادی تصویر ۱۶:۹ و حداکثر حجم مجاز ۵۰ کیلوبایت (PNG, JPG, WEBP)."
        self._style_admin_fields()

    def clean_parent(self):
        parent = self.cleaned_data.get("parent")
        if not parent or not self.instance or not self.instance.pk:
            return parent
        if parent.pk == self.instance.pk:
            raise ValidationError("یک دپارتمان نمی‌تواند والد خودش باشد.")
        if parent.pk in _collect_descendant_ids(self.instance.pk):
            raise ValidationError("انتخاب زیرمجموعه به‌عنوان والد باعث ایجاد حلقه در ساختار درختی می‌شود.")
        return parent

    def clean_logo(self):
        return self._validate_uploaded_image("logo", max_kb=50)
