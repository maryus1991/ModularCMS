from django import template

from common.jalali import (
    format_jalali_date,
    format_jalali_datetime,
    parse_and_format_start_date,
    to_gregorian_iso,
)
from jalali_suite.utils import to_farsi_digits

register = template.Library()


@register.filter(name="jalali_fa")
def jalali_fa(value):
    """Format a date/datetime as numeric Jalali date with Persian digits."""
    return format_jalali_date(value)


@register.filter(name="jalali_fa_dt")
def jalali_fa_dt(value):
    """Format a datetime as numeric Jalali datetime with Persian digits."""
    return format_jalali_datetime(value)


@register.filter(name="jalali_start_date")
def jalali_start_date(value):
    """Safely display Event.start_date (CharField) as Jalali when parseable."""
    return parse_and_format_start_date(value)


@register.filter(name="gregorian_iso")
def gregorian_iso(value):
    """Return machine-readable ISO-8601 Gregorian value for HTML/SEO."""
    return to_gregorian_iso(value)


@register.filter(name="fa_num")
def fa_num(value):
    """Convert Latin digits in value to Persian digits."""
    if value in (None, ""):
        return ""
    return to_farsi_digits(value)
