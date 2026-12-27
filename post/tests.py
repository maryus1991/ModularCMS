import json

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse

from department.models import Department
from post.models import Post, PostCategory


class CKEditorConfigAndAdminTests(TestCase):
    def test_ckeditor_configs_have_no_nulls_and_valid_resize_options(self):
        def assert_no_nulls(value, path=""):
            self.assertIsNotNone(
                value,
                f"django-ckeditor-5 0.2.20 JSON.parse reviver crashes on null at {path}",
            )
            if isinstance(value, dict):
                for key, item in value.items():
                    assert_no_nulls(item, f"{path}.{key}")
            elif isinstance(value, list):
                for idx, item in enumerate(value):
                    assert_no_nulls(item, f"{path}[{idx}]")

        valid_icons = {"small", "medium", "large", "custom", "original"}
        for name, cfg in settings.CKEDITOR_5_CONFIGS.items():
            assert_no_nulls(cfg, name)
            json.dumps(cfg)
            for opt in cfg.get("image", {}).get("resizeOptions", []):
                self.assertIn(opt.get("icon"), valid_icons)

    def test_post_admin_add_page_renders_ckeditor_assets_and_config(self):
        admin_user = get_user_model().objects.create_superuser(
            username="cke_admin",
            email="cke@example.com",
            password="StrongPassword123!",
        )
        self.client.force_login(admin_user)
        resp = self.client.get(reverse("admin:post_post_add"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "django_ckeditor_5/dist/styles.css")
        self.assertContains(resp, "django_ckeditor_5/dist/bundle.js")
        self.assertContains(resp, "django_ckeditor_5/dist/translations/fa.js")
        self.assertContains(resp, 'id="id_description_script"')
        self.assertNotContains(resp, '"value": null')


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "post-slug-tests-cache",
        }
    }
)
class PostDetailSlugURLTests(TestCase):
    def setUp(self):
        cache.clear()
        self.dept = Department.objects.create(
            name="معاونت تستی",
            short_description="خلاصه",
            description="<p>شرح</p>",
            show_in_main_page=True,
        )
        self.cat = PostCategory.objects.create(name="اخبار", slug="news")
        self.post = Post.objects.create(
            name="خبر تستی با اسلاگ",
            slug="test-slug-post",
            category=self.cat,
            department=self.dept,
            short_description="خلاصه خبر",
            description="<p>متن کامل</p>",
        )

    def test_post_detail_resolves_by_slug_and_rejects_numeric_pk_lookup(self):
        detail_url = reverse("post:detail", kwargs={"slug": self.post.slug})
        self.assertEqual(detail_url, f"/posts/{self.post.slug}/detail")

        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.post.name)

        # Numeric ID no longer matches this post's detail URL
        self.assertEqual(self.client.get(f"/posts/{self.post.pk}/detail").status_code, 404)

    def test_public_templates_link_to_post_detail_by_slug(self):
        detail_url = reverse("post:detail", args=[self.post.slug])
        for url in (
            reverse("settings:main"),
            reverse("post:list"),
            reverse("department:detail", args=[self.dept.pk]),
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed GET {url}")
            self.assertContains(resp, f'href="{detail_url}"')
            self.assertNotContains(resp, f'/posts/{self.post.pk}/detail')

    def test_post_detail_reverse_requires_slug(self):
        # Verify slug kwarg resolves and invalid non-slug value fails
        self.assertEqual(reverse("post:detail", args=["my-post-1"]), "/posts/my-post-1/detail")
        with self.assertRaises(NoReverseMatch):
            reverse("post:detail", args=["bad/slug"])
