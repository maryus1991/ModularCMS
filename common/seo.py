"""Centralized technical SEO, Canonical URL, Robots, Open Graph, and JSON-LD builder.

Design guarantees:
- Reuses cached Site and Social Media settings snapshots (0 extra SQL queries).
- Trusts only Site.canonical_base_url or Django-validated request.get_host() (ALLOWED_HOSTS).
- Never reads HTTP_X_FORWARDED_PROTO directly; delegates proxy scheme resolution to Django.
- Strips tracking query parameters and non-indexable query strings while preserving ?page=N (N > 1).
- Serializes JSON-LD safely with HTML-breaking characters escaped (matching django.utils.html.json_script).
- Never fabricates missing authors, dates, endDate, eventStatus, attendance mode, or contact info.
- Never exposes inactive/deleted content, FormAnswer records, user submissions, or private files.
"""

from __future__ import annotations

import html
import json
import re
from urllib.parse import urlencode, urlsplit

from django.core.exceptions import DisallowedHost
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.safestring import SafeString, mark_safe
from jalali_suite.utils import normalize_digits

from .jalali import (
    _STRICT_DATE_RE,
    _STRICT_DATETIME_RE,
    parse_jalali_date_input,
    parse_jalali_datetime_input,
    to_gregorian_iso,
)
from .sanitizer import is_safe_url, sanitize_html

VALID_POST_SCHEMA_TYPES: frozenset[str] = frozenset({"Article", "BlogPosting", "NewsArticle"})
VALID_TWITTER_CARDS: frozenset[str] = frozenset({"summary", "summary_large_image"})

_JSON_LD_ESCAPES = {
    ord(">"): "\\u003E",
    ord("<"): "\\u003C",
    ord("&"): "\\u0026",
}

_TRACKING_PARAM_EXACT: frozenset[str] = frozenset(
    {
        "fbclid",
        "gclid",
        "yclid",
        "msclkid",
        "dclid",
        "twclid",
        "igshid",
        "mc_cid",
        "mc_eid",
        "ref",
        "_ga",
        "_gl",
    }
)
_TRACKING_PARAM_PREFIXES: tuple[str, ...] = ("utm_", "hsa_", "pk_")

_MAX_SNIPPET_RE = re.compile(r"^max-snippet:\s*(-?\d+)$", re.IGNORECASE)
_MAX_VIDEO_RE = re.compile(r"^max-video-preview:\s*(-?\d+)$", re.IGNORECASE)
_MAX_IMAGE_RE = re.compile(r"^max-image-preview:\s*(none|standard|large)$", re.IGNORECASE)


def _clean_text(value: str | None, *, max_len: int | None = None) -> str:
    """Convert raw text or HTML into sanitized single-line plain text."""
    if not value:
        return ""
    stripped = strip_tags(sanitize_html(str(value)))
    cleaned = " ".join(html.unescape(stripped).split())
    if max_len and len(cleaned) > max_len:
        return cleaned[:max_len].rstrip() + "…"
    return cleaned


def _compact_dict(data: dict) -> dict:
    """Drop None, empty string, and empty list/dict values from Schema.org payloads."""
    return {
        key: value
        for key, value in data.items()
        if value not in (None, "", [], {})
    }


def serialize_json_ld(payload: dict) -> SafeString:
    """Safely serialize JSON-LD for embedding inside <script type="application/ld+json">."""
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).translate(
        _JSON_LD_ESCAPES
    )
    return mark_safe(serialized)


def language_to_og_locale(lang_tag: str | None) -> str:
    """Convert BCP-47 language tag (e.g. fa-IR) to Open Graph locale (fa_IR)."""
    cleaned = (lang_tag or "fa-IR").strip()
    if "-" in cleaned:
        parts = cleaned.split("-", 1)
        return f"{parts[0].lower()}_{parts[1].upper()}"
    if cleaned.lower() == "fa":
        return "fa_IR"
    if cleaned.lower() == "en":
        return "en_US"
    return cleaned


def normalize_robots_directive(raw: str | None, fallback: str = "index, follow, max-image-preview:large") -> str:
    """Validate and normalize robots directives against supported SEO tokens."""
    source = (raw or fallback).strip()
    normalized: list[str] = []
    seen: set[str] = set()

    for part in source.split(","):
        token = part.strip().lower()
        if not token:
            continue
        if token in {"index", "noindex", "follow", "nofollow"}:
            # Prevent contradictory index/noindex or follow/nofollow pairs.
            if token == "noindex" and "index" in seen:
                normalized = [t for t in normalized if t != "index"]
                seen.discard("index")
            elif token == "index" and "noindex" in seen:
                continue
            elif token == "nofollow" and "follow" in seen:
                normalized = [t for t in normalized if t != "follow"]
                seen.discard("follow")
            elif token == "follow" and "nofollow" in seen:
                continue
            if token not in seen:
                normalized.append(token)
                seen.add(token)
            continue
        if m := _MAX_SNIPPET_RE.fullmatch(token):
            canonical = f"max-snippet:{m.group(1)}"
            if "max-snippet" not in seen:
                normalized.append(canonical)
                seen.add("max-snippet")
            continue
        if m := _MAX_IMAGE_RE.fullmatch(token):
            canonical = f"max-image-preview:{m.group(1).lower()}"
            if "max-image-preview" not in seen:
                normalized.append(canonical)
                seen.add("max-image-preview")
            continue
        if m := _MAX_VIDEO_RE.fullmatch(token):
            canonical = f"max-video-preview:{m.group(1)}"
            if "max-video-preview" not in seen:
                normalized.append(canonical)
                seen.add("max-video-preview")

    return ", ".join(normalized) if normalized else fallback


def is_robots_indexable(robots_content: str) -> bool:
    """Return True when robots meta content allows indexing."""
    tokens = {part.strip().lower() for part in (robots_content or "").split(",") if part.strip()}
    return "noindex" not in tokens


def resolve_robots_content(
    page_type: str,
    site_settings: dict,
    *,
    robots_override: str | None = None,
) -> str:
    """Determine robots meta content for a given page type according to site SEO policy."""
    # Authentication and admin views are ALWAYS non-indexable, even if global SEO is off.
    if page_type in {"login", "admin"}:
        return "noindex, nofollow"
    if not site_settings.get("seo_enabled", True):
        return ""
    if robots_override is not None:
        return normalize_robots_directive(robots_override)
    if page_type == "form_detail":
        return normalize_robots_directive(
            site_settings.get("form_detail_robots_policy"),
            fallback="noindex, follow",
        )
    return normalize_robots_directive(
        site_settings.get("default_robots_policy"),
        fallback="index, follow, max-image-preview:large",
    )


def resolve_canonical_origin(request, site_settings: dict) -> str | None:
    """Return a trusted origin (scheme://host[:port]) with zero trailing slash, or None if untrusted."""
    force_https = bool(site_settings.get("force_https_canonical", False))
    configured = (site_settings.get("canonical_base_url") or "").strip()

    if configured and is_safe_url(configured, allow_relative=False, allow_mailto_tel=False):
        parsed = urlsplit(configured)
        if (
            parsed.scheme.lower() in {"http", "https"}
            and parsed.netloc
            and parsed.username is None
            and parsed.password is None
            and parsed.path in {"", "/"}
            and not parsed.query
            and not parsed.fragment
        ):
            scheme = "https" if force_https else parsed.scheme.lower()
            return f"{scheme}://{parsed.netloc}"

    try:
        host = request.get_host()
    except DisallowedHost:
        return None

    if not host or any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in host):
        return None
    if "/" in host or "\\" in host or "@" in host:
        return None

    req_scheme = (getattr(request, "scheme", "http") or "http").lower()
    if req_scheme not in {"http", "https"}:
        req_scheme = "http"
    scheme = "https" if force_https else req_scheme
    return f"{scheme}://{host}"


def build_absolute_url(origin: str | None, path_or_url: str | None) -> str:
    """Resolve a path or URL to a safe absolute URL using a trusted canonical origin."""
    raw = (path_or_url or "").strip()
    if not raw:
        return ""
    if raw.startswith(("http://", "https://")):
        return raw if is_safe_url(raw, allow_relative=False, allow_mailto_tel=False) else ""
    if not origin or raw.startswith("//") or not raw.startswith("/"):
        return ""
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in raw) or "\\" in raw:
        return ""
    return f"{origin}{raw}"


def is_tracking_param(name: str) -> bool:
    """Return True if a query parameter key is a known analytics/tracking parameter."""
    lower = name.lower()
    return lower in _TRACKING_PARAM_EXACT or lower.startswith(_TRACKING_PARAM_PREFIXES)


def build_canonical_url(
    origin: str | None,
    route_name: str,
    *,
    route_kwargs: dict | None = None,
    page_number: int | None = None,
) -> str:
    """Build a normalized absolute canonical URL via reverse(), stripping non-canonical params."""
    if not origin:
        return ""
    path = reverse(route_name, kwargs=route_kwargs or {})
    path = re.sub(r"/{2,}", "/", path)
    if not path.startswith("/"):
        path = f"/{path}"
    query = ""
    if page_number is not None and page_number > 1:
        query = f"?{urlencode({'page': page_number})}"
    return f"{origin}{path}{query}"


def parse_event_start_date_iso(raw_value: str | None) -> str:
    """Parse Event.start_date into a strict ISO-8601 date/datetime when safely parseable.

    Supports Jalali and Gregorian dates/datetimes in Persian, Arabic, or English digits.
    Returns empty string for free-form text or invalid calendar dates so invalid
    values are never emitted as Schema.org startDate.
    """
    if not raw_value:
        return ""
    normalized = normalize_digits(str(raw_value).strip())
    if not normalized:
        return ""

    if _STRICT_DATETIME_RE.fullmatch(normalized):
        try:
            parsed_dt = parse_jalali_datetime_input(normalized)
        except ValueError:
            return ""
        if parsed_dt is None:
            return ""
        return timezone.localtime(parsed_dt).isoformat() if timezone.is_aware(parsed_dt) else parsed_dt.isoformat()

    if _STRICT_DATE_RE.fullmatch(normalized):
        try:
            parsed_date = parse_jalali_date_input(normalized)
        except ValueError:
            return ""
        return parsed_date.isoformat() if parsed_date else ""

    return ""


def _resolve_same_as(site_settings: dict, social_media: dict | None) -> list[str]:
    configured = site_settings.get("organization_same_as_list") or []
    source = configured if configured else [
        item.get("url", "")
        for item in (social_media or {}).get("items", [])
    ]
    result: list[str] = []
    seen: set[str] = set()
    for raw in source:
        url = (raw or "").strip()
        if not url or url in seen:
            continue
        if is_safe_url(url, allow_relative=False, allow_mailto_tel=False):
            result.append(url)
            seen.add(url)
    return result


def _build_image_object(
    origin: str | None,
    raw_url: str | None,
    *,
    caption: str = "",
    node_id: str = "",
) -> dict | None:
    """Build a Schema.org ImageObject dict from a safe URL without extra queries."""
    abs_url = build_absolute_url(origin, raw_url)
    if not abs_url:
        return None
    return _compact_dict(
        {
            "@type": "ImageObject",
            "@id": node_id,
            "url": abs_url,
            "contentUrl": abs_url,
            "caption": _clean_text(caption),
        }
    )


def _split_keywords(*sources: str | None) -> list[str]:
    """Split comma/Persian-comma separated keyword/tag strings into unique clean tokens."""
    items: list[str] = []
    seen: set[str] = set()
    for raw in sources:
        if not raw:
            continue
        for part in re.split(r"[,،]+", str(raw)):
            token = _clean_text(part)
            if not token:
                continue
            key = token.lower()
            if key in seen:
                continue
            seen.add(key)
            items.append(token)
    return items


def _build_organization_node(
    origin: str | None,
    site_settings: dict,
    social_media: dict | None,
    *,
    minimal: bool = False,
) -> dict:
    org_name = _clean_text(site_settings.get("organization_name") or site_settings.get("name"))
    brand_title = _clean_text(site_settings.get("brand_title"))
    alternate_name = brand_title if brand_title and brand_title != org_name else ""
    org_url_raw = (site_settings.get("organization_url") or "").strip()
    if org_url_raw and is_safe_url(org_url_raw, allow_relative=False, allow_mailto_tel=False):
        parsed = urlsplit(org_url_raw)
        scheme = "https" if site_settings.get("force_https_canonical") else parsed.scheme.lower()
        org_url = (
            f"{scheme}://{parsed.netloc}/"
            if parsed.path in {"", "/"}
            else f"{scheme}://{parsed.netloc}{parsed.path}"
        )
    else:
        org_url = f"{origin}/" if origin else ""

    logo_obj = _build_image_object(
        origin,
        site_settings.get("organization_logo_url") or site_settings.get("logo_url"),
        caption=site_settings.get("logo_alt") or org_name,
        node_id=f"{origin}/#logo" if origin else "",
    )

    node: dict = {
        "@type": "Organization",
        "@id": f"{origin}/#organization" if origin else "",
        "name": org_name,
        "alternateName": alternate_name,
        "url": org_url,
        "logo": logo_obj,
        "image": {"@id": logo_obj["@id"]} if logo_obj and logo_obj.get("@id") else "",
    }
    if not minimal:
        org_desc = _clean_text(
            site_settings.get("organization_description")
            or site_settings.get("seo_description")
            or site_settings.get("short_description")
        )
        node["description"] = org_desc
        same_as = _resolve_same_as(site_settings, social_media)
        if same_as:
            node["sameAs"] = same_as

        phone = _clean_text(site_settings.get("organization_contact_phone"))
        email = _clean_text(site_settings.get("organization_contact_email"))
        if phone or email:
            contact_type = _clean_text(site_settings.get("organization_contact_type")) or "customer service"
            node["contactPoint"] = _compact_dict(
                {
                    "@type": "ContactPoint",
                    "contactType": contact_type,
                    "telephone": phone,
                    "email": email,
                }
            )
    return _compact_dict(node)


def _build_website_node(origin: str | None, site_settings: dict, lang: str) -> dict:
    name = _clean_text(site_settings.get("name"))
    brand_title = _clean_text(site_settings.get("brand_title"))
    return _compact_dict(
        {
            "@type": "WebSite",
            "@id": f"{origin}/#website" if origin else "",
            "url": f"{origin}/" if origin else "",
            "name": name,
            "alternateName": brand_title if brand_title and brand_title != name else "",
            "description": _clean_text(
                site_settings.get("seo_description") or site_settings.get("short_description")
            ),
            "inLanguage": lang,
            "publisher": {"@id": f"{origin}/#organization"} if origin else "",
        }
    )


def _build_breadcrumb_node(page_url: str, breadcrumbs: list[tuple[str, str]]) -> dict | None:
    elements = []
    seen_urls: set[str] = set()
    for raw_name, raw_url in breadcrumbs:
        name = _clean_text(raw_name)
        url = (raw_url or "").strip()
        if not name or not url or url in seen_urls:
            continue
        seen_urls.add(url)
        elements.append(
            {
                "@type": "ListItem",
                "position": len(elements) + 1,
                "name": name,
                "item": url,
            }
        )
    if len(elements) < 2:
        return None
    return _compact_dict(
        {
            "@type": "BreadcrumbList",
            "@id": f"{page_url}#breadcrumb" if page_url else "",
            "itemListElement": elements,
        }
    )


def _build_item_list_node(
    *,
    node_id: str = "",
    name: str = "",
    list_items: list[tuple[str, str]] | None = None,
    rich_items: list[dict] | None = None,
) -> dict | None:
    elements = []
    if rich_items:
        for raw_item in rich_items:
            if not isinstance(raw_item, dict):
                continue
            item_url = (raw_item.get("url") or "").strip()
            item_name = _clean_text(raw_item.get("name") or raw_item.get("headline"))
            if not item_url or not item_name:
                continue
            entry: dict = {
                "@type": "ListItem",
                "position": len(elements) + 1,
                "name": item_name,
                "url": item_url,
            }
            item_type = (raw_item.get("@type") or "").strip()
            if item_type:
                entry["item"] = _compact_dict(
                    {
                        **raw_item,
                        "name": item_name,
                        "url": item_url,
                    }
                )
            elements.append(entry)
    elif list_items:
        for raw_name, raw_url in list_items:
            item_name = _clean_text(raw_name)
            item_url = (raw_url or "").strip()
            if not item_name or not item_url:
                continue
            elements.append(
                {
                    "@type": "ListItem",
                    "position": len(elements) + 1,
                    "name": item_name,
                    "url": item_url,
                }
            )
    if not elements:
        return None
    return _compact_dict(
        {
            "@type": "ItemList",
            "@id": node_id,
            "name": _clean_text(name),
            "numberOfItems": len(elements),
            "itemListElement": elements,
        }
    )


def _build_collection_graph(
    *,
    origin: str | None,
    site_settings: dict,
    social_media: dict | None,
    lang: str,
    page_url: str,
    title: str,
    description: str,
    abs_image: str,
    list_items: list[tuple[str, str]],
    rich_items: list[dict],
    breadcrumbs: list[tuple[str, str]],
    about_name: str = "",
) -> dict:
    org_node = _build_organization_node(origin, site_settings, social_media, minimal=False)
    website_node = _build_website_node(origin, site_settings, lang)
    item_list_node = _build_item_list_node(
        node_id=f"{page_url}#itemlist" if page_url else "",
        name=title,
        list_items=list_items,
        rich_items=rich_items,
    ) or {
        "@type": "ItemList",
        "numberOfItems": 0,
        "itemListElement": [],
    }

    collection_node = _compact_dict(
        {
            "@type": "CollectionPage",
            "@id": f"{page_url}#webpage" if page_url else "",
            "url": page_url,
            "name": _clean_text(title),
            "description": _clean_text(description),
            "inLanguage": lang,
            "isPartOf": {"@id": f"{origin}/#website"} if origin else "",
            "publisher": {"@id": f"{origin}/#organization"} if origin else "",
            "about": (
                {"@type": "Thing", "name": _clean_text(about_name)}
                if about_name
                else ({"@id": f"{origin}/#organization"} if origin else "")
            ),
            "primaryImageOfPage": _build_image_object(origin, abs_image, caption=title),
            "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            "mainEntity": item_list_node,
        }
    )

    graph = [org_node, website_node, collection_node]
    if bc := _build_breadcrumb_node(page_url, breadcrumbs):
        graph.append(bc)
    return {"@context": "https://schema.org", "@graph": graph}


def build_non_indexable_seo(title: str = "") -> dict:
    """Return minimal SEO metadata context for login/admin pages (always noindex, nofollow)."""
    return {
        "enabled": False,
        "robots": "noindex, nofollow",
        "canonical_url": "",
        "is_indexable": False,
        "title": _clean_text(title),
        "description": "",
        "og": {},
        "twitter": {},
        "json_ld_script": "",
    }


def build_page_seo(
    request,
    *,
    page_type: str,
    site_settings: dict,
    social_media: dict | None = None,
    title: str = "",
    description: str = "",
    image_url: str = "",
    route_name: str | None = None,
    route_kwargs: dict | None = None,
    page_number: int | None = None,
    robots_override: str | None = None,
    breadcrumbs: list[tuple[str, str]] | None = None,
    list_items: list[tuple[str, str]] | None = None,
    rich_items: list[dict] | None = None,
    about_name: str = "",
    home_sections: dict | None = None,
    post=None,
    department=None,
    department_extra: dict | None = None,
    event=None,
    event_extra: dict | None = None,
    form_obj: dict | None = None,
) -> dict:
    """Build complete SEO, canonical, robots, OG, Twitter, and JSON-LD context for a view."""
    if page_type in {"login", "admin"}:
        return build_non_indexable_seo(title=title)

    seo_enabled = bool(site_settings.get("seo_enabled", True))
    if not seo_enabled:
        return {
            "enabled": False,
            "robots": "",
            "canonical_url": "",
            "is_indexable": False,
            "title": _clean_text(title or site_settings.get("seo_title") or site_settings.get("name")),
            "description": "",
            "og": {},
            "twitter": {},
            "json_ld_script": "",
        }

    is_get = request.method == "GET"
    robots = resolve_robots_content(page_type, site_settings, robots_override=robots_override)
    indexable = is_robots_indexable(robots)
    origin = resolve_canonical_origin(request, site_settings) if is_get else None

    canonical_url = ""
    if is_get and indexable and route_name:
        canonical_url = build_canonical_url(
            origin,
            route_name,
            route_kwargs=route_kwargs,
            page_number=page_number,
        )

    # Distinct absolute page URL used for og:url and JSON-LD even on noindex GET pages (e.g. form detail).
    page_url = canonical_url or (
        build_canonical_url(origin, route_name, route_kwargs=route_kwargs, page_number=page_number)
        if is_get and route_name
        else ""
    )

    clean_title = _clean_text(title or site_settings.get("seo_title") or site_settings.get("name"))
    clean_description = _clean_text(
        description or site_settings.get("seo_description") or site_settings.get("short_description")
    )

    raw_image = image_url or site_settings.get("default_og_image_url") or site_settings.get("logo_url")
    abs_image = build_absolute_url(origin, raw_image) if is_get else ""

    lang = (site_settings.get("default_language") or "fa-IR").strip()
    og_type = "article" if page_type == "post_detail" else "website"
    site_name = _clean_text(site_settings.get("organization_name") or site_settings.get("name"))

    og = {}
    twitter = {}
    if is_get:
        og = _compact_dict(
            {
                "type": og_type,
                "title": clean_title,
                "description": clean_description,
                "url": page_url,
                "image": abs_image,
                "site_name": site_name,
                "locale": language_to_og_locale(lang),
            }
        )
        configured_card = (site_settings.get("default_twitter_card") or "summary_large_image").strip()
        if configured_card not in VALID_TWITTER_CARDS:
            configured_card = "summary_large_image"
        twitter_card = configured_card if abs_image else "summary"
        twitter = _compact_dict(
            {
                "card": twitter_card,
                "title": clean_title,
                "description": clean_description,
                "image": abs_image,
            }
        )

    json_ld_script: SafeString | str = ""
    if is_get and site_settings.get("structured_data_enabled", True) and origin:
        payload = _build_structured_data(
            origin=origin,
            page_type=page_type,
            site_settings=site_settings,
            social_media=social_media,
            lang=lang,
            page_url=page_url,
            title=clean_title,
            description=clean_description,
            abs_image=abs_image,
            breadcrumbs=breadcrumbs or [],
            list_items=list_items or [],
            rich_items=rich_items or [],
            about_name=about_name,
            home_sections=home_sections or {},
            post=post,
            department=department,
            department_extra=department_extra or {},
            event=event,
            event_extra=event_extra or {},
            form_obj=form_obj,
        )
        if payload:
            json_ld_script = serialize_json_ld(payload)

    return {
        "enabled": True,
        "robots": robots,
        "canonical_url": canonical_url,
        "is_indexable": indexable,
        "title": clean_title,
        "description": clean_description,
        "og": og,
        "twitter": twitter,
        "json_ld_script": json_ld_script,
    }


def _build_structured_data(
    *,
    origin: str,
    page_type: str,
    site_settings: dict,
    social_media: dict | None,
    lang: str,
    page_url: str,
    title: str,
    description: str,
    abs_image: str,
    breadcrumbs: list[tuple[str, str]],
    list_items: list[tuple[str, str]],
    rich_items: list[dict],
    about_name: str,
    home_sections: dict,
    post=None,
    department=None,
    department_extra: dict | None = None,
    event=None,
    event_extra: dict | None = None,
    form_obj: dict | None = None,
) -> dict | None:
    if page_type == "home":
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=False)
        website_node = _build_website_node(origin, site_settings, lang)
        has_part: list[dict] = []
        extra_nodes: list[dict] = []
        section_specs = (
            ("posts", "latest-posts", "آخرین اخبار و مقالات"),
            ("departments", "departments", "معاونت‌ها"),
            ("events", "events", "رویدادها"),
            ("forms", "forms", "فرم‌های فعال"),
        )
        for key, anchor, sec_name in section_specs:
            sec_items = home_sections.get(key) or []
            item_list = _build_item_list_node(
                node_id=f"{origin}/#{anchor}",
                name=sec_name,
                rich_items=sec_items,
            )
            if item_list:
                extra_nodes.append(item_list)
                has_part.append({"@id": item_list["@id"]})

        webpage_node = _compact_dict(
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage" if page_url else "",
                "url": page_url,
                "name": title,
                "description": description,
                "inLanguage": lang,
                "isPartOf": {"@id": f"{origin}/#website"},
                "about": {"@id": f"{origin}/#organization"},
                "primaryImageOfPage": _build_image_object(origin, abs_image, caption=title),
                "hasPart": has_part,
            }
        )
        return {"@context": "https://schema.org", "@graph": [org_node, website_node, webpage_node, *extra_nodes]}

    if page_type == "post_detail" and post is not None:
        schema_type = post.schema_type if post.schema_type in VALID_POST_SCHEMA_TYPES else "BlogPosting"
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=False)
        website_node = _build_website_node(origin, site_settings, lang)
        body_text = _clean_text(post.description, max_len=5000)
        word_count = len(_clean_text(post.description).split()) if post.description else 0
        image_caption = post.image_alt or post.logo_alt or post.name
        image_obj = _build_image_object(origin, abs_image, caption=image_caption)
        thumb_url = build_absolute_url(
            origin,
            post.logo.url if getattr(post, "logo", None) and post.logo.name else "",
        )
        keywords = _split_keywords(post.focus_keyword, post.tag)
        about_org = None
        if post.department_id and getattr(post, "department", None):
            dept_url = build_canonical_url(
                origin, "department:detail", route_kwargs={"pk": post.department_id}
            )
            about_org = _compact_dict(
                {
                    "@type": "Organization",
                    "name": _clean_text(post.department.name),
                    "url": dept_url,
                }
            )
        file_media = None
        if getattr(post, "file", None) and post.file.name:
            try:
                file_abs = build_absolute_url(origin, post.file.url)
            except ValueError:
                file_abs = ""
            if file_abs:
                file_media = _compact_dict(
                    {
                        "@type": "MediaObject",
                        "contentUrl": file_abs,
                        "name": _clean_text(post.file.name.split("/")[-1]),
                    }
                )
        citation_url = (
            post.link.strip()
            if getattr(post, "link", None) and is_safe_url(post.link.strip(), allow_relative=False, allow_mailto_tel=False)
            else ""
        )

        headline = _clean_text(post.seo_title or post.name)
        post_name = _clean_text(post.name)
        date_pub = to_gregorian_iso(post.published_at) if post.published_at else ""
        date_mod = to_gregorian_iso(post.updated_at) if post.updated_at else ""
        article_id = f"{page_url}#article" if page_url else ""
        webpage_id = f"{page_url}#webpage" if page_url else ""

        article_node = _compact_dict(
            {
                "@type": schema_type,
                "@id": article_id,
                "headline": headline,
                "name": post_name,
                "alternativeHeadline": post_name if headline and headline != post_name else "",
                "description": _clean_text(post.seo_description or post.short_description),
                "articleBody": body_text,
                "wordCount": word_count if word_count > 0 else None,
                "timeRequired": f"PT{post.reading_time}M" if getattr(post, "reading_time", 0) else "",
                "keywords": keywords,
                "image": [image_obj] if image_obj else [],
                "thumbnailUrl": thumb_url,
                "datePublished": date_pub,
                "dateModified": date_mod,
                "publisher": {"@id": f"{origin}/#organization"},
                "isPartOf": {"@id": f"{origin}/#website"},
                "mainEntityOfPage": {"@id": webpage_id} if webpage_id else "",
                "articleSection": _clean_text(post.category.name) if post.category_id else "",
                "about": about_org,
                "associatedMedia": file_media,
                "citation": citation_url,
                "inLanguage": lang,
                "url": page_url,
            }
        )
        webpage_node = _compact_dict(
            {
                "@type": "WebPage",
                "@id": webpage_id,
                "url": page_url,
                "name": title,
                "description": description,
                "inLanguage": lang,
                "isPartOf": {"@id": f"{origin}/#website"},
                "mainEntity": {"@id": article_id} if article_id else "",
                "primaryImageOfPage": image_obj,
                "datePublished": date_pub,
                "dateModified": date_mod,
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            }
        )
        graph = [org_node, website_node, webpage_node, article_node]
        if bc := _build_breadcrumb_node(page_url, breadcrumbs):
            graph.append(bc)
        return {"@context": "https://schema.org", "@graph": graph}

    if page_type == "department_detail" and department is not None:
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=False)
        website_node = _build_website_node(origin, site_settings, lang)
        extra = department_extra or {}
        dept_logo = _build_image_object(
            origin,
            department.logo.url if getattr(department, "logo", None) and department.logo.name else "",
            caption=department.name,
        )
        if department.parent_id and getattr(department, "parent", None):
            parent_url = build_canonical_url(
                origin, "department:detail", route_kwargs={"pk": department.parent_id}
            )
            parent_org = _compact_dict(
                {
                    "@type": "Organization",
                    "name": _clean_text(department.parent.name),
                    "url": parent_url,
                }
            )
        else:
            parent_org = {"@id": f"{origin}/#organization"}

        sub_orgs: list[dict] = []
        for child in extra.get("children") or []:
            child_url = build_canonical_url(origin, "department:detail", route_kwargs={"pk": child.pk})
            sub_orgs.append(
                _compact_dict({"@type": "Organization", "name": _clean_text(child.name), "url": child_url})
            )
        for wg in extra.get("working_groups") or []:
            sub_orgs.append(
                _compact_dict(
                    {
                        "@type": "Organization",
                        "name": _clean_text(wg.name),
                        "description": _clean_text(wg.short_description),
                    }
                )
            )
        knows_about = [
            _clean_text(obj.title)
            for obj in (extra.get("objectives") or [])
            if _clean_text(obj.title)
        ]

        dept_id = f"{page_url}#organization" if page_url else ""
        dept_node = _compact_dict(
            {
                "@type": "Organization",
                "@id": dept_id,
                "name": _clean_text(department.name),
                "description": _clean_text(
                    department.short_description or department.description, max_len=500
                ),
                "url": page_url,
                "logo": dept_logo,
                "parentOrganization": parent_org,
                "subOrganization": sub_orgs,
                "knowsAbout": knows_about,
            }
        )
        has_part: list[dict] = []
        extra_nodes: list[dict] = []
        if ev_list := _build_item_list_node(
            node_id=f"{page_url}#events" if page_url else "",
            name=f"رویدادهای {department.name}",
            rich_items=extra.get("events_items"),
        ):
            extra_nodes.append(ev_list)
            has_part.append({"@id": ev_list["@id"]})
        if post_list := _build_item_list_node(
            node_id=f"{page_url}#posts" if page_url else "",
            name=f"مطالب و اخبار {department.name}",
            rich_items=extra.get("posts_items"),
        ):
            extra_nodes.append(post_list)
            has_part.append({"@id": post_list["@id"]})

        webpage_node = _compact_dict(
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage" if page_url else "",
                "url": page_url,
                "name": title,
                "description": description,
                "inLanguage": lang,
                "isPartOf": {"@id": f"{origin}/#website"},
                "mainEntity": {"@id": dept_id} if dept_id else "",
                "primaryImageOfPage": dept_logo,
                "hasPart": has_part,
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            }
        )
        graph = [org_node, website_node, dept_node, webpage_node, *extra_nodes]
        if bc := _build_breadcrumb_node(page_url, breadcrumbs):
            graph.append(bc)
        return {"@context": "https://schema.org", "@graph": graph}

    if page_type == "event_detail" and event is not None:
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=False)
        website_node = _build_website_node(origin, site_settings, lang)
        extra = event_extra or {}
        event_images: list[str] = []
        event_logo = build_absolute_url(
            origin,
            event.logo.url if getattr(event, "logo", None) and event.logo.name else "",
        )
        if event_logo:
            event_images.append(event_logo)
        for g_url in extra.get("gallery_urls") or []:
            abs_g = build_absolute_url(origin, g_url)
            if abs_g and abs_g not in event_images:
                event_images.append(abs_g)

        location_name = _clean_text(event.location)
        presenter_name = _clean_text(event.presenter)
        if presenter_name:
            organizer = {"@type": "Organization", "name": presenter_name}
        elif event.department_id and getattr(event, "department", None):
            dept_url = build_canonical_url(
                origin, "department:detail", route_kwargs={"pk": event.department_id}
            )
            organizer = _compact_dict(
                {
                    "@type": "Organization",
                    "name": _clean_text(event.department.name),
                    "url": dept_url,
                }
            )
        else:
            organizer = {"@id": f"{origin}/#organization"}

        potential_actions = [
            {
                "@type": "RegisterAction",
                "name": _clean_text(f_item["name"]),
                "target": f_item["url"],
            }
            for f_item in (extra.get("form_links") or [])
            if f_item.get("name") and f_item.get("url")
        ]
        comments_nodes = [
            _compact_dict(
                {
                    "@type": "Comment",
                    "name": _clean_text(cm.name),
                    "text": _clean_text(cm.text),
                    "author": _compact_dict(
                        {
                            "@type": "Person",
                            "name": _clean_text(cm.person),
                            "jobTitle": _clean_text(cm.person_title),
                        }
                    ),
                }
            )
            for cm in (extra.get("comments") or [])
            if _clean_text(cm.text) or _clean_text(cm.name)
        ]

        event_id = f"{page_url}#event" if page_url else ""
        event_node = _compact_dict(
            {
                "@type": "Event",
                "@id": event_id,
                "name": _clean_text(event.name),
                "description": _clean_text(event.short_description or event.description, max_len=500),
                "image": event_images,
                "location": {"@type": "Place", "name": location_name} if location_name else "",
                "organizer": organizer,
                "startDate": parse_event_start_date_iso(event.start_date),
                "inLanguage": lang,
                "url": page_url,
                "potentialAction": potential_actions,
                "comment": comments_nodes,
            }
        )
        webpage_node = _compact_dict(
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage" if page_url else "",
                "url": page_url,
                "name": title,
                "description": description,
                "inLanguage": lang,
                "isPartOf": {"@id": f"{origin}/#website"},
                "mainEntity": {"@id": event_id} if event_id else "",
                "primaryImageOfPage": _build_image_object(origin, event_logo, caption=event.name),
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            }
        )
        graph = [org_node, website_node, event_node, webpage_node]
        if bc := _build_breadcrumb_node(page_url, breadcrumbs):
            graph.append(bc)
        return {"@context": "https://schema.org", "@graph": graph}

    if page_type == "form_detail":
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=False)
        website_node = _build_website_node(origin, site_settings, lang)
        about_node = None
        if isinstance(form_obj, dict):
            if form_obj.get("event_id") and form_obj.get("event_name"):
                ev_url = build_canonical_url(
                    origin, "event:detail", route_kwargs={"pk": form_obj["event_id"]}
                )
                about_node = _compact_dict(
                    {"@type": "Event", "name": _clean_text(form_obj["event_name"]), "url": ev_url}
                )
            elif form_obj.get("department_id") and form_obj.get("department_name"):
                dept_url = build_canonical_url(
                    origin, "department:detail", route_kwargs={"pk": form_obj["department_id"]}
                )
                about_node = _compact_dict(
                    {
                        "@type": "Organization",
                        "name": _clean_text(form_obj["department_name"]),
                        "url": dept_url,
                    }
                )
        webpage_node = _compact_dict(
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage" if page_url else "",
                "url": page_url,
                "name": title,
                "description": description,
                "inLanguage": lang,
                "isPartOf": {"@id": f"{origin}/#website"},
                "publisher": {"@id": f"{origin}/#organization"},
                "about": about_node,
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            }
        )
        graph = [org_node, website_node, webpage_node]
        if bc := _build_breadcrumb_node(page_url, breadcrumbs):
            graph.append(bc)
        return {"@context": "https://schema.org", "@graph": graph}

    if page_type in {
        "post_list",
        "post_category",
        "department_list",
        "event_list",
        "form_list",
        "form_category",
    }:
        return _build_collection_graph(
            origin=origin,
            site_settings=site_settings,
            social_media=social_media,
            lang=lang,
            page_url=page_url,
            title=title,
            description=description,
            abs_image=abs_image,
            list_items=list_items,
            rich_items=rich_items,
            breadcrumbs=breadcrumbs,
            about_name=about_name,
        )

    return None
