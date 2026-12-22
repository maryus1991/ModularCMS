"""Shared Jalali (Persian) calendar helpers for ModularCMS.

Database columns stay Gregorian (UTC/timezone-aware). Conversion to Jalali
happens strictly in the presentation, form-input, and validation layers using
``django-jalali-suite`` and ``jdatetime``.
"""

from __future__ import annotations

import datetime as dt
import re

import jdatetime
from django.conf import settings
from django.utils import timezone
from jalali_suite.utils import (
    _make_aware,
    normalize_digits,
    to_farsi_digits,
    to_jalali,
    to_jalali_datetime,
)

JALALI_DATE_FORMAT = "%Y/%m/%d"
JALALI_DATETIME_FORMAT = "%Y/%m/%d - %H:%M"

_STRICT_DATE_RE = re.compile(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$")
_STRICT_DATETIME_RE = re.compile(
    r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})"
    r"[T\s]+(\d{1,2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?"
    r"\s*(Z|[+-]\d{2}:?\d{2})?$"
)
_JALALI_YEAR_LIMIT = 1700


def format_jalali_date(value, *, empty: str = "") -> str:
    """Format a date/datetime as numeric Jalali date with Persian digits."""
    if value in (None, ""):
        return empty
    if isinstance(value, str):
        return parse_and_format_start_date(value) or empty
    try:
        jval = to_jalali(value)
    except (TypeError, ValueError):
        return empty
    return to_farsi_digits(jval.strftime(JALALI_DATE_FORMAT))


def format_jalali_datetime(value, *, empty: str = "") -> str:
    """Format a datetime as numeric Jalali datetime with Persian digits.

    Aware datetimes are converted to the active Django time zone
    (``Asia/Tehran``).
    """
    if value in (None, ""):
        return empty
    if isinstance(value, dt.datetime) or isinstance(value, jdatetime.datetime):
        try:
            jval = to_jalali_datetime(value)
        except (TypeError, ValueError):
            return empty
        return to_farsi_digits(jval.strftime(JALALI_DATETIME_FORMAT))
    if isinstance(value, (dt.date, jdatetime.date)):
        return format_jalali_date(value, empty=empty)
    return empty


def to_gregorian_iso(value) -> str:
    """Return machine-readable ISO-8601 Gregorian string for HTML/SEO."""
    if value in (None, ""):
        return ""
    if isinstance(value, jdatetime.datetime):
        value = value.togregorian()
    elif isinstance(value, jdatetime.date):
        value = value.togregorian()
    if isinstance(value, dt.datetime):
        if settings.USE_TZ and timezone.is_aware(value):
            return timezone.localtime(value).isoformat()
        return value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    return ""


def parse_and_format_start_date(value: str | None) -> str:
    """Safely format ``Event.start_date`` (a ``CharField``).

    If the entire string represents a valid Gregorian or Jalali date/datetime
    (with Persian, Arabic, or English digits), return it formatted in numeric
    Jalali with Persian digits. Free-text descriptions and invalid dates are
    returned completely unchanged.
    """
    if not value:
        return ""
    raw = str(value).strip()
    if not raw:
        return ""

    normalized = normalize_digits(raw)

    dt_match = _STRICT_DATETIME_RE.fullmatch(normalized)
    if dt_match:
        year, month, day, hour, minute = (int(dt_match.group(i)) for i in range(1, 6))
        second = int(dt_match.group(6) or 0)
        offset = dt_match.group(8)
        try:
            if year < _JALALI_YEAR_LIMIT:
                jdt = jdatetime.datetime(year, month, day, hour, minute, second)
                if offset:
                    gdt = jdt.togregorian()
                    if offset == "Z":
                        tz = dt.timezone.utc
                    else:
                        sign = -1 if offset[0] == "-" else 1
                        clean_off = offset[1:].replace(":", "")
                        tz = dt.timezone(
                            sign * dt.timedelta(hours=int(clean_off[:2]), minutes=int(clean_off[2:]))
                        )
                    gdt = gdt.replace(tzinfo=tz)
                    return format_jalali_datetime(gdt)
                return to_farsi_digits(jdt.strftime(JALALI_DATETIME_FORMAT))
            gdt = dt.datetime(year, month, day, hour, minute, second)
            if offset:
                if offset == "Z":
                    tz = dt.timezone.utc
                else:
                    sign = -1 if offset[0] == "-" else 1
                    clean_off = offset[1:].replace(":", "")
                    tz = dt.timezone(
                        sign * dt.timedelta(hours=int(clean_off[:2]), minutes=int(clean_off[2:]))
                    )
                gdt = gdt.replace(tzinfo=tz)
            else:
                gdt = _make_aware(gdt)
            return format_jalali_datetime(gdt)
        except ValueError:
            return raw

    d_match = _STRICT_DATE_RE.fullmatch(normalized)
    if d_match:
        year, month, day = (int(d_match.group(i)) for i in range(1, 4))
        try:
            if year < _JALALI_YEAR_LIMIT:
                jdate = jdatetime.date(year, month, day)
                return to_farsi_digits(jdate.strftime(JALALI_DATE_FORMAT))
            gdate = dt.date(year, month, day)
            return format_jalali_date(gdate)
        except ValueError:
            return raw

    return raw


def parse_jalali_date_input(value: str | dt.date | jdatetime.date | None) -> dt.date | None:
    """Parse a Jalali date entered with Persian, Arabic, or English digits.

    Returns a standard Gregorian ``datetime.date`` suitable for storage in
    existing Gregorian DB columns or ISO JSON payloads.
    Raises ``ValueError`` for invalid calendar dates (e.g. non-leap Esfand 30).
    """
    if value in (None, ""):
        return None
    if isinstance(value, jdatetime.datetime):
        return value.date().togregorian()
    if isinstance(value, jdatetime.date):
        return value.togregorian()
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value

    text = normalize_digits(str(value).strip())
    match = _STRICT_DATE_RE.fullmatch(text)
    if not match:
        raise ValueError("فرمت تاریخ باید به صورت YYYY/MM/DD یا YYYY-MM-DD باشد.")

    year, month, day = (int(match.group(i)) for i in range(1, 4))
    if year < _JALALI_YEAR_LIMIT:
        return jdatetime.date(year, month, day).togregorian()
    return dt.date(year, month, day)


def format_json_date_preview(data):
    """Return a copy of JSON/string date values formatted in Jalali for display.

    Never mutates the stored database value.
    """
    if isinstance(data, dict):
        formatted = {}
        for k, v in data.items():
            if isinstance(v, str) and (_STRICT_DATE_RE.fullmatch(normalize_digits(v.strip())) or _STRICT_DATETIME_RE.fullmatch(normalize_digits(v.strip()))):
                formatted[k] = parse_and_format_start_date(v)
            else:
                formatted[k] = v
        return formatted
    if isinstance(data, str):
        return parse_and_format_start_date(data)
    return data
