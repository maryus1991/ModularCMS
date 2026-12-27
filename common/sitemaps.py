from django.contrib.sitemaps import Sitemap
from django.db.models import Max
from django.urls import reverse

from department.models import Department
from event.models import Event
from form.models import Form
from post.models import Post


_SECTION_MODELS = {
    "department:list": Department,
    "post:list": Post,
    "event:list": Event,
    "form:list": Form,
}


class SectionListSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.9

    def items(self):
        return tuple(_SECTION_MODELS)

    def location(self, item):
        return reverse(item)

    def lastmod(self, item):
        return _SECTION_MODELS[item].active.aggregate(latest=Max("updated_at"))["latest"]


class DepartmentSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Department.active.only("id", "updated_at").order_by("-sort_number", "-pk")

    def location(self, obj):
        return reverse("department:detail", kwargs={"pk": obj.pk})

    def lastmod(self, obj):
        return obj.updated_at


class PostSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Post.active.only("id", "slug", "updated_at").order_by("-sort_number", "-pk")

    def location(self, obj):
        return reverse("post:detail", kwargs={"slug": obj.slug})

    def lastmod(self, obj):
        return obj.updated_at


class EventSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Event.active.only("id", "updated_at").order_by("-sort_number", "-pk")

    def location(self, obj):
        return reverse("event:detail", kwargs={"pk": obj.pk})

    def lastmod(self, obj):
        return obj.updated_at


class FormSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Form.active.only("id", "updated_at").order_by("-sort_number", "-pk")

    def location(self, obj):
        return reverse("form:detail", kwargs={"pk": obj.pk})

    def lastmod(self, obj):
        return obj.updated_at


SITEMAPS = {
    "sections": SectionListSitemap,
    "departments": DepartmentSitemap,
    "posts": PostSitemap,
    "events": EventSitemap,
    "forms": FormSitemap,
}
