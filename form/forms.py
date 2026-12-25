"""Dynamic form generation, Jalali date normalization, and server-side validation helpers.

Does not modify ``FormAnswer.json`` schema or any model definitions.
Dates entered in Jalali (Persian, Arabic, or English digits) are validated
against the Jalali calendar and normalized to standard Gregorian ISO strings
(``YYYY-MM-DD``) for storage.
"""

from __future__ import annotations

import json
import math
import os
import re
import zipfile
from typing import Any

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from PIL import Image, UnidentifiedImageError
from jalali_suite.utils import normalize_digits

from common.sanitizer import sanitize_html
from common.jalali import (
    format_jalali_date,
    parse_jalali_date_input,
    to_gregorian_iso,
)

from .models import FormField

FIELD_TYPE_LABELS: dict[str, str] = dict(FormField.FIELD_TYPES)

ALLOWED_UPLOAD_EXTENSIONS: frozenset[str] = frozenset(
    {".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg", ".webp", ".txt", ".zip"}
)
MAX_UPLOAD_SIZE_BYTES: int = 5 * 1024 * 1024  # 5 MB

_ID_VALUE_RE = re.compile(r"^[A-Za-z0-9_-]{3,50}$")
_DATA_URI_RE = re.compile(r"^data:[^;]+;base64,", re.IGNORECASE)
_TEXT_MAX_LENGTH = 500
_TEXTAREA_MAX_LENGTH = 10000
_MAX_CHECKBOX_ITEMS = 50
_MAX_ZIP_ENTRIES = 200
_MAX_ZIP_UNCOMPRESSED_BYTES = 25 * 1024 * 1024  # 25 MB
_FORBIDDEN_ARCHIVE_EXTS = frozenset({
    ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".php", ".phtml",
    ".py", ".js", ".jsp", ".asp", ".aspx", ".html", ".htm", ".svg",
})
_IMAGE_EXT_TO_FORMAT = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".webp": "WEBP",
}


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


_DATETIME_SPLIT_RE = re.compile(
    r"^(\d{4}[/-]\d{1,2}[/-]\d{1,2})(?:\s*[-T]\s*|\s+)(\d{1,2}):(\d{2})$"
)


def validate_dynamic_date_for_json(raw_value: str, *, required: bool = False) -> str | None:
    """Validate a submitted dynamic ``date`` field (with optional time) and return ISO string.

    Supports both ``۱۴۰۵/۰۱/۰۱`` -> ``YYYY-MM-DD`` and ``۱۴۰۵/۰۱/۰۱ - ۱۴:۳۰`` ->
    ``YYYY-MM-DDTHH:MM:00``. Preserves compatibility with existing ``FormAnswer.json`` structures.
    """
    text = normalize_digits(str(raw_value or "").strip())
    if not text:
        if required:
            raise forms.ValidationError("وارد کردن تاریخ الزامی است.", code="required")
        return None

    dt_match = _DATETIME_SPLIT_RE.fullmatch(text)
    if dt_match:
        date_part, hour_str, minute_str = dt_match.groups()
        hour, minute = int(hour_str), int(minute_str)
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise forms.ValidationError(
                "لطفاً ساعت معتبر بین ۰۰:۰۰ تا ۲۳:۵۹ وارد کنید.", code="invalid_time"
            )
        cleaned_date = JalaliDynamicDateField(required=True).clean(date_part)
        return f"{cleaned_date.isoformat()}T{hour:02d}:{minute:02d}:00"

    field = JalaliDynamicDateField(required=required)
    cleaned_date = field.clean(raw_value)
    return cleaned_date.isoformat() if cleaned_date else None


def _media_url(relative_path: str | None) -> str:
    """Build a media URL without triggering extra storage or DB queries."""
    if not relative_path:
        return ""
    base = (getattr(settings, "MEDIA_URL", "/media/") or "/media/").rstrip("/")
    return f"{base}/{str(relative_path).lstrip('/')}"


def serialize_json_for_script(payload: Any) -> str:
    """Safely serialize JSON for inline ``<script type="application/json">`` tags."""
    raw = json.dumps(payload, ensure_ascii=False)
    return (
        raw.replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def dynamic_field_generator(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Group single-query JOIN rows into canonical form and dynamic field metadata.

    Expects rows returned by ``FormDetailView``'s single ``values()`` query using
    ``FilteredRelation`` joins on active ``fields`` and active ``options``.
    Performs zero SQL queries and preserves every original field and option ID.
    """
    if not rows:
        return None

    first = rows[0]
    form_data: dict[str, Any] = {
        "id": first["id"],
        "name": first["name"],
        "slug": first["slug"],
        "tag": first["tag"] or "",
        "short_description": first["short_description"] or "",
        "description": sanitize_html(first["description"] or ""),
        "_published_at": first.get("published_at"),
        "_finished_at": first.get("finished_at"),
        "complication_time": first["complication_time"] or 0,
        "published_at_fa": format_jalali_date(first.get("published_at")),
        "published_at_iso": to_gregorian_iso(first.get("published_at")),
        "finished_at_fa": format_jalali_date(first.get("finished_at")),
        "finished_at_iso": to_gregorian_iso(first.get("finished_at")),
        "seo_title": first.get("seo_title") or "",
        "seo_description": first.get("seo_description") or "",
        "category": (
            {
                "id": first["category_id"],
                "name": first.get("category__name") or "",
            }
            if first.get("category_id")
            else None
        ),
        "department": (
            {
                "id": first["department_id"],
                "name": first.get("department__name") or "",
            }
            if first.get("department_id")
            else None
        ),
        "event": (
            {
                "id": first["event_id"],
                "name": first.get("event__name") or "",
            }
            if first.get("event_id")
            else None
        ),
    }

    fields_map: dict[int, dict[str, Any]] = {}
    seen_options_by_field: dict[int, set[int]] = {}

    for row in rows:
        field_id = row.get("active_field__id")
        if field_id is None:
            continue

        if field_id not in fields_map:
            field_type = row.get("active_field__field_type") or "text"
            attachment_path = row.get("active_field__file") or ""
            fields_map[field_id] = {
                "id": field_id,
                "name": row.get("active_field__name") or "",
                "type": field_type,
                "type_label": FIELD_TYPE_LABELS.get(field_type, field_type),
                "description": sanitize_html(row.get("active_field__description") or ""),
                "required": bool(row.get("active_field__required")),
                "sort_number": row.get("active_field__sort_number") or 0,
                "attachment_url": _media_url(attachment_path) if attachment_path else "",
                "options": [],
                "settings": {
                    "accept": ",".join(sorted(ALLOWED_UPLOAD_EXTENSIONS))
                    if field_type == "file"
                    else "",
                    "max_size_bytes": MAX_UPLOAD_SIZE_BYTES
                    if field_type == "file"
                    else None,
                    "is_jalali_date": field_type == "date",
                    "multiple": field_type == "checkbox",
                },
            }
            seen_options_by_field[field_id] = set()

        option_id = row.get("active_option__id")
        if option_id is not None and option_id not in seen_options_by_field[field_id]:
            seen_options_by_field[field_id].add(option_id)
            fields_map[field_id]["options"].append(
                {
                    "id": option_id,
                    "name": row.get("active_option__name") or "",
                    "sort_number": row.get("active_option__sort_number") or 0,
                }
            )

    fields_list = sorted(
        fields_map.values(),
        key=lambda item: (item["sort_number"], item["id"]),
    )

    return {
        "form": form_data,
        "fields": fields_list,
    }


def sanitize_upload_filename(raw_name: str) -> str:
    """Return a clean basename safe against directory traversal and control chars."""
    base = os.path.basename((raw_name or "").replace("\\", "/")).strip()
    base = re.sub(r"[\x00-\x1f\x7f]+", "", base)
    return base or "file"


def validate_uploaded_file(uploaded_file) -> tuple[str | None, str | None]:
    """Validate format, filename safety, and size of an uploaded form file.

    Returns ``(safe_filename, error_message)``.
    """
    if uploaded_file is None:
        return None, "هیچ فایلی برای آپلود ارسال نشده است."

    raw_name = getattr(uploaded_file, "name", "") or ""
    if "\x00" in raw_name:
        return None, "نام فایل نامعتبر است."

    safe_name = sanitize_upload_filename(raw_name)
    _, ext = os.path.splitext(safe_name)
    ext = ext.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        allowed_text = "، ".join(sorted(e.lstrip(".") for e in ALLOWED_UPLOAD_EXTENSIONS))
        return None, f"فرمت فایل مجاز نیست. فرمت‌های مجاز: {allowed_text}"

    size = getattr(uploaded_file, "size", 0) or 0
    if size <= 0:
        return None, "فایل انتخاب‌شده خالی است."
    if size > MAX_UPLOAD_SIZE_BYTES:
        max_mb = MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
        return None, f"حجم فایل نباید بیشتر از {max_mb} مگابایت باشد."

    content_error = _validate_uploaded_file_content(uploaded_file, ext)
    if content_error:
        return None, content_error

    return safe_name, None


def _validate_uploaded_file_content(uploaded_file, ext: str) -> str | None:
    """Verify actual file bytes match the declared extension without trusting Content-Type."""
    pos = None
    try:
        pos = uploaded_file.tell()
    except (AttributeError, OSError):
        pos = None

    try:
        uploaded_file.seek(0)
        header = uploaded_file.read(16) or b""
        if ext in _IMAGE_EXT_TO_FORMAT:
            uploaded_file.seek(0)
            try:
                with Image.open(uploaded_file) as img:
                    actual_fmt = (img.format or "").upper()
                    img.verify()
            except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
                return "محتوای فایل تصویر معتبر نیست."
            if actual_fmt != _IMAGE_EXT_TO_FORMAT[ext]:
                return "محتوای واقعی تصویر با پسوند فایل مطابقت ندارد."
        elif ext == ".pdf":
            if not header.startswith(b"%PDF-"):
                return "محتوای فایل PDF معتبر نیست."
        elif ext == ".doc":
            if not header.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
                return "محتوای فایل DOC معتبر نیست."
        elif ext in {".docx", ".zip"}:
            if not header.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
                return "محتوای فایل آرشیو/سند معتبر نیست."
            uploaded_file.seek(0)
            try:
                with zipfile.ZipFile(uploaded_file) as zf:
                    infos = zf.infolist()
                    if len(infos) > _MAX_ZIP_ENTRIES:
                        return "تعداد فایل‌های داخل آرشیو بیش از حد مجاز است."
                    total_uncompressed = 0
                    for info in infos:
                        if info.flag_bits & 0x1:
                            return "آرشیوهای رمزگذاری‌شده مجاز نیستند."
                        total_uncompressed += info.file_size
                        if total_uncompressed > _MAX_ZIP_UNCOMPRESSED_BYTES:
                            return "حجم استخراج‌شده فایل آرشیو بیش از حد مجاز است."
                        inner_name = info.filename.replace("\\", "/")
                        if inner_name.startswith("/") or ".." in inner_name.split("/"):
                            return "مسیر فایل داخل آرشیو نامعتبر است."
                        if ext == ".zip":
                            _, inner_ext = os.path.splitext(inner_name.lower())
                            if inner_ext in _FORBIDDEN_ARCHIVE_EXTS:
                                return "فایل آرشیو حاوی پسوند غیرمجاز است."
                    if ext == ".docx":
                        names = set(zf.namelist())
                        if "[Content_Types].xml" not in names or not any(n.startswith("word/") for n in names):
                            return "ساختار سند DOCX معتبر نیست."
            except zipfile.BadZipFile:
                return "فایل آرشیو/سند آسیب‌دیده یا نامعتبر است."
        elif ext == ".txt":
            uploaded_file.seek(0)
            sample = uploaded_file.read(8192) or b""
            if b"\x00" in sample:
                return "فایل متنی نباید شامل بایت‌های باینری باشد."
            try:
                sample.decode("utf-8")
            except UnicodeDecodeError:
                return "فایل متنی باید با رمزگذاری UTF-8 معتبر باشد."
        return None
    finally:
        try:
            uploaded_file.seek(pos if pos is not None else 0)
        except (AttributeError, OSError):
            pass


def _is_empty_answer(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return False
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, tuple, dict, set)):
        return len(value) == 0
    return False


def _match_option(raw_item: Any, options_by_id: dict[int, str], options_by_name: dict[str, int]) -> tuple[int, str] | None:
    """Resolve an option submitted by either option ID or exact option label."""
    if isinstance(raw_item, bool):
        return None
    if isinstance(raw_item, int):
        if raw_item in options_by_id:
            return raw_item, options_by_id[raw_item]
        return None
    if isinstance(raw_item, str):
        cleaned = raw_item.strip()
        if cleaned.isdigit():
            opt_id = int(cleaned)
            if opt_id in options_by_id:
                return opt_id, options_by_id[opt_id]
        if cleaned in options_by_name:
            opt_id = options_by_name[cleaned]
            return opt_id, options_by_id[opt_id]
    return None


def validate_dynamic_submission(
    fields: list[dict[str, Any]],
    raw_answers: Any,
    *,
    uploaded_file_field_ids: set[int] | None = None,
) -> tuple[dict[int, dict[str, Any]], dict[str, str]]:
    """Validate submitted answers strictly against the form's active field definitions.

    Returns ``(cleaned_by_field_id, errors_by_field_key)``.
    Each entry in ``cleaned_by_field_id`` contains:
    ``{"value": ..., "description": ..., "field_type": ..., "file_answer_id": int | None}``.
    """
    errors: dict[str, str] = {}
    cleaned: dict[int, dict[str, Any]] = {}

    if not isinstance(raw_answers, dict):
        return {}, {"__all__": "ساختار پاسخ‌ها باید یک آبجکت JSON معتبر باشد."}

    fields_by_id = {f["id"]: f for f in fields}

    # Reject unknown or cross-form field IDs
    for raw_key in raw_answers.keys():
        key_str = str(raw_key)
        if not key_str.isdigit() or int(key_str) not in fields_by_id:
            errors[key_str] = "این فیلد نامعتبر است یا متعلق به این فرم نیست."

    if errors:
        return {}, errors

    for field in fields:
        fid = field["id"]
        f_key = str(fid)
        f_type = field["type"]
        required = bool(field["required"])
        f_name = field["name"]
        raw_val = raw_answers.get(f_key, raw_answers.get(fid))

        if f_type == "file" and uploaded_file_field_ids and fid in uploaded_file_field_ids:
            # Binary file was received directly in this same multipart request.
            continue

        if _is_empty_answer(raw_val):
            if required:
                errors[f_key] = f"تکمیل فیلد «{f_name}» الزامی است."
            continue

        if f_type == "text":
            if not isinstance(raw_val, str):
                errors[f_key] = f"مقدار فیلد «{f_name}» باید متن باشد."
                continue
            text_val = raw_val.strip()
            if len(text_val) > _TEXT_MAX_LENGTH:
                errors[f_key] = f"طول متن فیلد «{f_name}» بیش از حد مجاز است."
                continue
            cleaned[fid] = {
                "value": text_val,
                "description": text_val,
                "field_type": f_type,
                "file_answer_id": None,
            }

        elif f_type == "textarea":
            if not isinstance(raw_val, str):
                errors[f_key] = f"مقدار فیلد «{f_name}» باید متن باشد."
                continue
            text_val = raw_val.strip()
            if len(text_val) > _TEXTAREA_MAX_LENGTH:
                errors[f_key] = f"طول متن فیلد «{f_name}» بیش از حد مجاز است."
                continue
            cleaned[fid] = {
                "value": text_val,
                "description": text_val,
                "field_type": f_type,
                "file_answer_id": None,
            }

        elif f_type == "number":
            if isinstance(raw_val, bool):
                errors[f_key] = f"مقدار فیلد «{f_name}» باید عدد معتبر باشد."
                continue
            if isinstance(raw_val, (int, float)):
                num_val = raw_val
            elif isinstance(raw_val, str):
                norm = normalize_digits(raw_val.strip()).replace(",", "")
                try:
                    num_val = int(norm) if re.fullmatch(r"[+-]?\d+", norm) else float(norm)
                except ValueError:
                    errors[f_key] = f"مقدار فیلد «{f_name}» باید عدد معتبر باشد."
                    continue
            else:
                errors[f_key] = f"مقدار فیلد «{f_name}» باید عدد معتبر باشد."
                continue
            if isinstance(num_val, float) and not math.isfinite(num_val):
                errors[f_key] = f"مقدار فیلد «{f_name}» نامعتبر است."
                continue
            cleaned[fid] = {
                "value": num_val,
                "description": str(num_val),
                "field_type": f_type,
                "file_answer_id": None,
            }

        elif f_type == "email":
            if not isinstance(raw_val, str):
                errors[f_key] = f"ایمیل واردشده برای «{f_name}» نامعتبر است."
                continue
            email_val = normalize_digits(raw_val.strip())
            try:
                validate_email(email_val)
            except DjangoValidationError:
                errors[f_key] = f"لطفاً یک نشانی ایمیل معتبر برای «{f_name}» وارد کنید."
                continue
            cleaned[fid] = {
                "value": email_val,
                "description": email_val,
                "field_type": f_type,
                "file_answer_id": None,
            }

        elif f_type == "ID":
            if isinstance(raw_val, bool) or not isinstance(raw_val, (str, int)):
                errors[f_key] = f"شناسه واردشده برای «{f_name}» نامعتبر است."
                continue
            id_val = normalize_digits(str(raw_val).strip())
            if not _ID_VALUE_RE.fullmatch(id_val):
                errors[f_key] = f"«{f_name}» باید بین ۳ تا ۵۰ کاراکتر عددی یا حرفی معتبر باشد."
                continue
            cleaned[fid] = {
                "value": id_val,
                "description": id_val,
                "field_type": f_type,
                "file_answer_id": None,
            }

        elif f_type == "date":
            if not isinstance(raw_val, str):
                errors[f_key] = f"تاریخ واردشده برای «{f_name}» نامعتبر است."
                continue
            try:
                iso_date = validate_dynamic_date_for_json(raw_val, required=required)
            except forms.ValidationError as exc:
                errors[f_key] = exc.messages[0] if exc.messages else "تاریخ واردشده نامعتبر است."
                continue
            if iso_date:
                cleaned[fid] = {
                    "value": iso_date,
                    "description": iso_date,
                    "field_type": f_type,
                    "file_answer_id": None,
                }

        elif f_type == "select":
            options_by_id = {o["id"]: o["name"] for o in field["options"]}
            options_by_name = {o["name"]: o["id"] for o in field["options"]}
            matched = _match_option(raw_val, options_by_id, options_by_name)
            if not matched:
                errors[f_key] = f"گزینه انتخاب‌شده برای «{f_name}» معتبر نیست."
                continue
            _, label = matched
            cleaned[fid] = {
                "value": label,
                "description": label,
                "field_type": f_type,
                "file_answer_id": None,
            }

        elif f_type == "checkbox":
            options_by_id = {o["id"]: o["name"] for o in field["options"]}
            options_by_name = {o["name"]: o["id"] for o in field["options"]}
            if not options_by_id and isinstance(raw_val, bool):
                cleaned[fid] = {
                    "value": raw_val,
                    "description": "بله" if raw_val else "خیر",
                    "field_type": f_type,
                    "file_answer_id": None,
                }
                continue
            if not isinstance(raw_val, list):
                errors[f_key] = f"پاسخ فیلد چندانتخابی «{f_name}» باید یک لیست باشد."
                continue
            if len(raw_val) > _MAX_CHECKBOX_ITEMS:
                errors[f_key] = f"تعداد گزینه‌های انتخاب‌شده برای «{f_name}» بیش از حد مجاز است."
                continue
            labels: list[str] = []
            seen_ids: set[int] = set()
            invalid_item = False
            for item in raw_val:
                matched = _match_option(item, options_by_id, options_by_name)
                if not matched:
                    invalid_item = True
                    break
                opt_id, label = matched
                if opt_id not in seen_ids:
                    seen_ids.add(opt_id)
                    labels.append(label)
            if invalid_item:
                errors[f_key] = f"یک یا چند گزینه انتخاب‌شده برای «{f_name}» معتبر نیست."
                continue
            if required and not labels:
                errors[f_key] = f"حداقل یک گزینه برای «{f_name}» انتخاب کنید."
                continue
            cleaned[fid] = {
                "value": labels,
                "description": "، ".join(labels),
                "field_type": f_type,
                "file_answer_id": None,
            }

        elif f_type == "file":
            if isinstance(raw_val, dict) and raw_val.get("pending"):
                if required:
                    errors[f_key] = f"لطفاً فایل «{f_name}» را مجدداً انتخاب کنید تا همراه فرم ارسال شود."
                continue
            if isinstance(raw_val, str) and _DATA_URI_RE.match(raw_val.strip()):
                errors[f_key] = "ارسال فایل به صورت Base64 مجاز نیست؛ لطفاً از مسیر آپلود فایل استفاده کنید."
                continue
            answer_id: int | None = None
            file_path = ""
            if isinstance(raw_val, dict):
                raw_aid = raw_val.get("answer_id")
                if isinstance(raw_aid, bool) or not str(raw_aid or "").isdigit():
                    errors[f_key] = f"شناسه فایل آپلودشده برای «{f_name}» نامعتبر است."
                    continue
                answer_id = int(raw_aid)
                file_path = ""  # Must be resolved strictly from database ownership check
            elif isinstance(raw_val, int) and not isinstance(raw_val, bool):
                answer_id = raw_val
            elif isinstance(raw_val, str) and raw_val.strip().isdigit():
                answer_id = int(raw_val.strip())
            else:
                errors[f_key] = f"اطلاعات فایل برای «{f_name}» نامعتبر است."
                continue

            cleaned[fid] = {
                "value": {"answer_id": answer_id, "file_path": file_path},
                "description": file_path or f"فایل پیوست #{answer_id}",
                "field_type": f_type,
                "file_answer_id": answer_id,
            }

        else:
            errors[f_key] = f"نوع فیلد «{f_type}» پشتیبانی نمی‌شود."

    return cleaned, errors
