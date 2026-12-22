from django.db.models import Count, Prefetch, Q
from django.views.generic import DetailView, ListView

from common.views import BaseTemplateView
from event.models import Event
from settings.mixins import SitePageSettingsMixin

from .models import Department, DepartmentCoreObjective, DepartmentSpecializedWorkingGroup


class DepartmentListView(SitePageSettingsMixin, BaseTemplateView, ListView):
    """Return all active departments without loading heavy CKEditor bodies."""

    paginate_by = 33
    page_settings_key = "department"
    queryset = (
        Department.active.select_related("parent")
        .only(
            "id",
            "name",
            "logo",
            "short_description",
            "sort_number",
            "created_at",
            "parent_id",
            "parent__id",
            "parent__name",
        )
    )
    context_object_name = "items"
    template_name = "department/list.html"


class DepartmentDetailView(SitePageSettingsMixin, BaseTemplateView, DetailView):
    """Return an active department with prefetched children, events, groups, and objectives."""

    page_settings_key = "department"
    queryset = (
        Department.active.select_related("parent")
        .prefetch_related(
            Prefetch("specialized_working_group", queryset=DepartmentSpecializedWorkingGroup.active.all()),
            Prefetch("core_objective", queryset=DepartmentCoreObjective.active.all()),
            Prefetch("children", queryset=Department.active.only("id", "name", "short_description", "parent_id")),
            Prefetch("events", queryset=Event.active.only("id", "name", "short_description", "location", "start_date", "logo", "department_id")),
        )
    )
    context_object_name = "items"
    template_name = "department/deputy.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["other_departments"] = (
            Department.active.exclude(pk=self.object.pk)
            .only("id", "name", "logo", "short_description")[:6]
        )
        # Filter on the related relations rather than on the Department row itself.
        context["department_data"] = Department.active.filter(pk=self.object.pk).aggregate(
            events_count=Count("events", distinct=True, filter=Q(events__is_active=True, events__is_deleted=False)),
            posts_count=Count("posts", distinct=True, filter=Q(posts__is_active=True, posts__is_deleted=False)),
            specialized_working_group_count=Count(
                "specialized_working_group",
                distinct=True,
                filter=Q(
                    specialized_working_group__is_active=True,
                    specialized_working_group__is_deleted=False,
                ),
            ),
            core_objective_count=Count(
                "core_objective",
                distinct=True,
                filter=Q(core_objective__is_active=True, core_objective__is_deleted=False),
            ),
        )
        context["posts"] = (
            self.object.posts.filter(is_active=True, is_deleted=False)
            .select_related("category")
            .defer("description")
        )
        return context
