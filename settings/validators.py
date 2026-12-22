import re
from django.core.exceptions import ValidationError


_DANGEROUS_SVG_PATTERNS = (
    re.compile(r"<\s*script\b", re.IGNORECASE),
    re.compile(r"<\s*foreignObject\b", re.IGNORECASE),
    re.compile(r"<\s*iframe\b", re.IGNORECASE),
    re.compile(r"<\s*object\b", re.IGNORECASE),
    re.compile(r"<\s*embed\b", re.IGNORECASE),
    re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
    re.compile(r"data\s*:\s*text/html", re.IGNORECASE),
)

_SVG_TAG_RE = re.compile(r"^\s*<svg\b[^>]*>.*</svg>\s*$", re.IGNORECASE | re.DOTALL)


def validate_safe_svg(value: str) -> None:
    """Validate that an inline SVG snippet is well-formed and free of active content."""
    if not value or not value.strip():
        return
    text = value.strip()
    if len(text) > 120_000:
        raise ValidationError("حجم کد SVG نباید بیشتر از ۱۲۰ کیلوبایت باشد.")
    if not _SVG_TAG_RE.match(text):
        raise ValidationError("محتوا باید با تگ <svg> شروع و با </svg> پایان یابد.")
    for pattern in _DANGEROUS_SVG_PATTERNS:
        if pattern.search(text):
            raise ValidationError("کد SVG شامل تگ یا ویژگی غیرامن (مانند script یا event handler) است.")


def validate_safe_link_url(value: str) -> None:
    """Allow empty, relative path, http(s), mailto, tel, or anchor URLs; reject javascript:/data:."""
    if not value or not value.strip():
        return
    url = value.strip()
    lower = url.lower()
    if lower.startswith(("javascript:", "vbscript:", "data:")):
        raise ValidationError("آدرس لینک نامعتبر یا غیرامن است.")
