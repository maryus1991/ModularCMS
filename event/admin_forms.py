"""Admin panel form for Event (keeping start_date as a free-text input with Jalali picker)."""

from __future__ import annotations

from django import forms
from django_ckeditor_5.widgets import CKEditor5Widget

from common.admin_forms import DarkGlassFormMixin
from department.models import Department
from event.models import Event


class EventAdminForm(DarkGlassFormMixin, forms.ModelForm):
    class Meta:
        model = Event
        fields = (
            "name",
            "short_description",
            "description",
            "location",
            "start_date",
            "presenter",
            "department",
            "logo",
            "sort_number",
            "is_active",
        )
        widgets = {
            "description": CKEditor5Widget(config_name="default"),
            "short_description": forms.Textarea(attrs={"rows": 3}),
            "start_date": forms.TextInput(
                attrs={
                    "placeholder": "مثال: ۱۴۰۵/۰۷/۱۵ یا ۱۴۰۵/۰۷/۱۵ - ۱۴:۰۰",
                    "class": "mcms-jalali-input tabular-nums",
                    "data-mcms-jalali-picker": "datetime-optional",
                    "data-digits": "farsi",
                    "autocomplete": "off",
                    "dir": "ltr",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["department"].queryset = Department.objects.filter(is_deleted=False).order_by("-sort_number", "name")
        self.fields["department"].empty_label = "بدون معاونت"
        self._style_admin_fields()

    def clean_logo(self):
        return self._validate_uploaded_image("logo", max_kb=100)
