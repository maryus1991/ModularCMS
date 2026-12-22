from unittest.mock import patch

from django.contrib.admin import site as admin_site
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from department.models import Department
from event.models import Event
from form.models import Form, FormCategory
from post.models import Post, PostCategory

from .cache import (
    HOME_PAGE_CACHE_TIMEOUT,
    KEY_FOOTER,
    KEY_HEADER,
    KEY_HOME_PAGE_HTML,
    KEY_SITE,
    KEY_SOCIAL,
    PAGE_CACHE_KEYS,
    get_cached,
)
from .defaults import MAIN_PAGE_DEFAULTS, POST_PAGES_DEFAULTS, SITE_DEFAULTS
from .models import (
    Site,
    SiteDepartmentPages,
    SiteEventPages,
    SiteFooter,
    SiteFormsPages,
    SiteHeader,
    SiteMainPage,
    SitePostPages,
    SiteSocialMedia,
)
from .services import (
    get_all_singleton_instances,
    get_footer_settings,
    get_header_settings,
    get_page_settings,
    get_shared_layout_context,
    get_site_settings,
)
from .validators import validate_safe_link_url, validate_safe_svg

User = get_user_model()


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "modularcms-test-cache",
        }
    }
)
class DynamicSettingsArchitectureTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.superuser = User.objects.create_superuser(
            username="admin_tester",
            email="admin@example.com",
            password="StrongTestPassword123!",
        )

    def test_singletons_created_with_real_defaults_and_never_overwritten(self):
        instances = get_all_singleton_instances()
        self.assertEqual(instances["site"].name, SITE_DEFAULTS["name"])
        self.assertEqual(instances["main"].hero_title_line_1, MAIN_PAGE_DEFAULTS["hero_title_line_1"])
        self.assertEqual(instances["post"].list_title, POST_PAGES_DEFAULTS["list_title"])

        # Customize admin data and verify subsequent retrieval preserves it.
        instances["site"].brand_title = "عنوان سفارشی مدیر"
        instances["site"].save()
        cache.clear()

        refreshed = get_site_settings()
        self.assertEqual(refreshed["brand_title"], "عنوان سفارشی مدیر")
        self.assertEqual(Site.objects.count(), 1)

    def test_warm_cache_uses_zero_queries_for_settings(self):
        # Cold load populates cache.
        get_shared_layout_context("post")
        get_page_settings("department")
        get_page_settings("forms")
        get_page_settings("event")
        get_page_settings("main")

        # Warm load must hit zero SQL queries.
        with self.assertNumQueries(0):
            ctx = get_shared_layout_context("post")
            self.assertIn("site_settings", ctx)
            self.assertIn("header_settings", ctx)
            self.assertIn("footer_settings", ctx)
            self.assertIn("social_media", ctx)
            self.assertIn("page_settings", ctx)

    def test_targeted_cache_invalidation_on_commit(self):
        get_page_settings("post")
        get_page_settings("event")
        get_header_settings()
        get_footer_settings()

        event_obj = SiteEventPages.objects.get(singleton_key=1)
        with self.captureOnCommitCallbacks(execute=True):
            event_obj.list_title = "عنوان جدید رویدادها"
            event_obj.save()

        self.assertIsNone(get_cached(PAGE_CACHE_KEYS["event"]))
        # Post settings, header, and footer must stay cached!
        self.assertIsNotNone(get_cached(PAGE_CACHE_KEYS["post"]))
        self.assertIsNotNone(get_cached(KEY_HEADER))
        self.assertIsNotNone(get_cached(KEY_FOOTER))

    def test_site_update_invalidates_dependent_header_footer_and_home(self):
        get_site_settings()
        get_header_settings()
        get_footer_settings()
        cache.set(KEY_HOME_PAGE_HTML, "<html>cached</html>", timeout=HOME_PAGE_CACHE_TIMEOUT)

        site = Site.objects.get(singleton_key=1)
        with self.captureOnCommitCallbacks(execute=True):
            site.brand_subtitle = "زیرعنوان جدید"
            site.save()

        self.assertIsNone(get_cached(KEY_SITE))
        self.assertIsNone(get_cached(KEY_HEADER))
        self.assertIsNone(get_cached(KEY_FOOTER))
        self.assertIsNone(get_cached(KEY_HOME_PAGE_HTML))

    def test_admin_registers_only_site_and_redirects_changelist(self):
        unregistered = (
            SiteSocialMedia,
            SiteHeader,
            SiteFooter,
            SiteMainPage,
            SitePostPages,
            SiteDepartmentPages,
            SiteFormsPages,
            SiteEventPages,
        )
        self.assertIn(Site, admin_site._registry)
        for model in unregistered:
            self.assertNotIn(model, admin_site._registry)

        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:settings_site_changelist"))
        site = Site.objects.get(singleton_key=1)
        self.assertRedirects(response, reverse("admin:settings_site_change", args=[site.pk]))

    def test_unified_admin_rejects_partial_save_when_one_section_invalid(self):
        instances = get_all_singleton_instances()
        self.client.force_login(self.superuser)
        url = reverse("admin:settings_site_change", args=[instances["site"].pk])

        # Build POST payload from rendered initial values across all 9 forms.
        post_data = {}
        from .admin import SiteAdmin
        from django.contrib.admin import site as django_admin

        ma = SiteAdmin(Site, django_admin)
        forms_map = ma._build_forms(instances)
        for form in forms_map.values():
            for name, field in form.fields.items():
                key = f"{form.prefix}-{name}"
                val = form.initial.get(name, getattr(form.instance, name, ""))
                if val is not None and not hasattr(val, "file"):
                    post_data[key] = str(val)

        # Modify Site brand_title validly, but inject XSS SVG in social section.
        original_brand = instances["site"].brand_title
        post_data["site-brand_title"] = "نباید ذخیره شود"
        post_data["social-social_media_svg_3"] = "<svg><script>alert(1)</script></svg>"

        response = self.client.post(url, data=post_data)
        self.assertEqual(response.status_code, 200)
        instances["site"].refresh_from_db()
        self.assertEqual(instances["site"].brand_title, original_brand)

    def test_homepage_cache_timeout_is_24_hours(self):
        self.assertEqual(HOME_PAGE_CACHE_TIMEOUT, 86400)
        with patch("settings.views.set_cached") as mock_set:
            resp = self.client.get(reverse("settings:main"))
            self.assertEqual(resp.status_code, 200)
            mock_set.assert_called_once()
            _, kwargs = mock_set.call_args
            self.assertEqual(kwargs.get("timeout"), 86400)

    def test_validators_block_unsafe_svg_and_urls(self):
        validate_safe_svg('<svg viewBox="0 0 24 24"><rect x="1" y="1" width="10" height="10"/></svg>')
        with self.assertRaises(ValidationError):
            validate_safe_svg('<svg onload="alert(1)"></svg>')
        with self.assertRaises(ValidationError):
            validate_safe_svg('<svg><script>x()</script></svg>')
        with self.assertRaises(ValidationError):
            validate_safe_link_url("javascript:alert(1)")
        validate_safe_link_url("/posts/")
        validate_safe_link_url("https://example.com")

    def test_rust_template_engine_preserved_on_public_views(self):
        from department.views import DepartmentDetailView, DepartmentListView
        from event.views import EventDetailView, EventListView
        from form.views import FormDetailView, FormListView
        from post.views import PostDetailView, PostListView
        from settings.views import MainView

        for view_cls, expected_key in (
            (MainView, "main"),
            (PostListView, "post"),
            (PostDetailView, "post"),
            (DepartmentListView, "department"),
            (DepartmentDetailView, "department"),
            (FormListView, "forms"),
            (FormDetailView, "forms"),
            (EventListView, "event"),
            (EventDetailView, "event"),
        ):
            self.assertEqual(view_cls.template_engine, "rust")
            self.assertEqual(view_cls.page_settings_key, expected_key)
