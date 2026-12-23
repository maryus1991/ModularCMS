from django.core.exceptions import ValidationError

from common.sanitizer import is_safe_url, validate_svg_xml


def validate_safe_svg(value: str) -> None:
    """Validate that an inline SVG snippet is safe XML free of active content."""
    if not value or not value.strip():
        return
    text = value.strip()
    if len(text) > 120_000:
        raise ValidationError("حجم کد SVG نباید بیشتر از ۱۲۰ کیلوبایت باشد.")
    error = validate_svg_xml(text)
    if error:
        raise ValidationError(error)


def validate_safe_link_url(value: str) -> None:
    """Allow empty, relative path, http(s), mailto, tel, or anchor URLs; reject unsafe schemes."""
    if not value or not value.strip():
        return
    if not is_safe_url(value, allow_relative=True, allow_mailto_tel=True):
        raise ValidationError("آدرس لینک نامعتبر یا غیرامن است.")
