import xml.etree.ElementTree as ET

from django.test import TestCase
from django.urls import reverse

from department.models import Department
from event.models import Event
from form.models import Form, FormCategory
from post.models import Post, PostCategory

_SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def _parse_urls(xml_bytes: bytes) -> dict[str, dict[str, str | None]]:
    root = ET.fromstring(xml_bytes)
    result = {}
    for url_el in root.findall("sm:url", _SITEMAP_NS):
        loc = url_el.findtext("sm:loc", namespaces=_SITEMAP_NS)
        lastmod = url_el.findtext("sm:lastmod", namespaces=_SITEMAP_NS)
        changefreq = url_el.findtext("sm:changefreq", namespaces=_SITEMAP_NS)
        priority = url_el.findtext("sm:priority", namespaces=_SITEMAP_NS)
        result[loc] = {
            "lastmod": lastmod,
            "changefreq": changefreq,
            "priority": priority,
        }
    return result


class SitemapTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(
            name="معاونت فعال",
            short_description="خلاصه",
            description="<p>شرح</p>",
        )
        self.inactive_dept = Department.objects.create(
            name="معاونت غیرفعال",
            short_description="خلاصه",
            description="<p>شرح</p>",
            is_active=False,
        )
        self.deleted_dept = Department.objects.create(
            name="معاونت حذف‌شده",
            short_description="خلاصه",
            description="<p>شرح</p>",
            is_deleted=True,
        )

        self.post_cat = PostCategory.objects.create(name="اخبار", slug="news")
        self.post = Post.objects.create(
            name="خبر فعال",
            slug="active-post",
            category=self.post_cat,
            department=self.dept,
            short_description="خلاصه",
            description="<p>متن</p>",
        )
        self.inactive_post = Post.objects.create(
            name="خبر غیرفعال",
            slug="inactive-post",
            category=self.post_cat,
            short_description="خلاصه",
            description="<p>متن</p>",
            is_active=False,
        )
        self.deleted_post = Post.objects.create(
            name="خبر حذف‌شده",
            slug="deleted-post",
            category=self.post_cat,
            short_description="خلاصه",
            description="<p>متن</p>",
            is_deleted=True,
        )

        self.event = Event.objects.create(
            name="رویداد فعال",
            short_description="خلاصه",
            description="<p>شرح</p>",
            location="سالن",
            start_date="1405/01/01",
            presenter="برگزارکننده",
            department=self.dept,
        )
        self.inactive_event = Event.objects.create(
            name="رویداد غیرفعال",
            short_description="خلاصه",
            description="<p>شرح</p>",
            location="سالن",
            start_date="1405/01/01",
            presenter="برگزارکننده",
            is_active=False,
        )
        self.deleted_event = Event.objects.create(
            name="رویداد حذف‌شده",
            short_description="خلاصه",
            description="<p>شرح</p>",
            location="سالن",
            start_date="1405/01/01",
            presenter="برگزارکننده",
            is_deleted=True,
        )

        self.form_cat = FormCategory.objects.create(name="عمومی", slug="general")
        self.form = Form.objects.create(
            name="فرم فعال",
            slug="active-form",
            tag="reg",
            category=self.form_cat,
            department=self.dept,
            event=self.event,
            short_description="خلاصه",
            description="<p>شرح</p>",
        )
        self.inactive_form = Form.objects.create(
            name="فرم غیرفعال",
            slug="inactive-form",
            tag="reg",
            category=self.form_cat,
            short_description="خلاصه",
            description="<p>شرح</p>",
            is_active=False,
        )
        self.deleted_form = Form.objects.create(
            name="فرم حذف‌شده",
            slug="deleted-form",
            tag="reg",
            category=self.form_cat,
            short_description="خلاصه",
            description="<p>شرح</p>",
            is_deleted=True,
        )

    def test_combined_sitemap_includes_only_active_urls_and_valid_xml(self):
        resp = self.client.get(reverse("sitemap"))
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp["Content-Type"].startswith("application/xml"))
        self.assertEqual(resp["X-Robots-Tag"], "noindex, noodp, noarchive")
        self.assertIn("Last-Modified", resp)

        urls = _parse_urls(resp.content)
        expected = {
            f"http://testserver{reverse('department:list')}",
            f"http://testserver{reverse('post:list')}",
            f"http://testserver{reverse('event:list')}",
            f"http://testserver{reverse('form:list')}",
            f"http://testserver{reverse('department:detail', kwargs={'pk': self.dept.pk})}",
            f"http://testserver{reverse('post:detail', kwargs={'slug': self.post.slug})}",
            f"http://testserver{reverse('event:detail', kwargs={'pk': self.event.pk})}",
            f"http://testserver{reverse('form:detail', kwargs={'pk': self.form.pk})}",
        }
        self.assertEqual(set(urls.keys()), expected)

        for loc, meta in urls.items():
            self.assertRegex(meta["lastmod"], r"^\d{4}-\d{2}-\d{2}$", f"Invalid lastmod for {loc}")

        excluded = {
            f"http://testserver{reverse('department:detail', kwargs={'pk': self.inactive_dept.pk})}",
            f"http://testserver{reverse('department:detail', kwargs={'pk': self.deleted_dept.pk})}",
            f"http://testserver{reverse('post:detail', kwargs={'slug': self.inactive_post.slug})}",
            f"http://testserver{reverse('post:detail', kwargs={'slug': self.deleted_post.slug})}",
            f"http://testserver{reverse('event:detail', kwargs={'pk': self.inactive_event.pk})}",
            f"http://testserver{reverse('event:detail', kwargs={'pk': self.deleted_event.pk})}",
            f"http://testserver{reverse('form:detail', kwargs={'pk': self.inactive_form.pk})}",
            f"http://testserver{reverse('form:detail', kwargs={'pk': self.deleted_form.pk})}",
            f"http://testserver{reverse('form:upload', kwargs={'pk': self.form.pk})}",
        }
        self.assertTrue(excluded.isdisjoint(urls.keys()))

    def test_section_sitemaps_and_unknown_section(self):
        cases = {
            "sections": {
                f"http://testserver{reverse('department:list')}",
                f"http://testserver{reverse('post:list')}",
                f"http://testserver{reverse('event:list')}",
                f"http://testserver{reverse('form:list')}",
            },
            "departments": {
                f"http://testserver{reverse('department:detail', kwargs={'pk': self.dept.pk})}",
            },
            "posts": {
                f"http://testserver{reverse('post:detail', kwargs={'slug': self.post.slug})}",
            },
            "events": {
                f"http://testserver{reverse('event:detail', kwargs={'pk': self.event.pk})}",
            },
            "forms": {
                f"http://testserver{reverse('form:detail', kwargs={'pk': self.form.pk})}",
            },
        }
        for section, expected in cases.items():
            url = reverse("django.contrib.sitemaps.views.sitemap", kwargs={"section": section})
            self.assertEqual(url, f"/sitemap-{section}.xml")
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(resp["Content-Type"].startswith("application/xml"))
            self.assertEqual(set(_parse_urls(resp.content).keys()), expected)

        self.assertEqual(self.client.get("/sitemap-unknown.xml").status_code, 404)

    def test_empty_sitemap_returns_valid_xml(self):
        Form.objects.all().delete()
        Event.objects.all().delete()
        Post.objects.all().delete()
        Department.objects.all().delete()

        resp = self.client.get(reverse("sitemap"))
        self.assertEqual(resp.status_code, 200)
        urls = _parse_urls(resp.content)
        self.assertEqual(
            set(urls.keys()),
            {
                f"http://testserver{reverse('department:list')}",
                f"http://testserver{reverse('post:list')}",
                f"http://testserver{reverse('event:list')}",
                f"http://testserver{reverse('form:list')}",
            },
        )
        for meta in urls.values():
            self.assertIsNone(meta["lastmod"])

    def test_sitemap_query_count_is_constant(self):
        with self.assertNumQueries(12):
            resp1 = self.client.get(reverse("sitemap"))
        self.assertEqual(resp1.status_code, 200)

        for i in range(5):
            dept = Department.objects.create(
                name=f"Dept {i}", short_description="s", description="<p>d</p>"
            )
            Post.objects.create(
                name=f"Post {i}",
                slug=f"extra-post-{i}",
                category=self.post_cat,
                department=dept,
                short_description="s",
                description="<p>d</p>",
            )
            Event.objects.create(
                name=f"Event {i}",
                short_description="s",
                description="<p>d</p>",
                location="Hall",
                start_date="1405/01/02",
                presenter="P",
                department=dept,
            )
            Form.objects.create(
                name=f"Form {i}",
                slug=f"extra-form-{i}",
                tag="t",
                category=self.form_cat,
                department=dept,
                short_description="s",
                description="<p>d</p>",
            )

        with self.assertNumQueries(12):
            resp2 = self.client.get(reverse("sitemap"))
        self.assertEqual(resp2.status_code, 200)
