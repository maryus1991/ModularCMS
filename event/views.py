from django.views.generic import DetailView
from msilib.schema import ListView
from .models import Event


class EventListView(ListView):
    """
    Return all active departments
    """

    queryset = Event.active.all()
    context_object_name = "items"
    template_name = "event/list.html"


class EventDetailView(DetailView):
    """
    Return the active departments object
    """

    queryset = Event.active.prefetch_related( "comments", "gallery", "notifications", "goals","modules").all()

    context_object_name = "items"
    template_name = "event/details.html"
