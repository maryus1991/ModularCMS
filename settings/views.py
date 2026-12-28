import gzip
import re

from django.db.models import Q
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.cache import patch_vary_headers
from django.utils.html import strip_tags
from django.views.generic import TemplateView

from common.jalali import format_jalali_date, parse_and_format_start_date, to_gregorian_iso
from common.seo import (
    build_absolute_url,
    build_canonical_url,
    build_page_seo,
    parse_event_start_date_iso,
    resolve_canonical_origin,
)
from common.views import BaseTemplateView
from department.models import Department
from event.models import Event
from form.models import Form
from jalali_suite.utils import to_farsi_digits
from post.models import Post

from .cache import HOME_PAGE_CACHE_TIMEOUT, KEY_HOME_PAGE_HTML, get_cached, set_cached
from .mixins import SitePageSettingsMixin
from .services import get_header_settings

_ACCEPT_GZIP_RE = re.compile(r"\bgzip\b(?!\s*;\s*q=0(?:\.0+)?\b)", re.IGNORECASE)
_home_gzip_cache: tuple[str, bytes] | None = None


def _get_gzipped_home_html(html: str) -> bytes:
    """Reuse pre-compressed homepage bytes as long as the cached HTML string is unchanged."""
    global _home_gzip_cache
    cached = _home_gzip_cache
    if cached is not None and cached[0] == html:
        return cached[1]
    compressed = gzip.compress(html.encode("utf-8"), compresslevel=5)
    _home_gzip_cache = (html, compressed)
    return compressed


def _excerpt_from_html(value, max_len=240):
    if not value:
        return ""
    text = " ".join(strip_tags(value).split())
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip() + "…"


class MainView(SitePageSettingsMixin, BaseTemplateView, TemplateView):
    template_name = "index.html"
    page_settings_key = "main"

    def _should_use_page_cache(self, request) -> bool:
        return request.method == "GET" and not request.GET

    def _build_cached_response(self, request, html: str) -> HttpResponse:
        accept_encoding = request.META.get("HTTP_ACCEPT_ENCODING", "")
        if _ACCEPT_GZIP_RE.search(accept_encoding):
            response = HttpResponse(
                _get_gzipped_home_html(html),
                content_type="text/html; charset=utf-8",
            )
            response["Content-Encoding"] = "gzip"
        else:
            response = HttpResponse(html, content_type="text/html; charset=utf-8")
        patch_vary_headers(response, ("Accept-Encoding",))
        response["Cache-Control"] = "public, max-age=60, stale-while-revalidate=300"
        return response

    def get(self, request, *args, **kwargs):
        if self._should_use_page_cache(request):
            cached_html = get_cached(KEY_HOME_PAGE_HTML)
            if cached_html is not None:
                origin = resolve_canonical_origin(request, get_header_settings()["site"])
                if (not origin or f'href="{origin}/"' in cached_html) and 'application/ld+json' in cached_html:
                    return self._build_cached_response(request, cached_html)

        response = super().get(request, *args, **kwargs)
        if self._should_use_page_cache(request) and response.status_code == 200:
            response.render()
            html = response.content.decode("utf-8")
            set_cached(
                KEY_HOME_PAGE_HTML,
                html,
                timeout=HOME_PAGE_CACHE_TIMEOUT,
            )
            return self._build_cached_response(request, html)
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()

        # 1) Latest active posts with related category and department (1 query).
        home_posts = list(
            Post.active.select_related("category", "department")
            .only(
                "id",
                "name",
                "tag",
                "slug",
                "short_description",
                "reading_time",
                "published_at",
                "created_at",
                "sort_number",
                "logo",
                "logo_alt",
                "image",
                "image_alt",
                "schema_type",
                "category_id",
                "category__id",
                "category__name",
                "department_id",
                "department__id",
                "department__name",
            )
            .order_by("-sort_number", "-pk")[:12]
        )

        categories_map = {}
        latest_post_by_dept = {}
        post_items = []
        for idx, post in enumerate(home_posts):
            cat_id = post.category_id
            if cat_id not in categories_map:
                categories_map[cat_id] = {
                    "id": cat_id,
                    "name": post.category.name,
                }
            if post.department_id and post.department_id not in latest_post_by_dept:
                latest_post_by_dept[post.department_id] = {
                    "pk": post.pk,
                    "slug": post.slug,
                    "name": post.name,
                }
            display_dt = post.published_at or post.created_at
            post_items.append(
                {
                    "pk": post.pk,
                    "slug": post.slug,
                    "name": post.name,
                    "tag": post.tag,
                    "short_description": post.short_description,
                    "reading_time": post.reading_time,
                    "date_display": format_jalali_date(display_dt) if display_dt else "",
                    "category_id": cat_id,
                    "category_name": post.category.name,
                    "department_id": post.department_id,
                    "department_name": post.department.name if post.department else "",
                    "image_url": post.image.url if post.image else (post.logo.url if post.logo else ""),
                    "image_alt": post.image_alt or post.logo_alt or post.name,
                    "slide_num": f"{idx + 1:02d}",
                }
            )

        home_post_categories = list(categories_map.values())
        hero_slides = post_items[:3]
        headline_post = post_items[0] if post_items else None
        news_grid_posts = post_items[1:]

        # 2) Active departments flagged for homepage (1 query).
        departments_qs = (
            Department.active.filter(show_in_main_page=True)
            .select_related("parent")
            .only(
                "id",
                "name",
                "logo",
                "short_description",
                "description",
                "sort_number",
                "created_at",
                "parent_id",
                "parent__id",
                "parent__name",
            )
            .order_by("-sort_number", "-pk")
        )
        home_departments = []
        for idx, dept in enumerate(departments_qs):
            desc_excerpt = _excerpt_from_html(dept.description, max_len=240)
            if desc_excerpt == " ".join((dept.short_description or "").split()):
                desc_excerpt = ""
            home_departments.append(
                {
                    "pk": dept.pk,
                    "name": dept.name,
                    "short_description": dept.short_description,
                    "description_excerpt": desc_excerpt,
                    "logo_url": dept.logo.url if dept.logo else "",
                    "parent_id": dept.parent_id,
                    "parent_name": dept.parent.name if dept.parent else "",
                    "num": f"{idx + 1:02d}",
                    "latest_post": latest_post_by_dept.get(dept.pk),
                }
            )

        # 3) Active events (1 query; start_date is a CharField).
        events_qs = (
            Event.active.select_related("department")
            .only(
                "id",
                "name",
                "short_description",
                "location",
                "start_date",
                "presenter",
                "logo",
                "sort_number",
                "created_at",
                "department_id",
                "department__id",
                "department__name",
            )
            .order_by("-sort_number", "-pk")[:6]
        )
        home_events = [
            {
                "pk": ev.pk,
                "name": ev.name,
                "short_description": ev.short_description,
                "location": ev.location,
                "start_date": parse_and_format_start_date(ev.start_date),
                "presenter": ev.presenter,
                "logo_url": ev.logo.url if ev.logo else "",
                "department_id": ev.department_id,
                "department_name": ev.department.name if ev.department else "",
            }
            for ev in events_qs
        ]

        # 4) Active, currently open forms (1 query).
        open_forms_qs = (
            Form.active.select_related("category", "department", "event")
            .filter(
                Q(published_at__isnull=True) | Q(published_at__lte=now),
                Q(finished_at__isnull=True) | Q(finished_at__gte=now),
            )
            .only(
                "id",
                "name",
                "slug",
                "tag",
                "short_description",
                "complication_time",
                "published_at",
                "finished_at",
                "sort_number",
                "created_at",
                "category_id",
                "category__id",
                "category__name",
                "department_id",
                "department__id",
                "department__name",
                "event_id",
                "event__id",
                "event__name",
            )
            .order_by("-sort_number", "-pk")[:4]
        )
        home_forms = []
        for form in open_forms_qs:
            if form.finished_at:
                remaining_days = max(0, (form.finished_at - now).days)
                deadline_display = format_jalali_date(form.finished_at)
                status_note = "پایان امروز" if remaining_days == 0 else f"{to_farsi_digits(remaining_days)} روز تا پایان"
            else:
                deadline_display = ""
                status_note = "باز و فعال"
            home_forms.append(
                {
                    "pk": form.pk,
                    "name": form.name,
                    "tag": form.tag,
                    "short_description": form.short_description,
                    "complication_time": form.complication_time,
                    "category_name": form.category.name,
                    "department_name": form.department.name if form.department else "",
                    "event_name": form.event.name if form.event else "",
                    "deadline_display": deadline_display,
                    "status_label": "در حال ثبت‌نام",
                    "status_note": status_note,
                }
            )

        context.update(
            {
                "hero_slides": hero_slides,
                "hero_slides_total": f"{len(hero_slides):02d}",
                "headline_post": headline_post,
                "news_grid_posts": news_grid_posts,
                "home_post_categories": home_post_categories,
                "home_departments": home_departments,
                "home_events": home_events,
                "home_forms": home_forms,
                "stats_departments_count": len(home_departments),
                "stats_forms_count": len(home_forms),
                "stats_posts_count": len(post_items),
                "stats_events_count": len(home_events),
            }
        )

        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(request := self.request, site_settings)
        home_sections = {}
        if origin:
            home_sections = {
                "posts": [
                    {
                        "@type": p.schema_type if getattr(p, "schema_type", "") in {"Article", "BlogPosting", "NewsArticle"} else "BlogPosting",
                        "headline": p.name,
                        "name": p.name,
                        "url": build_canonical_url(origin, "post:detail", route_kwargs={"slug": p.slug}),
                        "description": p.short_description,
                        "datePublished": to_gregorian_iso(p.published_at) if p.published_at else "",
                        "image": build_absolute_url(origin, p.image.url if p.image else (p.logo.url if p.logo else "")),
                        "articleSection": p.category.name if p.category_id else "",
                    }
                    for p in home_posts
                ],
                "departments": [
                    {
                        "@type": "Organization",
                        "name": d["name"],
                        "url": build_canonical_url(origin, "department:detail", route_kwargs={"pk": d["pk"]}),
                        "description": d["short_description"],
                        "logo": build_absolute_url(origin, d["logo_url"]),
                    }
                    for d in home_departments
                ],
                "events": [
                    {
                        "@type": "Event",
                        "name": ev.name,
                        "url": build_canonical_url(origin, "event:detail", route_kwargs={"pk": ev.pk}),
                        "description": ev.short_description,
                        "startDate": parse_event_start_date_iso(ev.start_date),
                        "location": {"@type": "Place", "name": ev.location} if ev.location else "",
                    }
                    for ev in events_qs
                ],
                "forms": [
                    {
                        "@type": "WebPage",
                        "name": fm["name"],
                        "url": build_canonical_url(origin, "form:detail", route_kwargs={"pk": fm["pk"]}),
                        "description": fm["short_description"],
                    }
                    for fm in home_forms
                ],
            }

        context["seo"] = build_page_seo(
            request,
            page_type="home",
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=page_settings.get("seo_title") or site_settings.get("seo_title") or site_settings.get("name"),
            description=page_settings.get("seo_description") or site_settings.get("seo_description") or site_settings.get("short_description"),
            image_url=page_settings.get("hero_banner_image_url") or site_settings.get("logo_url"),
            route_name="settings:main",
            home_sections=home_sections,
        )
        return context
