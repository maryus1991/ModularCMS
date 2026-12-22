"""Namespaced, versioned cache keys and targeted invalidation helpers.

Never calls cache.clear(); every settings section uses its own key so updating
one page's settings never evicts unrelated cached entries.
"""

from django.core.cache import cache

CACHE_NAMESPACE = "modularcms:settings"
CACHE_VERSION = 1

# Long TTL for settings snapshots; invalidated immediately via post_save/post_delete signals.
SETTINGS_CACHE_TIMEOUT = 86400 * 7

# Exact 24-hour TTL requested for the homepage output cache.
HOME_PAGE_CACHE_TIMEOUT = 86400


def _key(name: str) -> str:
    return f"{CACHE_NAMESPACE}:v{CACHE_VERSION}:{name}"


KEY_SITE = _key("site")
KEY_SOCIAL = _key("social")
KEY_HEADER = _key("header")
KEY_FOOTER = _key("footer")
KEY_NAV_DEPARTMENTS = _key("nav_departments")
KEY_HOME_PAGE_HTML = _key("home_page_html")

PAGE_CACHE_KEYS = {
    "main": _key("page:main"),
    "post": _key("page:post"),
    "department": _key("page:department"),
    "forms": _key("page:forms"),
    "event": _key("page:event"),
}


def get_cached(key: str):
    return cache.get(key, version=CACHE_VERSION)


def set_cached(key: str, value, timeout: int = SETTINGS_CACHE_TIMEOUT) -> None:
    cache.set(key, value, timeout=timeout, version=CACHE_VERSION)


def delete_keys(keys: list[str] | tuple[str, ...]) -> None:
    unique_keys = [k for k in dict.fromkeys(keys) if k]
    if unique_keys:
        cache.delete_many(unique_keys, version=CACHE_VERSION)


def invalidate_site_cache() -> None:
    delete_keys([KEY_SITE, KEY_HEADER, KEY_FOOTER, KEY_HOME_PAGE_HTML])


def invalidate_social_cache() -> None:
    delete_keys([KEY_SOCIAL, KEY_HEADER, KEY_FOOTER, KEY_HOME_PAGE_HTML])


def invalidate_header_cache() -> None:
    delete_keys([KEY_HEADER, KEY_HOME_PAGE_HTML])


def invalidate_footer_cache() -> None:
    delete_keys([KEY_FOOTER, KEY_HOME_PAGE_HTML])


def invalidate_page_cache(page_key: str) -> None:
    keys = []
    if page_key in PAGE_CACHE_KEYS:
        keys.append(PAGE_CACHE_KEYS[page_key])
    if page_key == "main":
        keys.append(KEY_HOME_PAGE_HTML)
    delete_keys(keys)


def invalidate_home_output_cache(*, include_nav_departments: bool = False) -> None:
    keys = [KEY_HOME_PAGE_HTML]
    if include_nav_departments:
        keys.append(KEY_NAV_DEPARTMENTS)
    delete_keys(keys)
