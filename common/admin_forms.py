"""Shared form styling and validation helpers for ModularCMS custom admin panel."""

from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_datetime
from django_ckeditor_5.widgets import CKEditor5Widget

from common.sanitizer import is_safe_url
from common.validators import validate_image_content


class DarkGlassFormMixin:
    """Apply consistent dark glass classes while preserving CKEditor5, validators, and help text."""

    def _style_admin_fields(self) -> None:
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, CKEditor5Widget):
                continue
            if isinstance(widget, forms.CheckboxInput):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{existing} mcms-checkbox".strip()
                continue
            if isinstance(widget, forms.SelectMultiple):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{existing} mcms-select".strip()
                continue
            if isinstance(widget, forms.Select):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{existing} mcms-select".strip()
                continue
            if isinstance(widget, forms.Textarea):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{existing} mcms-textarea".strip()
                widget.attrs.setdefault("rows", 4)
                continue
            if isinstance(widget, forms.FileInput):
                continue
            if isinstance(widget, forms.DateTimeInput):
                widget.format = "%Y-%m-%dT%H:%M"
                widget.input_type = "datetime-local"
                if name in getattr(self, "initial", {}) and self.initial.get(name):
                    pass
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{existing} mcms-input".strip()
                continue
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} mcms-input".strip()

    def _format_datetime_initial(self, field_names: tuple[str, ...]) -> None:
        for name in field_names:
            val = self.initial.get(name)
            if val is None and getattr(self, "instance", None) and getattr(self.instance, "pk", None):
                val = getattr(self.instance, name, None)
            if val and hasattr(val, "strftime"):
                self.initial[name] = val.strftime("%Y-%m-%dT%H:%M")
            elif isinstance(val, str):
                parsed = parse_datetime(val)
                if parsed:
                    self.initial[name] = parsed.strftime("%Y-%m-%dT%H:%M")

    def clean_safe_url(self, field_name: str, *, allow_relative: bool = True) -> str:
        value = (self.cleaned_data.get(field_name) or "").strip()
        if not value:
            return value
        if not is_safe_url(value, allow_relative=allow_relative, allow_mailto_tel=False):
            raise ValidationError("آدرس وارد شده نامعتبر یا ناامن است. فقط http/https مجاز است.")
        return value

    def _validate_uploaded_image(self, field_name: str, *, max_kb: int = 100):
        uploaded = self.cleaned_data.get(field_name)
        if not uploaded:
            return uploaded
        # Skip validation if this is an already-saved FieldFile rather than a fresh upload
        if not hasattr(uploaded, "content_type") and not hasattr(uploaded, "_committed"):
            return uploaded
        if getattr(uploaded, "_committed", True):
            return uploaded
        if uploaded.size > max_kb * 1024:
            raise ValidationError(f"حجم تصویر نباید بیشتر از {max_kb} کیلوبایت باشد.")
        validate_image_content(uploaded)
        return uploaded
