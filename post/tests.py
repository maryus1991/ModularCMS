import json

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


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
