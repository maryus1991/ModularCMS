"""Admin panel forms and Form Builder validation helpers for the form app."""

from __future__ import annotations

import json
import os

from django import forms
from django.core.exceptions import ValidationError
from django_ckeditor_5.widgets import CKEditor5Widget

from common.admin_forms import DarkGlassFormMixin, JalaliAdminDateTimeField
from department.models import Department
from event.models import Event
from form.models import Form, FormCategory, FormField


VALID_FIELD_TYPES = {key for key, _ in FormField.FIELD_TYPES}
CHOICE_FIELD_TYPES = {"select", "checkbox"}
ALLOWED_BUILDER_FILE_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt",
    ".png", ".jpg", ".jpeg", ".webp", ".zip",
}
MAX_BUILDER_FILE_BYTES = 5 * 1024 * 1024  # 5 MB


class FormCategoryAdminForm(DarkGlassFormMixin, forms.ModelForm):
    class Meta:
        model = FormCategory
        fields = ("name", "slug", "sort_number", "is_active")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_admin_fields()
        self.fields["name"].widget.attrs.setdefault("data-slug-target", "id_slug")
        self.fields["slug"].widget.attrs.setdefault("dir", "ltr")


class FormAdminForm(DarkGlassFormMixin, forms.ModelForm):
    class Meta:
        model = Form
        fields = (
            "name",
            "slug",
            "tag",
            "category",
            "department",
            "event",
            "short_description",
            "description",
            "complication_time",
            "published_at",
            "finished_at",
            "sort_number",
            "is_active",
            "seo_title",
            "seo_description",
            "focus_keyword",
        )
        widgets = {
            "description": CKEditor5Widget(config_name="default"),
            "short_description": forms.Textarea(attrs={"rows": 3}),
            "seo_description": forms.Textarea(attrs={"rows": 3}),
        }
        field_classes = {
            "published_at": JalaliAdminDateTimeField,
            "finished_at": JalaliAdminDateTimeField,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = FormCategory.objects.filter(is_deleted=False).order_by("-sort_number", "name")
        self.fields["department"].queryset = Department.objects.filter(is_deleted=False).order_by("-sort_number", "name")
        self.fields["department"].empty_label = "بدون معاونت"
        self.fields["event"].queryset = Event.objects.filter(is_deleted=False).order_by("-sort_number", "name")
        self.fields["event"].empty_label = "بدون رویداد"
        self._style_admin_fields()
        self.fields["name"].widget.attrs.setdefault("data-slug-target", "id_slug")
        self.fields["slug"].widget.attrs.setdefault("dir", "ltr")
        self.fields["tag"].widget.attrs.setdefault("dir", "ltr")

    def clean(self):
        cleaned = super().clean()
        pub = cleaned.get("published_at")
        fin = cleaned.get("finished_at")
        if pub and fin and fin < pub:
            self.add_error("finished_at", "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد.")
        return cleaned


def _parse_int(val, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def parse_and_validate_builder_payload(raw_payload: str | None, files) -> tuple[list[dict], list[str]]:
    """Parse and strictly validate JSON payload from #mcms-builder-payload."""
    errors: list[str] = []
    if raw_payload is None or raw_payload.strip() == "":
        return [], []

    try:
        data = json.loads(raw_payload)
    except (TypeError, ValueError):
        return [], ["ساختار داده‌های فرم‌ساز نامعتبر است (خطای JSON)."]

    if not isinstance(data, dict) or not isinstance(data.get("fields"), list):
        return [], ["ساختار داده‌های فرم‌ساز باید شامل لیست فیلدها باشد."]

    parsed_fields: list[dict] = []
    for idx, raw_field in enumerate(data["fields"], start=1):
        if not isinstance(raw_field, dict):
            errors.append(f"فیلد شماره {idx} نامعتبر است.")
            continue

        is_deleted = bool(raw_field.get("is_deleted", False))
        field_id = raw_field.get("id")
        if field_id is not None:
            field_id = _parse_int(field_id, default=-1)
            if field_id <= 0:
                errors.append(f"شناسه فیلد شماره {idx} نامعتبر است.")
                continue

        name = str(raw_field.get("name") or "").strip()
        field_type = str(raw_field.get("field_type") or "text").strip()
        description = str(raw_field.get("description") or "").strip()
        required = bool(raw_field.get("required", False))
        is_active = bool(raw_field.get("is_active", True))
        sort_number = _parse_int(raw_field.get("sort_number"), default=idx)
        client_key = str(raw_field.get("client_key") or f"idx{idx}").strip()

        if field_type not in VALID_FIELD_TYPES:
            errors.append(f"نوع فیلد «{name or idx}» مجاز نیست.")
            continue

        if not is_deleted:
            if not name:
                errors.append(f"عنوان فیلد شماره {idx} نمی‌تواند خالی باشد.")
            elif len(name) > 255:
                errors.append(f"عنوان فیلد «{name[:25]}…» نباید بیش از ۲۵۵ کاراکتر باشد.")

        uploaded_file = files.get(f"field_file_{client_key}") if files else None
        if uploaded_file and not is_deleted:
            ext = os.path.splitext(uploaded_file.name or "")[1].lower()
            if ext not in ALLOWED_BUILDER_FILE_EXTENSIONS:
                errors.append(f"فرمت فایل ضمیمه فیلد «{name or idx}» مجاز نیست.")
            elif uploaded_file.size > MAX_BUILDER_FILE_BYTES:
                errors.append(f"حجم فایل ضمیمه فیلد «{name or idx}» نباید بیشتر از ۵ مگابایت باشد.")

        raw_options = raw_field.get("options") if isinstance(raw_field.get("options"), list) else []
        parsed_options: list[dict] = []
        active_options_count = 0
        for o_idx, raw_opt in enumerate(raw_options, start=1):
            if not isinstance(raw_opt, dict):
                continue
            opt_deleted = bool(raw_opt.get("is_deleted", False))
            opt_id = raw_opt.get("id")
            if opt_id is not None:
                opt_id = _parse_int(opt_id, default=-1)
                if opt_id <= 0:
                    errors.append(f"شناسه گزینه {o_idx} در فیلد «{name or idx}» نامعتبر است.")
                    continue
            opt_name = str(raw_opt.get("name") or "").strip()
            opt_sort = _parse_int(raw_opt.get("sort_number"), default=o_idx)
            opt_active = bool(raw_opt.get("is_active", True))
            if not opt_deleted:
                if not opt_name:
                    errors.append(f"عنوان گزینه {o_idx} در فیلد «{name or idx}» نمی‌تواند خالی باشد.")
                    continue
                if len(opt_name) > 255:
                    errors.append(f"عنوان گزینه در فیلد «{name or idx}» نباید بیش از ۲۵۵ کاراکتر باشد.")
                    continue
                active_options_count += 1
            parsed_options.append(
                {
                    "id": opt_id,
                    "name": opt_name,
                    "sort_number": opt_sort,
                    "is_active": opt_active,
                    "is_deleted": opt_deleted,
                }
            )

        if not is_deleted and field_type in CHOICE_FIELD_TYPES and active_options_count == 0:
            errors.append(f"فیلد انتخابی «{name or idx}» باید حداقل یک گزینه داشته باشد.")

        parsed_fields.append(
            {
                "client_key": client_key,
                "id": field_id,
                "name": name,
                "field_type": field_type,
                "description": description,
                "required": required,
                "is_active": is_active,
                "sort_number": sort_number,
                "is_deleted": is_deleted,
                "uploaded_file": uploaded_file,
                "options": parsed_options,
            }
        )

    return parsed_fields, errors
