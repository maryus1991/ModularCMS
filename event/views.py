from django.views.generic import DetailView, ListView
from common.views import BaseTemplateView

from .models import Event


class EventListView(BaseTemplateView, ListView):
    """
    Return all active event
    """

    paginate_by = 18
    queryset = Event.active.select_related("department").prefetch_related().all()
    context_object_name = "items"
    template_name = "event/list.html"


class EventDetailView(BaseTemplateView, DetailView):
    """
    Return the active event object
    """

    queryset = Event.active.prefetch_related( "comments", "gallery", "notifications").select_related("department").all()

    context_object_name = "items"
    template_name = "event/details.html"
