from django.urls import reverse
from django.views.generic import DetailView, ListView

from common.jalali import to_gregorian_iso
from common.seo import (
    build_absolute_url,
    build_canonical_url,
    build_page_seo,
    resolve_canonical_origin,
)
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
        categories = list(PostCategory.active.only("id", "name", "slug").order_by("-sort_number", "-pk"))
        context["categories"] = categories

        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(self.request, site_settings)
        page_obj = context.get("page_obj")
        page_num = page_obj.number if page_obj is not None else 1
        posts = list(context["items"])
        context["items"] = posts

        cat_pk = self.kwargs.get("pk")
        if cat_pk is not None:
            active_cat = next((c for c in categories if c.pk == cat_pk), None)
            title = (
                f"{active_cat.name} | {page_settings.get('list_seo_title', '')}".strip(" |")
                if active_cat
                else page_settings.get("list_seo_title", "")
            )
            robots_override = None if active_cat else "noindex, follow"
            route_name = "post:list-by-category"
            route_kwargs = {"pk": cat_pk}
            page_type = "post_category"
            about_name = active_cat.name if active_cat else ""
        else:
            active_cat = None
            title = page_settings.get("list_seo_title") or page_settings.get("list_title", "")
            robots_override = None
            route_name = "post:list"
            route_kwargs = None
            page_type = "post_list"
            about_name = ""

        breadcrumbs = []
        rich_items = []
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "اخبار و مقالات", build_canonical_url(origin, "post:list")))
            if active_cat:
                breadcrumbs.append((active_cat.name, build_canonical_url(origin, "post:list-by-category", route_kwargs={"pk": active_cat.pk})))
            for p in posts:
                rich_items.append(
                    {
                        "@type": p.schema_type if p.schema_type in {"Article", "BlogPosting", "NewsArticle"} else "BlogPosting",
                        "headline": p.name,
                        "name": p.name,
                        "url": build_canonical_url(origin, "post:detail", route_kwargs={"slug": p.slug}),
                        "description": p.short_description,
                        "datePublished": to_gregorian_iso(p.published_at) if p.published_at else "",
                        "image": build_absolute_url(origin, p.image.url if p.image else (p.logo.url if p.logo else "")),
                        "articleSection": p.category.name if p.category_id else "",
                    }
                )

        context["seo"] = build_page_seo(
            self.request,
            page_type=page_type,
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=title,
            description=page_settings.get("list_seo_description") or site_settings.get("seo_description"),
            route_name=route_name,
            route_kwargs=route_kwargs,
            page_number=page_num,
            robots_override=robots_override,
            breadcrumbs=breadcrumbs,
            rich_items=rich_items,
            about_name=about_name,
        )
        return context


class PostDetailView(SitePageSettingsMixin, BaseTemplateView, DetailView):
    """Return the active post object with category and department eager-loaded."""

    page_settings_key = "post"
    queryset = Post.active.select_related("category", "department")
    context_object_name = "items"
    template_name = "post/detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        post = self.object
        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(self.request, site_settings)

        breadcrumbs = []
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "اخبار و مقالات", build_canonical_url(origin, "post:list")))
            if post.category_id:
                breadcrumbs.append((post.category.name, build_canonical_url(origin, "post:list-by-category", route_kwargs={"pk": post.category_id})))
            breadcrumbs.append((post.name, build_canonical_url(origin, "post:detail", route_kwargs={"slug": post.slug})))

        image_url = ""
        if post.image and post.image.name:
            image_url = post.image.url
        elif post.logo and post.logo.name:
            image_url = post.logo.url

        context["seo"] = build_page_seo(
            self.request,
            page_type="post_detail",
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=post.seo_title or post.name,
            description=post.seo_description or post.short_description,
            image_url=image_url,
            route_name="post:detail",
            route_kwargs={"slug": post.slug},
            breadcrumbs=breadcrumbs,
            post=post,
        )
        return context
