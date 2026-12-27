from django.db.models import Prefetch
from django.views.generic import DetailView, ListView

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
