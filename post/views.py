from django.views.generic import DetailView, ListView

from common.views import BaseTemplateView
from settings.mixins import SitePageSettingsMixin

from .models import Post, PostCategory


class PostListView(SitePageSettingsMixin, BaseTemplateView, ListView):
    """Return all active posts with optimized category/department joins."""

    paginate_by = 18
    page_settings_key = "post"
    queryset = (
        Post.active.select_related("department", "category")
        .defer("description")
        .order_by("-sort_number", "-pk")
    )
    context_object_name = "items"
    template_name = "post/list.html"

    def get_queryset(self):
        if pk := self.kwargs.get("pk"):
            return self.queryset.filter(category__id=pk)
        return self.queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = PostCategory.active.only("id", "name", "slug").order_by("-sort_number", "-pk")
        return context


class PostDetailView(SitePageSettingsMixin, BaseTemplateView, DetailView):
    """Return the active post object with category and department eager-loaded."""

    page_settings_key = "post"
    queryset = Post.active.select_related("category", "department")
    context_object_name = "items"
    template_name = "post/detail.html"
