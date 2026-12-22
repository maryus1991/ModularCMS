"""Dynamic form date input & server-side Jalali validation helpers.

Does not modify ``FormAnswer.json`` schema or any model definitions.
Dates entered in Jalali (Persian, Arabic, or English digits) are validated
against the Jalali calendar and normalized to standard Gregorian ISO strings
(``YYYY-MM-DD``) for storage.
"""

from __future__ import annotations

from django import forms
from jalali_suite.utils import normalize_digits

from common.jalali import parse_jalali_date_input


class JalaliDynamicDateField(forms.CharField):
    """Accepts Jalali dates with Persian or English digits; cleans to ``datetime.date``."""

    default_error_messages = {
        "invalid": "لطفاً یک تاریخ معتبر شمسی با قالب ۱۴۰۵/۰۱/۰۱ وارد کنید.",
    }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("strip", True)
        super().__init__(*args, **kwargs)
        self.widget.attrs.update(
            {
                "data-jalali-datepicker": "true",
                "data-digits": "farsi",
                "placeholder": "۱۴۰۵/۰۱/۰۱",
                "autocomplete": "off",
                "inputmode": "numeric",
            }
        )

    def to_python(self, value):
        if value in self.empty_values:
            return None
        try:
            return parse_jalali_date_input(normalize_digits(str(value).strip()))
        except ValueError as exc:
            raise forms.ValidationError(
                self.error_messages["invalid"], code="invalid"
            ) from exc


def validate_dynamic_date_for_json(raw_value: str, *, required: bool = False) -> str | None:
    """Validate a submitted dynamic ``date`` field and return ISO Gregorian string.

    Preserves compatibility with existing ``FormAnswer.json`` structures.
    """
    field = JalaliDynamicDateField(required=required)
    cleaned_date = field.clean(raw_value)
    return cleaned_date.isoformat() if cleaned_date else None
