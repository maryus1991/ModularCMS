from django.views.generic import DetailView, ListView
from common.views import BaseTemplateView

from .models import PostCategory, Post


class PostListView(BaseTemplateView, ListView):
    """
    Return all active posts
    """

    paginate_by = 18
    queryset = Post.active.select_related("department", "category")
    context_object_name = "items"
    template_name = "post/list.html"

    def get_queryset(self):
        if pk := self.kwargs.get("pk"):  return self.queryset.filter(
            category__id=pk)  # return the category forms if the pk send in url
        return self.queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = PostCategory.active.all()
        return context


class PostDetailView(BaseTemplateView, DetailView):
    """
    Return the active post object
    """

    queryset = Post.active.all()
    context_object_name = "items"
    template_name = "post/detail.html"

