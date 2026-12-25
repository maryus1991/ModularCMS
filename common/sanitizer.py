"""HTML, SVG, and URL sanitization helpers powered by nh3 and strict XML parsing."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import nh3

ALLOWED_URL_SCHEMES: frozenset[str] = frozenset({"http", "https"})
ALLOWED_URL_SCHEMES_WITH_CONTACT: frozenset[str] = frozenset({"http", "https", "mailto", "tel"})

_ALLOWED_HTML_TAGS: set[str] = {
    "a", "abbr", "b", "blockquote", "br", "caption", "code", "col", "colgroup",
    "div", "em", "figcaption", "figure", "h1", "h2", "h3", "h4", "h5", "h6",
    "hr", "i", "img", "input", "label", "li", "mark", "ol", "p", "pre", "s",
    "span", "strong", "sub", "sup", "table", "tbody", "td", "tfoot", "th",
    "thead", "tr", "u", "ul",
}

_ALLOWED_HTML_ATTRIBUTES: dict[str, set[str]] = {
    "*": {"class", "dir", "lang", "title"},
    "a": {"href", "target"},
    "col": {"span"},
    "colgroup": {"span"},
    "img": {"src", "alt", "width", "height", "loading"},
    "input": {"type", "checked", "disabled"},
    "ol": {"start", "reversed", "type"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan", "scope"},
}

_ALLOWED_SVG_TAGS: frozenset[str] = frozenset({
    "svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline",
    "polygon", "defs", "lineargradient", "radialgradient", "stop", "clippath",
    "title", "desc", "symbol", "use",
})

_DANGEROUS_SVG_ATTRS: frozenset[str] = frozenset({
    "style", "filter", "mask",
})

_URL_SVG_ATTRS: frozenset[str] = frozenset({
    "href", "xlink:href", "src", "formaction", "action",
})


def is_safe_url(
    value: str | None,
    *,
    allow_relative: bool = True,
    allow_mailto_tel: bool = False,
) -> bool:
    """Return True only when ``value`` is a safe URL without dangerous schemes."""
    if not value or not isinstance(value, str):
        return False
    cleaned = value.strip()
    if not cleaned:
        return False
    # Reject ASCII control chars or backslashes used in browser URL confusion
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in cleaned):
        return False
    if "\\" in cleaned:
        return False
    # Protocol-relative URLs (//evil.com) can redirect off-site unexpectedly
    if cleaned.startswith("//"):
        return False

    parsed = urlsplit(cleaned)
    scheme = parsed.scheme.lower()
    if not scheme:
        if not allow_relative:
            return False
        return cleaned.startswith(("/", "#", "?")) or (":" not in cleaned.split("/", 1)[0])

    allowed = ALLOWED_URL_SCHEMES_WITH_CONTACT if allow_mailto_tel else ALLOWED_URL_SCHEMES
    if scheme not in allowed:
        return False
    if scheme in {"http", "https"} and not parsed.netloc:
        return False
    return True


def sanitize_url(
    value: str | None,
    *,
    fallback: str = "#",
    allow_relative: bool = True,
    allow_mailto_tel: bool = False,
) -> str:
    """Return ``value`` stripped if safe, otherwise ``fallback``."""
    if is_safe_url(value, allow_relative=allow_relative, allow_mailto_tel=allow_mailto_tel):
        return value.strip()
    return fallback


def sanitize_html(value: str | None) -> str:
    """Sanitize rich HTML (e.g. CKEditor 5 output) against XSS using nh3."""
    if not value:
        return ""
    return nh3.clean(
        str(value),
        tags=_ALLOWED_HTML_TAGS,
        attributes=_ALLOWED_HTML_ATTRIBUTES,
        url_schemes={"http", "https", "mailto", "tel"},
        link_rel="noopener noreferrer",
        strip_comments=True,
    )


def _strip_ns(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1].lower()
    return tag.lower()


def validate_svg_xml(value: str) -> str | None:
    """Parse SVG strictly as XML and reject active elements, handlers, or external refs."""
    lower = value.lower()
    if "<!doctype" in lower or "<!entity" in lower:
        return "کد SVG نباید شامل تعریف DOCTYPE یا ENTITY باشد."
    try:
        root = ET.fromstring(value)
    except ET.ParseError:
        return "ساختار XML کد SVG نامعتبر است."

    if _strip_ns(root.tag) != "svg":
        return "عنصر ریشه باید تگ <svg> باشد."

    for elem in root.iter():
        tag = _strip_ns(elem.tag)
        if tag not in _ALLOWED_SVG_TAGS:
            return f"تگ غیرمجاز در SVG یافت شد: <{tag}>"
        for attr_name, attr_val in elem.attrib.items():
            clean_attr = _strip_ns(attr_name)
            if clean_attr.startswith("on") or clean_attr in _DANGEROUS_SVG_ATTRS:
                return f"ویژگی غیرامن در SVG یافت شد: {clean_attr}"
            val_stripped = (attr_val or "").strip()
            if clean_attr in _URL_SVG_ATTRS:
                if val_stripped and not val_stripped.startswith("#"):
                    return "ارجاع خارجی در ویژگی‌های URL کد SVG مجاز نیست."
            elif "javascript:" in val_stripped.lower() or "data:" in val_stripped.lower() or "vbscript:" in val_stripped.lower():
                return "مقدار غیرامن در ویژگی SVG یافت شد."
            elif "url(" in val_stripped.lower() and "url(#" not in val_stripped.lower():
                return "ارجاع url() خارجی در SVG مجاز نیست."
    return None
