from django.test import TestCase, override_settings
from django.urls import reverse

from settings.services import get_shared_layout_context


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "robots-tests-cache",
        }
    }
)
class RobotsTxtTests(TestCase):
    def test_robots_txt_content_headers_and_zero_queries(self):
        get_shared_layout_context()
        with self.assertNumQueries(0):
            resp = self.client.get(reverse("robots_txt"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(reverse("robots_txt"), "/robots.txt")
        self.assertTrue(resp["Content-Type"].startswith("text/plain"))
        self.assertNotIn("X-Robots-Tag", resp)
        body = resp.content.decode("utf-8")
        self.assertIn("User-agent: *", body)
        self.assertIn("Allow: /", body)
        self.assertIn("Disallow: /admin/", body)
        self.assertIn("Disallow: /panel-admin/", body)
        self.assertIn("Disallow: /login/", body)
        self.assertIn("Disallow: /_nested_admin/", body)
        self.assertIn("Disallow: /ckeditor5/", body)
        self.assertIn("Disallow: /forms/*/upload", body)
        self.assertIn("Sitemap: https://testserver/sitemap.xml", body)

    def test_robots_txt_rejects_post(self):
        resp = self.client.post(reverse("robots_txt"))
        self.assertEqual(resp.status_code, 405)
