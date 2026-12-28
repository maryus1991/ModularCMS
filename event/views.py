from django.db.models import Prefetch
from django.views.generic import DetailView, ListView

from common.seo import (
    build_absolute_url,
    build_canonical_url,
    build_page_seo,
    parse_event_start_date_iso,
    resolve_canonical_origin,
)
from common.views import BaseTemplateView
from form.models import Form
from settings.mixins import SitePageSettingsMixin

from .models import Event, EventComment, EventGallery, EventGoals, EventModules, EventNotification


class EventListView(SitePageSettingsMixin, BaseTemplateView, ListView):
    """Return all active events without loading heavy descriptions."""

    paginate_by = 18
    page_settings_key = "event"
    queryset = (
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
        .order_by("-sort_number", "-pk")
    )
    context_object_name = "items"
    template_name = "event/list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(self.request, site_settings)
        page_obj = context.get("page_obj")
        page_num = page_obj.number if page_obj is not None else 1
        events = list(context["items"])
        context["items"] = events

        breadcrumbs = []
        rich_items = []
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "رویدادها", build_canonical_url(origin, "event:list")))
            for ev in events:
                rich_items.append(
                    {
                        "@type": "Event",
                        "name": ev.name,
                        "url": build_canonical_url(origin, "event:detail", route_kwargs={"pk": ev.pk}),
                        "description": ev.short_description,
                        "image": build_absolute_url(origin, ev.logo.url if ev.logo and ev.logo.name else ""),
                        "startDate": parse_event_start_date_iso(ev.start_date),
                        "location": {"@type": "Place", "name": ev.location} if ev.location else "",
                        "organizer": {"@type": "Organization", "name": ev.presenter} if ev.presenter else "",
                    }
                )

        context["seo"] = build_page_seo(
            self.request,
            page_type="event_list",
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=page_settings.get("list_seo_title") or page_settings.get("list_title", ""),
            description=page_settings.get("list_seo_description") or site_settings.get("seo_description"),
            route_name="event:list",
            page_number=page_num,
            breadcrumbs=breadcrumbs,
            rich_items=rich_items,
        )
        return context


class EventDetailView(SitePageSettingsMixin, BaseTemplateView, DetailView):
    """Return an active event with strictly scoped prefetches and zero N+1 queries."""

    page_settings_key = "event"
    queryset = (
        Event.active.select_related("department")
        .only(
            "id",
            "name",
            "short_description",
            "description",
            "location",
            "start_date",
            "presenter",
            "logo",
            "department_id",
            "department__id",
            "department__name",
        )
        .prefetch_related(
            Prefetch(
                "comments",
                queryset=EventComment.active.only(
                    "id",
                    "name",
                    "text",
                    "person",
                    "person_title",
                    "event_id",
                ),
            ),
            Prefetch(
                "gallery",
                queryset=EventGallery.active.only(
                    "id",
                    "image",
                    "event_id",
                ),
            ),
            Prefetch(
                "notifications",
                queryset=EventNotification.active.only(
                    "id",
                    "name",
                    "text",
                    "importance",
                    "event_id",
                ),
            ),
            Prefetch(
                "forms",
                queryset=Form.active.only(
                    "id",
                    "name",
                    "event_id",
                ),
            ),
            Prefetch(
                "department__goals",
                queryset=EventGoals.active.only(
                    "id",
                    "name",
                    "short_description",
                    "department_id",
                ),
            ),
            Prefetch(
                "department__modules",
                queryset=EventModules.active.only(
                    "id",
                    "title",
                    "description",
                    "department_id",
                ),
            ),
        )
    )
    context_object_name = "items"
    template_name = "event/details.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.object
        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(self.request, site_settings)

        gallery_urls = [
            g.image.url for g in event.gallery.all() if getattr(g, "image", None) and g.image.name
        ]
        form_links = []
        breadcrumbs = []
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "رویدادها", build_canonical_url(origin, "event:list")))
            breadcrumbs.append((event.name, build_canonical_url(origin, "event:detail", route_kwargs={"pk": event.pk})))
            form_links = [
                {
                    "name": fm.name,
                    "url": build_canonical_url(origin, "form:detail", route_kwargs={"pk": fm.pk}),
                }
                for fm in event.forms.all()
            ]

        title = " | ".join(
            part
            for part in (
                event.name,
                page_settings.get("detail_seo_middle", ""),
                page_settings.get("detail_seo_suffix", ""),
            )
            if part
        )
        context["seo"] = build_page_seo(
            self.request,
            page_type="event_detail",
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=title,
            description=event.short_description,
            image_url=event.logo.url if event.logo and event.logo.name else "",
            route_name="event:detail",
            route_kwargs={"pk": event.pk},
            breadcrumbs=breadcrumbs,
            event=event,
            event_extra={
                "gallery_urls": gallery_urls,
                "form_links": form_links,
                "comments": list(event.comments.all()),
            },
        )
        return context
