from django.db.models import Prefetch
from django.views.generic import DetailView, ListView

from common.views import BaseTemplateView
from event.models import Event
from post.models import Post
from settings.mixins import SitePageSettingsMixin

from .models import Department, DepartmentCoreObjective, DepartmentSpecializedWorkingGroup


class DepartmentListView(SitePageSettingsMixin, BaseTemplateView, ListView):
    """Return all active departments with only the fields rendered in the list."""

    paginate_by = 33
    page_settings_key = "department"
    queryset = Department.active.only(
        "id",
        "name",
        "logo",
        "short_description",
        "sort_number",
        "created_at",
    ).order_by("-sort_number", "-pk")
    context_object_name = "items"
    template_name = "department/list.html"


class DepartmentDetailView(SitePageSettingsMixin, BaseTemplateView, DetailView):
    """Return an active department with strictly scoped prefetches and zero N+1 queries."""

    page_settings_key = "department"
    queryset = (
        Department.active.select_related("parent")
        .only(
            "id",
            "name",
            "logo",
            "short_description",
            "description",
            "parent_id",
            "parent__id",
            "parent__name",
        )
        .prefetch_related(
            Prefetch(
                "specialized_working_group",
                queryset=DepartmentSpecializedWorkingGroup.active.only(
                    "id",
                    "name",
                    "short_description",
                    "department_id",
                ),
            ),
            Prefetch(
                "core_objective",
                queryset=DepartmentCoreObjective.active.only(
                    "id",
                    "title",
                    "description",
                    "department_id",
                ),
            ),
            Prefetch(
                "children",
                queryset=Department.active.only(
                    "id",
                    "name",
                    "parent_id",
                ),
            ),
            Prefetch(
                "events",
                queryset=Event.active.only(
                    "id",
                    "name",
                    "short_description",
                    "location",
                    "start_date",
                    "department_id",
                ),
            ),
            Prefetch(
                "posts",
                queryset=Post.active.select_related("category").only(
                    "id",
                    "slug",
                    "name",
                    "short_description",
                    "published_at",
                    "created_at",
                    "department_id",
                    "category_id",
                    "category__id",
                    "category__name",
                ),
            ),
        )
    )
    context_object_name = "items"
    template_name = "department/deputy.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        posts = list(self.object.posts.all())
        events = list(self.object.events.all())
        working_groups = list(self.object.specialized_working_group.all())
        objectives = list(self.object.core_objective.all())

        context["other_departments"] = (
            Department.active.exclude(pk=self.object.pk)
            .only("id", "name")[:6]
        )
        # Derive counts from already-prefetched active collections to avoid a
        # 4-way LEFT OUTER JOIN COUNT(DISTINCT ...) query.
        context["department_data"] = {
            "events_count": len(events),
            "posts_count": len(posts),
            "specialized_working_group_count": len(working_groups),
            "core_objective_count": len(objectives),
        }
        context["posts"] = posts
        return context
