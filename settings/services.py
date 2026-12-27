"""Singleton retrieval and cache-backed serialization layer for ModularCMS settings.

Design guarantees:
- Cache is checked first; cache hits execute 0 SQL queries.
- On cache miss, get_or_create(singleton_key=1, defaults=...) creates missing
  records safely inside a transaction backed by partial UniqueConstraint.
- Existing admin-edited records are NEVER overwritten with defaults.
- Header/Footer cache misses use select_related("site", "social_media_links").
- Internal dynamic routes are resolved via reverse(), never stored as {% url %}.
- Static images remain referenced via static() and are never misrepresented as Media.
"""

from __future__ import annotations

from django.db import transaction
from django.templatetags.static import static
from django.urls import NoReverseMatch, reverse

from common.sanitizer import is_safe_url, sanitize_url

from .cache import (
    KEY_FOOTER,
    KEY_HEADER,
    KEY_NAV_DEPARTMENTS,
    KEY_SITE,
    KEY_SOCIAL,
    PAGE_CACHE_KEYS,
    get_cached,
    set_cached,
)
from .defaults import (
    DEPARTMENT_PAGES_DEFAULTS,
    EVENT_PAGES_DEFAULTS,
    FOOTER_DEFAULTS,
    FORMS_PAGES_DEFAULTS,
    HEADER_DEFAULTS,
    MAIN_PAGE_DEFAULTS,
    POST_PAGES_DEFAULTS,
    SITE_DEFAULTS,
    SOCIAL_MEDIA_DEFAULTS,
)
from .models import (
    Site,
    SiteDepartmentPages,
    SiteEventPages,
    SiteFooter,
    SiteFormsPages,
    SiteHeader,
    SiteMainPage,
    SitePostPages,
    SiteSocialMedia,
)

PAGE_MODEL_REGISTRY = {
    "main": (SiteMainPage, MAIN_PAGE_DEFAULTS),
    "post": (SitePostPages, POST_PAGES_DEFAULTS),
    "department": (SiteDepartmentPages, DEPARTMENT_PAGES_DEFAULTS),
    "forms": (SiteFormsPages, FORMS_PAGES_DEFAULTS),
    "event": (SiteEventPages, EVENT_PAGES_DEFAULTS),
}


def resolve_link_url(raw_value: str | None, fallback_route: str) -> str:
    """Return a validated custom URL if set and safe, otherwise resolve the named route."""
    value = (raw_value or "").strip()
    if value:
        if is_safe_url(value, allow_relative=True, allow_mailto_tel=False):
            return value
        return "#"
    try:
        return reverse(fallback_route)
    except NoReverseMatch:
        return "#"


def _safe_file_url(file_field, static_fallback: str = "") -> str:
    if file_field and getattr(file_field, "name", ""):
        try:
            return file_field.url
        except ValueError:
            pass
    if static_fallback:
        return static(static_fallback)
    return ""


def _model_to_dict(obj, exclude: tuple[str, ...] = ("created_at", "updated_at", "singleton_key")) -> dict:
    data = {}
    for field in obj._meta.concrete_fields:
        if field.name in exclude or field.is_relation:
            continue
        value = getattr(obj, field.name)
        # Convert FieldFile objects to plain strings so dicts stay serializable across cache backends.


        try:
            if hasattr(value, "name") and hasattr(value, "url"):
                value = value.url if value.name else ""
        except ValueError:
            value = ""
        data[field.name] = value



    return data


def _get_or_create_singleton(model, defaults: dict, select_related: tuple[str, ...] = ()):
    qs = model.objects
    if select_related:
        qs = qs.select_related(*select_related)
    obj = qs.filter(singleton_key=1).first()
    if obj is not None:
        return obj
    with transaction.atomic():
        obj, _ = model.objects.get_or_create(singleton_key=1, defaults=defaults)
    return obj


def get_site_instance() -> Site:
    return _get_or_create_singleton(Site, SITE_DEFAULTS)


def get_social_instance() -> SiteSocialMedia:
    return _get_or_create_singleton(SiteSocialMedia, SOCIAL_MEDIA_DEFAULTS)


def get_header_instance(site: Site | None = None, social: SiteSocialMedia | None = None) -> SiteHeader:
    obj = (
        SiteHeader.objects.select_related("site", "social_media_links")
        .filter(singleton_key=1)
        .first()
    )
    if obj is not None:
        return obj
    with transaction.atomic():
        site_obj = site or get_site_instance()
        social_obj = social or get_social_instance()
        obj, _ = SiteHeader.objects.get_or_create(
            singleton_key=1,
            defaults={
                **HEADER_DEFAULTS,
                "site": site_obj,
                "social_media_links": social_obj,
            },
        )
    return obj


def get_footer_instance(site: Site | None = None, social: SiteSocialMedia | None = None) -> SiteFooter:
    obj = (
        SiteFooter.objects.select_related("site", "social_media_links")
        .filter(singleton_key=1)
        .first()
    )
    if obj is not None:
        return obj
    with transaction.atomic():
        site_obj = site or get_site_instance()
        social_obj = social or get_social_instance()
        obj, _ = SiteFooter.objects.get_or_create(
            singleton_key=1,
            defaults={
                **FOOTER_DEFAULTS,
                "site": site_obj,
                "social_media_links": social_obj,
            },
        )
    return obj


def get_page_instance(page_key: str):
    if page_key not in PAGE_MODEL_REGISTRY:
        raise ValueError(f"Unknown page settings key: {page_key}")
    model, defaults = PAGE_MODEL_REGISTRY[page_key]
    return _get_or_create_singleton(model, defaults)


def get_all_singleton_instances() -> dict:
    """Load/create all 9 singleton records in a single cohesive pass for the unified admin."""
    site = get_site_instance()
    social = get_social_instance()
    return {
        "site": site,
        "social": social,
        "header": get_header_instance(site=site, social=social),
        "footer": get_footer_instance(site=site, social=social),
        "main": get_page_instance("main"),
        "post": get_page_instance("post"),
        "department": get_page_instance("department"),
        "forms": get_page_instance("forms"),
        "event": get_page_instance("event"),
    }


def _serialize_site(site: Site) -> dict:
    data = _model_to_dict(site)
    data["logo_url"] = _safe_file_url(site.logo, site.logo_static_path or "images/basij-logo.webp")
    data["favicon_url"] = _safe_file_url(site.favicon, site.favicon_static_path or "images/basij-logo.webp")
    return data


def _serialize_social(social: SiteSocialMedia) -> dict:
    items = []
    for idx in (1, 2, 3):
        raw_url = (getattr(social, f"social_media_url_{idx}", "") or "").strip()
        url = sanitize_url(raw_url, fallback="", allow_relative=True, allow_mailto_tel=True) if raw_url else ""
        title = (getattr(social, f"social_media_title_{idx}", "") or "").strip()
        svg = (getattr(social, f"social_media_svg_{idx}", "") or "").strip()
        icon_field = getattr(social, f"social_media_icon_{idx}", None)
        static_path = (getattr(social, f"social_media_icon_static_path_{idx}", "") or "").strip()
        aria_label = (getattr(social, f"social_media_aria_label_{idx}", "") or "").strip()
        tooltip = (getattr(social, f"social_media_tooltip_{idx}", "") or "").strip()
        if not url and not title:
            continue
        items.append(
            {
                "index": idx,
                "url": url,
                "title": title,
                "svg": svg,
                "icon_url": _safe_file_url(icon_field, static_path),
                "aria_label": aria_label or title,
                "tooltip": tooltip or title,
            }
        )
    return {
        "head_name": social.social_media_links_head_name,
        "mobile_links_label": social.mobile_links_label,
        "items": items,
    }


def _serialize_header(header: SiteHeader) -> dict:
    data = _model_to_dict(header)
    data.update(
        {
            "resolved_link_1_url": resolve_link_url(header.link_1_url, "settings:main"),
            "resolved_link_2_url": resolve_link_url(header.link_2_url, "post:list"),
            "resolved_link_3_url": resolve_link_url(header.link_3_url, "department:list"),
            "resolved_link_4_url": resolve_link_url(header.link_4_url, "event:list"),
            "resolved_link_5_url": resolve_link_url(header.link_5_url, "form:list"),
            "resolved_link_login_url": resolve_link_url(header.link_login_url, "user:login"),
            "site": _serialize_site(header.site),
            "social": _serialize_social(header.social_media_links),
        }
    )
    return data


def _serialize_footer(footer: SiteFooter) -> dict:
    right_defaults = {
        1: "settings:main",
        2: "post:list",
        3: "event:list",
        4: "admin_panel:dashboard",
        5: "department:list",
        6: "form:list",
    }
    right_links = []
    for i in range(1, 7):
        name = (getattr(footer, f"right_link_{i}_name", "") or "").strip()
        if not name:
            continue
        raw_url = getattr(footer, f"right_link_{i}_url", "")
        right_links.append(
            {
                "name": name,
                "url": resolve_link_url(raw_url, right_defaults[i]),
                "is_admin": i == 4 and not (raw_url or "").strip(),
            }
        )

    middle_links = []
    for i in range(1, 7):
        name = (getattr(footer, f"middle_link_{i}_name", "") or "").strip()
        if not name:
            continue
        raw_url = getattr(footer, f"middle_link_{i}_url", "")
        middle_links.append(
            {
                "num": f"{i:02d}".translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")),
                "name": name,
                "url": resolve_link_url(raw_url, "department:list"),
            }
        )

    left_links = []
    for i in range(1, 5):
        name = (getattr(footer, f"left_link_{i}_name", "") or "").strip()
        if not name:
            continue
        raw_url = getattr(footer, f"left_link_{i}_url", "")
        left_links.append(
            {
                "name": name,
                "url": resolve_link_url(raw_url, "form:list"),
            }
        )

    data = _model_to_dict(footer)
    data.update(
        {
            "right_links": right_links,
            "middle_links": middle_links,
            "left_links": left_links,
            "developer_url": (
                sanitize_url(
                    footer.bottom_middle_developer_message_link.strip()
                    if "://" in footer.bottom_middle_developer_message_link
                    or footer.bottom_middle_developer_message_link.strip().lower().startswith(("javascript:", "vbscript:", "data:"))
                    else f"https://{footer.bottom_middle_developer_message_link.strip()}",
                    fallback="#",
                    allow_relative=False,
                    allow_mailto_tel=False,
                )
                if footer.bottom_middle_developer_message_link
                else ""
            ),
            "site": _serialize_site(footer.site),
            "social": _serialize_social(footer.social_media_links),
        }
    )
    return data


def get_site_settings() -> dict:
    cached = get_cached(KEY_SITE)
    if cached is not None:
        return cached
    data = _serialize_site(get_site_instance())
    set_cached(KEY_SITE, data)
    return data


def get_social_media_settings() -> dict:
    cached = get_cached(KEY_SOCIAL)
    if cached is not None:
        return cached
    data = _serialize_social(get_social_instance())
    set_cached(KEY_SOCIAL, data)
    return data


def get_header_settings() -> dict:
    cached = get_cached(KEY_HEADER)
    if cached is not None:
        return cached
    data = _serialize_header(get_header_instance())
    set_cached(KEY_HEADER, data)
    return data


def get_footer_settings() -> dict:
    cached = get_cached(KEY_FOOTER)
    if cached is not None:
        return cached
    data = _serialize_footer(get_footer_instance())
    set_cached(KEY_FOOTER, data)
    return data


def get_page_settings(page_key: str) -> dict:
    cache_key = PAGE_CACHE_KEYS[page_key]
    cached = get_cached(cache_key)
    if cached is not None:
        return cached
    obj = get_page_instance(page_key)
    data = _model_to_dict(obj)
    if page_key == "main":
        data["resolved_hero_primary_cta_url"] = resolve_link_url(obj.hero_primary_cta_url, "form:list")
        data["resolved_hero_secondary_cta_url"] = resolve_link_url(obj.hero_secondary_cta_url, "department:list")
        data["hero_banner_image_url"] = _safe_file_url(obj.hero_banner_image)
    set_cached(cache_key, data)
    return data


def get_nav_departments() -> list[dict]:
    """Cached lightweight list of active homepage departments for the global header mega-menu."""
    cached = get_cached(KEY_NAV_DEPARTMENTS)
    if cached is not None:
        return cached
    from department.models import Department

    rows = (
        Department.active.filter(show_in_main_page=True)
        .only("id", "name", "sort_number")
        .order_by("-sort_number", "-id")
    )
    items = [
        {"pk": row.pk, "name": row.name, "num": f"{idx + 1:02d}"}
        for idx, row in enumerate(rows)
    ]
    set_cached(KEY_NAV_DEPARTMENTS, items)
    return items


def get_shared_layout_context(page_key: str | None = None) -> dict:
    """Assemble global site/header/footer/social/nav context plus optional page settings.

    On warm cache this performs 0 SQL queries.
    """
    header = get_header_settings()
    footer = get_footer_settings()
    context = {
        "site_settings": header["site"],
        "social_media": header["social"],
        "header_settings": header,
        "footer_settings": footer,
        "nav_departments": get_nav_departments(),
    }
    if page_key:
        context["page_settings"] = get_page_settings(page_key)
    return context
