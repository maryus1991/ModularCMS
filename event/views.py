from django.views.generic import DetailView, ListView

from .models import Event


class EventListView(ListView):
    """
    Return all active event
    """

    queryset = Event.active.all()
    context_object_name = "items"
    template_name = "event/list.html"


class EventDetailView(DetailView):
    """
    Return the active event object
    """

    queryset = Event.active.prefetch_related( "comments", "gallery", "notifications", "goals","modules").all()

    context_object_name = "items"
    template_name = "event/details.html"
