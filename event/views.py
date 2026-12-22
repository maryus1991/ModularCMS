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
    )
    context_object_name = "items"
    template_name = "event/list.html"


class EventDetailView(SitePageSettingsMixin, BaseTemplateView, DetailView):
    """Return an active event with all template-used relations prefetched."""

    page_settings_key = "event"
    queryset = (
        Event.active.select_related("department")
        .prefetch_related(
            Prefetch("comments", queryset=EventComment.active.all()),
            Prefetch("gallery", queryset=EventGallery.active.all()),
            Prefetch("notifications", queryset=EventNotification.active.all()),
            Prefetch("forms", queryset=Form.active.only("id", "name", "short_description", "complication_time", "event_id")),
            Prefetch("department__goals", queryset=EventGoals.active.all()),
            Prefetch("department__modules", queryset=EventModules.active.all()),
        )
    )
    context_object_name = "items"
    template_name = "event/details.html"
