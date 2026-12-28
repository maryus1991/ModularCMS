from django.db.models import Prefetch
from django.views.generic import DetailView, ListView

from common.jalali import to_gregorian_iso
from common.seo import (
    build_absolute_url,
    build_canonical_url,
    build_page_seo,
    parse_event_start_date_iso,
    resolve_canonical_origin,
)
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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(self.request, site_settings)
        page_obj = context.get("page_obj")
        page_num = page_obj.number if page_obj is not None else 1
        departments = list(context["items"])
        context["items"] = departments

        breadcrumbs = []
        rich_items = []
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "معاونت‌ها", build_canonical_url(origin, "department:list")))
            for dept in departments:
                rich_items.append(
                    {
                        "@type": "Organization",
                        "name": dept.name,
                        "url": build_canonical_url(origin, "department:detail", route_kwargs={"pk": dept.pk}),
                        "description": dept.short_description,
                        "logo": build_absolute_url(origin, dept.logo.url if dept.logo and dept.logo.name else ""),
                    }
                )

        context["seo"] = build_page_seo(
            self.request,
            page_type="department_list",
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=page_settings.get("list_seo_title") or page_settings.get("list_title", ""),
            description=page_settings.get("list_seo_description") or site_settings.get("seo_description"),
            route_name="department:list",
            page_number=page_num,
            breadcrumbs=breadcrumbs,
            rich_items=rich_items,
        )
        return context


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

        dept = self.object
        children = list(dept.children.all())
        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(self.request, site_settings)

        breadcrumbs = []
        dept_extra = {
            "children": children,
            "working_groups": working_groups,
            "objectives": objectives,
            "events_items": [],
            "posts_items": [],
        }
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "معاونت‌ها", build_canonical_url(origin, "department:list")))
            if dept.parent_id and dept.parent:
                breadcrumbs.append((dept.parent.name, build_canonical_url(origin, "department:detail", route_kwargs={"pk": dept.parent_id})))
            breadcrumbs.append((dept.name, build_canonical_url(origin, "department:detail", route_kwargs={"pk": dept.pk})))
            dept_extra["events_items"] = [
                {
                    "@type": "Event",
                    "name": ev.name,
                    "url": build_canonical_url(origin, "event:detail", route_kwargs={"pk": ev.pk}),
                    "description": ev.short_description,
                    "startDate": parse_event_start_date_iso(ev.start_date),
                    "location": {"@type": "Place", "name": ev.location} if ev.location else "",
                }
                for ev in events
            ]
            dept_extra["posts_items"] = [
                {
                    "@type": "BlogPosting",
                    "headline": p.name,
                    "name": p.name,
                    "url": build_canonical_url(origin, "post:detail", route_kwargs={"slug": p.slug}),
                    "description": p.short_description,
                    "datePublished": to_gregorian_iso(p.published_at) if p.published_at else "",
                    "articleSection": p.category.name if p.category_id else "",
                }
                for p in posts
            ]

        title = " | ".join(
            part
            for part in (
                dept.name,
                page_settings.get("detail_seo_middle", ""),
                page_settings.get("detail_seo_suffix", ""),
            )
            if part
        )
        context["seo"] = build_page_seo(
            self.request,
            page_type="department_detail",
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=title,
            description=dept.short_description,
            image_url=dept.logo.url if dept.logo and dept.logo.name else "",
            route_name="department:detail",
            route_kwargs={"pk": dept.pk},
            breadcrumbs=breadcrumbs,
            department=dept,
            department_extra=dept_extra,
        )
        return context
