from django import template

register = template.Library()

_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


@register.filter
def fa_digits(value):
    """Convert ASCII digits in value to Persian digits."""
    return str(value).translate(_FA_DIGITS)
