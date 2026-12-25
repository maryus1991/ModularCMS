from django import template
from django.utils.safestring import mark_safe

from common.sanitizer import sanitize_html, sanitize_url

register = template.Library()


@register.filter(name="sanitize_html")
def sanitize_html_filter(value):
    """Sanitize rich HTML (e.g. CKEditor 5 output) using nh3 allowlist rules."""
    return mark_safe(sanitize_html(value))


@register.filter(name="safe_url")
def safe_url_filter(value):
    """Ensure a dynamic URL uses a safe scheme (http, https, or relative path)."""
    return sanitize_url(value, fallback="#", allow_relative=True, allow_mailto_tel=False)
