from django.db.models import Prefetch
from django.views.generic import DetailView, ListView

from common.views import BaseTemplateView
from settings.mixins import SitePageSettingsMixin

from .models import Form, FormCategory, FormField, FormFieldOptions


class FormListView(SitePageSettingsMixin, BaseTemplateView, ListView):
    """Return all active forms without loading full CKEditor bodies."""

    paginate_by = 18
    page_settings_key = "forms"
    queryset = (
        Form.active.select_related("category", "department", "event")
        .defer("description")
    )
    context_object_name = "items"
    template_name = "form/list.html"

    def get_queryset(self):
        if pk := self.kwargs.get("pk"):
            return self.queryset.filter(category__id=pk)
        return self.queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = FormCategory.active.only("id", "name", "slug")
        return context


class FormDetailView(SitePageSettingsMixin, BaseTemplateView, DetailView):
    """Return the active form object with fields and options prefetched."""

    page_settings_key = "forms"
    queryset = (
        Form.active.select_related("category", "department", "event")
        .prefetch_related(
            Prefetch("fields", queryset=FormField.active.all()),
            Prefetch("fields__options", queryset=FormFieldOptions.active.all()),
        )
    )
    context_object_name = "items"
    template_name = "form/detail.html"
