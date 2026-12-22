from django.db.models import Count
from django.db.models import Q
from django.views.generic import DetailView, ListView
from common.views import BaseTemplateView
from .models import Department


class DepartmentListView(BaseTemplateView, ListView):
    """
    Return all active departments
    """

    paginate_by = 33
    queryset = Department.active.select_related("parent")
    context_object_name = "items"
    template_name = "department/list.html"


class DepartmentDetailView(BaseTemplateView, DetailView):
    """
    Return the active departments object
    """

    queryset = Department.active.prefetch_related("specialized_working_group", "core_objective").select_related(
        "parent")
    context_object_name = "items"
    template_name = "department/deputy.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["other_departments"] = Department.active.all()[:6]
        context["department_data"] = self.queryset.filter(pk=self.kwargs["pk"]).aggregate(
            events_count=Count("events", distinct=True, filter=Q(is_active=True, is_deleted=False)),
            posts_count=Count("posts", distinct=True, filter=Q(is_active=True, is_deleted=False)),
            specialized_working_group_count=Count("specialized_working_group", distinct=True,
                                                  filter=Q(is_active=True, is_deleted=False)),
            core_objective_count=Count("core_objective", distinct=True, filter=Q(is_active=True, is_deleted=False)),
        )
        context["posts"] = self.object.posts.select_related("category")

        return context
