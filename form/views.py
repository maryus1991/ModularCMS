from django.views.generic import DetailView, ListView
from common.views import BaseTemplateView

from .models import Form, FormCategory


class FormListView(BaseTemplateView, ListView):
    """
    Return all active forms
    """

    paginate_by = 18
    queryset = Form.active.select_related("category", "department", "event")
    context_object_name = "items"
    template_name = "form/list.html"

    def get_queryset(self):
        if pk := self.kwargs.get("pk"):  return  self.queryset.filter(category__id=pk) # return the category forms if the pk send in url
        return self.queryset


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = FormCategory.active.all()
        return context


class FormDetailView(BaseTemplateView, DetailView):
    """
    Return the active form object
    """

    queryset = Form.active.select_related("category", "department", "event").prefetch_related("fields", "fields__options").all()
    context_object_name = "items"
    template_name = "form/detail.html"

# continue to add form submit view

