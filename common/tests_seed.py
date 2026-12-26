"""Tests for common.seed media generation, datasets, seeders, and seed_demo command."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from common.jalali import parse_and_format_start_date
from common.seed.data import (
    DEMO_DEPARTMENTS,
    DEMO_EVENTS,
    DEMO_FORMS,
    DEMO_POSTS,
    DEMO_SEED_PREFIX,
    DEMO_SITE_TAG,
    DEMO_USERS,
)
from common.seed.media import build_demo_image
from common.seed.seeders import reset_content, reset_forms
from common.validators import validate_image_content
from department.models import Department
from event.models import Event
from form.forms import validate_dynamic_submission, validate_uploaded_file
from form.models import Form, FormAnswer, FormCategory, FormField
from form.views import _fetch_form_bundle_single_query
from post.models import Post, PostCategory
from settings.admin_views import _build_settings_forms
from settings.models import (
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
from settings.services import get_all_singleton_instances

User = get_user_model()


class DemoMediaTests(TestCase):
    def test_build_demo_image_enforces_size_limit_and_extension_format(self):
        for filename, max_kb in (
            ("dept.jpg", 48),
            ("favicon.png", 48),
            ("banner.webp", 60),
            ("noext", 50),
        ):
            content = build_demo_image(filename, "#3B3B85", "#236535", width=960, height=540, max_kb=max_kb)
            self.assertLessEqual(content.size, max_kb * 1024, f"{filename} exceeded {max_kb}KB")
            validate_image_content(content)
            # Only validate extension match on explicit allowed extensions
            if "." in content.name:
                _, err = validate_uploaded_file(content)
                self.assertIsNone(err, f"{content.name} failed upload validation: {err}")


class SeedDemoCommandTests(TestCase):
    def setUp(self):
        cache.clear()
        self.media_dir = tempfile.mkdtemp(prefix="modularcms_seed_test_")
        self.override = override_settings(
            MEDIA_ROOT=self.media_dir,
            CACHES={
                "default": {
                    "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                    "LOCATION": "seed-demo-test-cache",
                }
            },
        )
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)
        cache.clear()

    def _run_seed(self, *args: str) -> str:
        out = StringIO()
        with patch.dict(os.environ, {"DEMO_SEED_PASSWORD": "TestSeedPassword!23"}):
            call_command("seed_demo", *args, stdout=out)
        return out.getvalue()

    def test_full_seed_creates_valid_data_all_singletons_and_envelope_answers(self):
        self._run_seed("--all")

        # Counts match datasets
        self.assertEqual(Department.objects.count(), len(DEMO_DEPARTMENTS))
        self.assertEqual(User.objects.filter(username__in=[u["username"] for u in DEMO_USERS]).count(), len(DEMO_USERS))
        self.assertEqual(Post.objects.count(), len(DEMO_POSTS))
        self.assertEqual(Event.objects.count(), len(DEMO_EVENTS))
        self.assertEqual(Form.objects.count(), len(DEMO_FORMS))

        expected_submissions = sum(len(spec["submissions"]) for spec in DEMO_FORMS)
        self.assertEqual(FormAnswer.objects.count(), expected_submissions)

        # All 9 settings singletons exist with real media on Site and no broken default icons
        for model in (
            Site,
            SiteSocialMedia,
            SiteHeader,
            SiteFooter,
            SiteMainPage,
            SitePostPages,
            SiteDepartmentPages,
            SiteFormsPages,
            SiteEventPages,
        ):
            self.assertEqual(model.objects.filter(singleton_key=1).count(), 1, f"Missing singleton {model.__name__}")

        site = Site.objects.get(singleton_key=1)
        self.assertEqual(site.tag, DEMO_SITE_TAG)
        self.assertTrue(default_storage.exists(site.logo.name))
        self.assertTrue(default_storage.exists(site.favicon.name))

        social = SiteSocialMedia.objects.get(singleton_key=1)
        self.assertEqual(social.social_media_icon_1.name, "")

        # Every department logo is <= 50 KB on disk
        for dept in Department.objects.all():
            self.assertTrue(default_storage.exists(dept.logo.name))
            self.assertLessEqual(dept.logo.size, 50 * 1024)

        # Every event start_date parses cleanly to numeric Jalali (never raw ISO YYYY-MM-DD...)
        for ev in Event.objects.all():
            formatted = parse_and_format_start_date(ev.start_date)
            self.assertNotEqual(formatted, ev.start_date)
            self.assertIn("/", formatted)

        # At least one FormField carries a real reference attachment
        self.assertTrue(FormField.objects.exclude(file="").exists())
        for field in FormField.objects.exclude(file=""):
            self.assertTrue(default_storage.exists(field.file.name))

        # Every seeded FormAnswer uses the unified FormDetailView envelope and validates cleanly
        now = timezone.now()
        seen_days_in_window = set()
        for ans in FormAnswer.objects.select_related("field", "field__form"):
            payload = ans.json
            form = ans.field.form
            self.assertEqual(payload["form_id"], form.pk)
            self.assertTrue(payload["submission_ref"].startswith(f"form-{form.pk}-demo-"))
            self.assertTrue(payload["seed_key"].startswith(DEMO_SEED_PREFIX))
            self.assertIsInstance(payload["answers"], dict)
            self.assertGreater(len(payload["answers"]), 0)

            age_days = (now.date() - timezone.localtime(ans.created_at).date()).days
            if 0 <= age_days <= 6:
                seen_days_in_window.add(age_days)

            # Verify anchor field matches FormDetailView's first active field
            bundle = _fetch_form_bundle_single_query(form.pk)
            if bundle is not None:
                self.assertEqual(ans.field_id, bundle["fields"][0]["id"])
                non_file_answers = {}
                file_field_ids = set()
                for fid_str, val in payload["answers"].items():
                    if isinstance(val, dict) and "file_path" in val:
                        file_field_ids.add(int(fid_str))
                        self.assertTrue(default_storage.exists(val["file_path"]))
                        self.assertEqual(val["file_url"], default_storage.url(val["file_path"]))
                        with default_storage.open(val["file_path"], "rb") as fh:
                            file_obj = ContentFile(fh.read(), name=val["filename"])
                            _, ferr = validate_uploaded_file(file_obj)
                            self.assertIsNone(ferr)
                    else:
                        non_file_answers[fid_str] = val
                _, errors = validate_dynamic_submission(
                    bundle["fields"],
                    non_file_answers,
                    uploaded_file_field_ids=file_field_ids,
                )
                self.assertEqual(errors, {}, f"Invalid seeded answers for {form.slug}: {errors}")

        # Dashboard 7-day activity chart covers almost every day (all 7 days in dataset)
        self.assertGreaterEqual(len(seen_days_in_window), 6)

        # Idempotency: re-running creates 0 duplicate records and keeps demo password intact
        admin_user = User.objects.get(username="demo_admin")
        self.assertTrue(admin_user.check_password("TestSeedPassword!23"))
        with patch.dict(os.environ, {"DEMO_SEED_PASSWORD": "DifferentPassword!99"}):
            out = StringIO()
            call_command("seed_demo", "--all", stdout=out)
        self.assertEqual(Department.objects.count(), len(DEMO_DEPARTMENTS))
        self.assertEqual(FormAnswer.objects.count(), expected_submissions)
        admin_user.refresh_from_db()
        self.assertTrue(admin_user.check_password("TestSeedPassword!23"))

        # Verify custom admin panel views + unified settings render cleanly against seeded data
        self.client.force_login(admin_user)
        for url in (
            reverse("admin_panel:dashboard"),
            reverse("admin_panel:form_list"),
            reverse("admin_panel:form_list") + "?window=open",
            reverse("admin_panel:form_list") + "?window=upcoming",
            reverse("admin_panel:form_list") + "?window=expired",
            reverse("admin_panel:form_answer_list"),
            reverse("admin_panel:settings_edit"),
            reverse("settings:main"),
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"GET {url} failed")

        sample_ans = FormAnswer.objects.filter(field__form__slug="demo-form-collaboration").first()
        detail_resp = self.client.get(reverse("admin_panel:form_answer_detail", args=[sample_ans.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        detail_html = detail_resp.content.decode("utf-8")
        self.assertNotIn("داده خام قدیمی", detail_html)
        self.assertIn("demo-resume-amir.txt", detail_html)

        # Unified settings save succeeds with no missing-file FileNotFoundError
        instances = get_all_singleton_instances()
        forms_map = _build_settings_forms(instances)
        post_data = {}
        for prefix, form_obj in forms_map.items():
            for fname in form_obj.fields:
                if fname in ("logo", "favicon", "hero_banner_image") or fname.startswith("social_media_icon_"):
                    continue
                val = form_obj.initial.get(fname, getattr(form_obj.instance, fname, ""))
                if val is None:
                    continue
                if hasattr(val, "pk"):
                    val = val.pk
                elif isinstance(val, bool):
                    if val:
                        post_data[f"{prefix}-{fname}"] = "on"
                    continue
                post_data[f"{prefix}-{fname}"] = val
        save_resp = self.client.post(
            reverse("admin_panel:settings_edit"),
            data={"settings_payload": json.dumps(post_data)},
        )
        self.assertEqual(save_resp.status_code, 302)

    def test_existing_non_demo_site_is_preserved_without_integrity_error(self):
        existing_site = Site.objects.create(
            singleton_key=1,
            tag="custom-prod-site",
            name="سایت واقعی",
            brand_title="برند واقعی",
            logo="",
            favicon="",
        )
        self._run_seed("--content")
        existing_site.refresh_from_db()
        self.assertEqual(existing_site.tag, "custom-prod-site")
        self.assertEqual(existing_site.name, "سایت واقعی")
        self.assertEqual(Site.objects.count(), 1)
        self.assertEqual(SiteHeader.objects.count(), 1)
        self.assertEqual(SiteFooter.objects.count(), 1)

    def test_reset_preserves_non_demo_records_and_cleans_demo_files(self):
        self._run_seed("--all")

        # Create non-demo user, non-demo post in a demo category, non-demo FormAnswer on a demo form,
        # and customize SiteHeader to verify nothing non-demo is cascade-deleted or triggers ProtectedError.
        real_user = User.objects.create_user(username="real_owner", password="RealPassword!123")
        demo_cat = PostCategory.objects.get(slug="demo-youth-empowerment")
        real_post = Post.objects.create(
            name="خبر واقعی غیردمو",
            slug="real-non-demo-post",
            category=demo_cat,
            short_description="خلاصه",
            description="<p>متن</p>",
            logo=build_demo_image("real-logo.jpg", max_kb=40),
            image=build_demo_image("real-cover.jpg", include_logo=False, max_kb=40),
        )
        demo_form = Form.objects.get(slug="demo-form-feedback")
        anchor_field = demo_form.fields.order_by("sort_number", "id").first()
        real_answer = FormAnswer.objects.create(
            field=anchor_field,
            json={
                "form_id": demo_form.pk,
                "submission_ref": "form-real-001",
                "answers": {str(anchor_field.pk): "پیام واقعی کاربر"},
            },
            description="پاسخ واقعی",
        )
        header = SiteHeader.objects.get(singleton_key=1)
        header.link_1_name = "صفحه نخست سفارشی"
        header.save(update_fields=["link_1_name"])

        # Track a demo answer file and verify reset_forms removes it from storage
        demo_file_ans = FormAnswer.objects.filter(
            field__form__slug="demo-form-collaboration"
        ).exclude(file="").first()
        self.assertIsNotNone(demo_file_ans)
        demo_file_path = demo_file_ans.file.name
        self.assertTrue(default_storage.exists(demo_file_path))

        # Direct reset_forms + reset_content must succeed without ProtectedError
        r_forms = reset_forms()
        self.assertGreaterEqual(r_forms.get("forms_skipped", 0), 1)
        self.assertFalse(default_storage.exists(demo_file_path))
        self.assertTrue(FormAnswer.objects.filter(pk=real_answer.pk).exists())
        self.assertTrue(FormCategory.objects.filter(pk=demo_form.category_id).exists())

        reset_content()
        self.assertTrue(Post.objects.filter(pk=real_post.pk).exists())
        self.assertTrue(PostCategory.objects.filter(pk=demo_cat.pk).exists())
        header.refresh_from_db()
        self.assertEqual(header.link_1_name, "صفحه نخست سفارشی")

        # Full --reset --all re-seeds cleanly while preserving all non-demo records
        self._run_seed("--reset", "--all")
        self.assertTrue(User.objects.filter(pk=real_user.pk).exists())
        self.assertTrue(Post.objects.filter(pk=real_post.pk).exists())
        self.assertTrue(FormAnswer.objects.filter(pk=real_answer.pk).exists())
        header.refresh_from_db()
        self.assertEqual(header.link_1_name, "صفحه نخست سفارشی")
