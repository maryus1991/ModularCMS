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


def _build_organization_node(
    origin: str | None,
    site_settings: dict,
    social_media: dict | None,
    *,
    minimal: bool = False,
) -> dict:
    org_name = _clean_text(site_settings.get("organization_name") or site_settings.get("name"))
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

    logo_abs = build_absolute_url(
        origin,
        site_settings.get("organization_logo_url") or site_settings.get("logo_url"),
    )

    node: dict = {
        "@type": "Organization",
        "@id": f"{origin}/#organization" if origin else "",
        "name": org_name,
        "url": org_url,
        "logo": logo_abs,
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
    return _compact_dict(
        {
            "@type": "WebSite",
            "@id": f"{origin}/#website" if origin else "",
            "url": f"{origin}/" if origin else "",
            "name": _clean_text(site_settings.get("name")),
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


def _build_collection_graph(
    *,
    origin: str | None,
    site_settings: dict,
    social_media: dict | None,
    lang: str,
    page_url: str,
    title: str,
    description: str,
    list_items: list[tuple[str, str]],
    breadcrumbs: list[tuple[str, str]],
) -> dict:
    org_node = _build_organization_node(origin, site_settings, social_media, minimal=True)
    item_list_elements = []
    for raw_name, raw_url in list_items:
        name = _clean_text(raw_name)
        url = (raw_url or "").strip()
        if not name or not url:
            continue
        item_list_elements.append(
            {
                "@type": "ListItem",
                "position": len(item_list_elements) + 1,
                "name": name,
                "url": url,
            }
        )

    collection_node = _compact_dict(
        {
            "@type": "CollectionPage",
            "@id": f"{page_url}#webpage" if page_url else "",
            "url": page_url,
            "name": _clean_text(title),
            "description": _clean_text(description),
            "inLanguage": lang,
            "isPartOf": {"@id": f"{origin}/#website"} if origin else "",
            "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(item_list_elements),
                "itemListElement": item_list_elements,
            },
        }
    )

    graph = [org_node, collection_node]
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
    post=None,
    department=None,
    event=None,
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
            post=post,
            department=department,
            event=event,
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
    post=None,
    department=None,
    event=None,
) -> dict | None:
    if page_type == "home":
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=False)
        website_node = _build_website_node(origin, site_settings, lang)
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
            }
        )
        return {"@context": "https://schema.org", "@graph": [org_node, website_node, webpage_node]}

    if page_type == "post_detail" and post is not None:
        schema_type = post.schema_type if post.schema_type in VALID_POST_SCHEMA_TYPES else "BlogPosting"
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=True)
        article_node = _compact_dict(
            {
                "@type": schema_type,
                "@id": f"{page_url}#article" if page_url else "",
                "headline": _clean_text(post.seo_title or post.name),
                "description": _clean_text(post.seo_description or post.short_description),
                "image": [abs_image] if abs_image else [],
                "datePublished": to_gregorian_iso(post.published_at) if post.published_at else "",
                "dateModified": to_gregorian_iso(post.updated_at) if post.updated_at else "",
                "publisher": {"@id": f"{origin}/#organization"},
                "mainEntityOfPage": {"@type": "WebPage", "@id": page_url} if page_url else "",
                "articleSection": _clean_text(post.category.name) if post.category_id else "",
                "inLanguage": lang,
                "url": page_url,
            }
        )
        graph = [org_node, article_node]
        if bc := _build_breadcrumb_node(page_url, breadcrumbs):
            graph.append(bc)
        return {"@context": "https://schema.org", "@graph": graph}

    if page_type == "department_detail" and department is not None:
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=True)
        dept_logo = build_absolute_url(
            origin,
            department.logo.url if getattr(department, "logo", None) and department.logo.name else "",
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

        dept_id = f"{page_url}#organization" if page_url else ""
        dept_node = _compact_dict(
            {
                "@type": "Organization",
                "@id": dept_id,
                "name": _clean_text(department.name),
                "description": _clean_text(department.short_description),
                "url": page_url,
                "logo": dept_logo,
                "parentOrganization": parent_org,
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
                "mainEntity": {"@id": dept_id} if dept_id else "",
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            }
        )
        graph = [org_node, dept_node, webpage_node]
        if bc := _build_breadcrumb_node(page_url, breadcrumbs):
            graph.append(bc)
        return {"@context": "https://schema.org", "@graph": graph}

    if page_type == "event_detail" and event is not None:
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=True)
        event_logo = build_absolute_url(
            origin,
            event.logo.url if getattr(event, "logo", None) and event.logo.name else "",
        )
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

        event_node = _compact_dict(
            {
                "@type": "Event",
                "@id": f"{page_url}#event" if page_url else "",
                "name": _clean_text(event.name),
                "description": _clean_text(event.short_description or event.description, max_len=320),
                "image": [event_logo] if event_logo else [],
                "location": {"@type": "Place", "name": location_name} if location_name else "",
                "organizer": organizer,
                "startDate": parse_event_start_date_iso(event.start_date),
                "url": page_url,
            }
        )
        graph = [org_node, event_node]
        if bc := _build_breadcrumb_node(page_url, breadcrumbs):
            graph.append(bc)
        return {"@context": "https://schema.org", "@graph": graph}

    if page_type == "form_detail":
        org_node = _build_organization_node(origin, site_settings, social_media, minimal=True)
        webpage_node = _compact_dict(
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage" if page_url else "",
                "url": page_url,
                "name": title,
                "description": description,
                "inLanguage": lang,
                "isPartOf": {"@id": f"{origin}/#website"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"} if page_url and len(breadcrumbs) >= 2 else "",
            }
        )
        graph = [org_node, webpage_node]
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
            list_items=list_items,
            breadcrumbs=breadcrumbs,
        )

    return None
