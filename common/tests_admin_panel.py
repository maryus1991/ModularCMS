"""Comprehensive tests for the ModularCMS custom Django Admin Panel."""

from __future__ import annotations

import datetime as dt
import io
import json

import jdatetime
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from common.jalali import format_jalali_datetime, parse_and_format_start_date, parse_jalali_datetime_input
from department.models import Department, DepartmentCoreObjective, DepartmentSpecializedWorkingGroup
from event.models import Event
from form.models import Form, FormAnswer, FormCategory, FormField, FormFieldOptions
from post.models import Post, PostCategory
from settings.admin_views import _build_settings_forms
from settings.services import get_all_singleton_instances, get_site_settings
from user.models import User


def _make_png(name: str = "test.png", size=(16, 9)) -> SimpleUploadedFile:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(30, 80, 120))
    img.save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def _make_large_png(name: str = "large.png") -> SimpleUploadedFile:
    # Create an uncompressed PNG above 50KB for Department logo validation check
    buf = io.BytesIO()
    img = Image.effect_noise((220, 220), 100).convert("RGB")
    img.save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


class CustomAdminPanelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username="panel_super",
            email="super@example.com",
            password="StrongPassword123!",
            type_of_user=User.TypeOfUser.MANAGER,
        )
        cls.staff_no_perms = User.objects.create_user(
            username="panel_staff_none",
            email="staffnone@example.com",
            password="StrongPassword123!",
            is_staff=True,
            type_of_user=User.TypeOfUser.WRITER,
        )
        cls.regular_user = User.objects.create_user(
            username="regular_user",
            email="reg@example.com",
            password="StrongPassword123!",
            type_of_user=User.TypeOfUser.WRITER,
        )
        cls.post_viewer = User.objects.create_user(
            username="post_viewer",
            email="pv@example.com",
            password="StrongPassword123!",
            is_staff=True,
            type_of_user=User.TypeOfUser.INSPECTOR,
        )
        view_post_perm = Permission.objects.get(content_type__app_label="post", codename="view_post")
        cls.post_viewer.user_permissions.add(view_post_perm)

        cls.dept_root = Department.objects.create(
            name="معاونت فرهنگی",
            short_description="توضیح کوتاه",
            description="<p>معرفی</p>",
            logo=_make_png("dept_root.png"),
            show_in_main_page=True,
        )
        cls.dept_child = Department.objects.create(
            name="واحد رسانه",
            short_description="زیرمجموعه فرهنگی",
            description="<p>زیرمجموعه</p>",
            logo=_make_png("dept_child.png"),
            parent=cls.dept_root,
        )
        DepartmentSpecializedWorkingGroup.objects.create(
            name="کارگروه تولید محتوا",
            short_description="توضیح کارگروه",
            department=cls.dept_root,
        )
        DepartmentCoreObjective.objects.create(
            title="ارتقای سواد رسانه‌ای",
            description="توضیح هدف",
            department=cls.dept_root,
        )

        cls.post_cat = PostCategory.objects.create(name="اخبار", slug="news")
        cls.post = Post.objects.create(
            name="خبر تستی اول",
            slug="test-post-1",
            category=cls.post_cat,
            department=cls.dept_root,
            short_description="خلاصه خبر تستی",
            description="<p>متن کامل خبر</p>",
            logo=_make_png("post_logo.png"),
            image=_make_png("post_img.png"),
        )
        cls.event = Event.objects.create(
            name="همایش دانشجویی",
            short_description="شرح کوتاه همایش",
            description="<p>توضیحات همایش</p>",
            location="تالار مرکزی",
            start_date="1405/07/15",
            presenter="بسیج دانشجویی",
            department=cls.dept_root,
            logo=_make_png("event_logo.png"),
        )
        cls.form_cat = FormCategory.objects.create(name="ثبت‌نام", slug="register")
        cls.form_obj = Form.objects.create(
            name="فرم ثبت‌نام همایش",
            slug="seminar-reg",
            tag="seminar",
            category=cls.form_cat,
            department=cls.dept_root,
            event=cls.event,
            short_description="فرم نمونه",
            description="<p>توضیح فرم</p>",
        )
        cls.field_name = FormField.objects.create(
            form=cls.form_obj,
            field_type="text",
            name="نام و نام خانوادگی",
            description="نام کامل",
            required=True,
            sort_number=1,
        )
        cls.field_choice = FormField.objects.create(
            form=cls.form_obj,
            field_type="select",
            name="رشته تحصیلی",
            description="انتخاب رشته",
            required=False,
            sort_number=2,
        )
        cls.opt_1 = FormFieldOptions.objects.create(field=cls.field_choice, name="علوم تربیتی", sort_number=1)
        cls.opt_2 = FormFieldOptions.objects.create(field=cls.field_choice, name="ادبیات", sort_number=2)

        cls.answer = FormAnswer.objects.create(
            field=cls.field_name,
            json={
                "form_id": cls.form_obj.pk,
                "submission_ref": "form-test-001",
                "submitted_at": "2026-12-20T10:00:00+00:00",
                "answers": {
                    str(cls.field_name.pk): "علی رضایی",
                    str(cls.field_choice.pk): "علوم تربیتی",
                    "99999": "کلید قدیمی حذف‌شده",
                },
            },
        )
        # Temporary pre-upload record MUST be excluded from lists/counts
        cls.temp_upload = FormAnswer.objects.create(
            field=cls.field_name,
            json={"status": "uploaded", "file_path": "tmp/test.pdf"},
        )

    def test_anonymous_redirects_to_login(self):
        resp = self.client.get(reverse("admin_panel:dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("user:login"), resp["Location"])

    def test_regular_user_denied_panel_access(self):
        self.client.force_login(self.regular_user)
        resp = self.client.get(reverse("admin_panel:dashboard"))
        self.assertEqual(resp.status_code, 403)

    def test_scoped_permission_enforcement(self):
        self.client.force_login(self.post_viewer)
        self.assertEqual(self.client.get(reverse("admin_panel:dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_panel:post_list")).status_code, 200)
        # Cannot access create/edit/delete or other apps
        self.assertEqual(self.client.get(reverse("admin_panel:post_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_panel:event_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_panel:user_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_panel:settings_edit")).status_code, 403)

    def test_dashboard_and_all_list_views_render_without_public_header_footer(self):
        self.client.force_login(self.superuser)
        urls = [
            reverse("admin_panel:dashboard"),
            reverse("admin_panel:post_list"),
            reverse("admin_panel:post_category_list"),
            reverse("admin_panel:event_list"),
            reverse("admin_panel:department_list"),
            reverse("admin_panel:user_list"),
            reverse("admin_panel:permission_list"),
            reverse("admin_panel:form_list"),
            reverse("admin_panel:form_category_list"),
            reverse("admin_panel:form_answer_list"),
            reverse("admin_panel:settings_edit"),
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed rendering {url}")
            body = resp.content.decode("utf-8")
            # Shared admin base structure present
            self.assertIn("mcms-admin-sidebar", body)
            self.assertIn("liquid-glass-nav", body)
            # Public header/footer absent
            self.assertNotIn("horizontal-navbar", body)
            self.assertNotIn("<footer", body)
            # Never leak password hashes
            self.assertNotIn("pbkdf2_", body)
            self.assertNotIn("md5$", body)

    def test_post_create_pages_render_and_soft_delete_works(self):
        self.client.force_login(self.superuser)
        for name in (
            "admin_panel:post_create",
            "admin_panel:post_category_create",
            "admin_panel:event_create",
            "admin_panel:department_create",
            "admin_panel:user_create",
            "admin_panel:permission_create",
            "admin_panel:form_create",
            "admin_panel:form_category_create",
        ):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, f"Failed GET {name}")

        # Edit views
        self.assertEqual(self.client.get(reverse("admin_panel:post_edit", args=[self.post.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_panel:event_edit", args=[self.event.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_panel:form_category_edit", args=[self.form_cat.pk])).status_code, 200)
        dept_resp = self.client.get(reverse("admin_panel:department_edit", args=[self.dept_root.pk]))
        self.assertEqual(dept_resp.status_code, 200)
        self.assertIn("کارگروه تولید محتوا", dept_resp.content.decode("utf-8"))
        self.assertIn("ارتقای سواد رسانه‌ای", dept_resp.content.decode("utf-8"))

        # Soft delete & restore post
        resp = self.client.post(reverse("admin_panel:post_delete", args=[self.post.pk]))
        self.assertEqual(resp.status_code, 302)
        self.post.refresh_from_db()
        self.assertTrue(self.post.is_deleted)
        self.assertFalse(self.post.is_active)

        resp = self.client.post(reverse("admin_panel:post_restore", args=[self.post.pk]))
        self.assertEqual(resp.status_code, 302)
        self.post.refresh_from_db()
        self.assertFalse(self.post.is_deleted)
        self.assertTrue(self.post.is_active)

    def test_department_cycle_prevention_and_50kb_logo_limit(self):
        self.client.force_login(self.superuser)
        # Setting root's parent to its child must fail
        resp = self.client.post(
            reverse("admin_panel:department_edit", args=[self.dept_root.pk]),
            data={
                "name": self.dept_root.name,
                "parent": self.dept_child.pk,
                "short_description": self.dept_root.short_description,
                "description": self.dept_root.description,
                "sort_number": 0,
                "is_active": "on",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.dept_root.refresh_from_db()
        self.assertIsNone(self.dept_root.parent_id)
        self.assertIn("has-error", resp.content.decode("utf-8"))

        # Logo over 50KB must be rejected
        large_file = _make_large_png()
        self.assertGreater(large_file.size, 50 * 1024)
        resp = self.client.post(
            reverse("admin_panel:department_create"),
            data={
                "name": "معاونت تستی سنگین",
                "short_description": "شرح",
                "description": "<p>تست</p>",
                "logo": large_file,
                "sort_number": 0,
                "is_active": "on",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("۵۰", resp.content.decode("utf-8").replace("50", "۵۰"))
        self.assertFalse(Department.objects.filter(name="معاونت تستی سنگین").exists())

    def test_user_create_hashes_password_and_guards_self_lock(self):
        self.client.force_login(self.superuser)
        resp = self.client.post(
            reverse("admin_panel:user_create"),
            data={
                "username": "new_writer_1",
                "first_name": "زهرا",
                "last_name": "کریمی",
                "email": "zahra@example.com",
                "type_of_user": User.TypeOfUser.WRITER,
                "department": self.dept_root.pk,
                "is_active": "on",
                "is_staff": "on",
                "password1": "VeryStrongPass!99",
                "password2": "VeryStrongPass!99",
            },
        )
        self.assertEqual(resp.status_code, 302)
        created = User.objects.get(username="new_writer_1")
        self.assertTrue(created.check_password("VeryStrongPass!99"))
        self.assertNotEqual(created.password, "VeryStrongPass!99")

        # Cannot lock self
        self.client.post(reverse("admin_panel:user_toggle_lock", args=[self.superuser.pk]))
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active)

    def test_group_permission_matrix_saves_m2m(self):
        self.client.force_login(self.superuser)
        perm = Permission.objects.get(content_type__app_label="event", codename="view_event")
        resp = self.client.post(
            reverse("admin_panel:permission_create"),
            data={"name": "ناظر رویداد", "permissions": [perm.pk]},
        )
        self.assertEqual(resp.status_code, 302)
        grp = Group.objects.get(name="ناظر رویداد")
        self.assertTrue(grp.permissions.filter(pk=perm.pk).exists())

    def test_form_builder_preserves_existing_ids_and_soft_deletes(self):
        self.client.force_login(self.superuser)
        payload = {
            "fields": [
                {
                    "client_key": f"f{self.field_name.pk}",
                    "id": self.field_name.pk,
                    "name": "نام کامل کاربر",
                    "field_type": "text",
                    "description": "راهنمای جدید",
                    "required": True,
                    "is_active": True,
                    "sort_number": 1,
                    "is_deleted": False,
                    "options": [],
                },
                {
                    "client_key": f"f{self.field_choice.pk}",
                    "id": self.field_choice.pk,
                    "name": "رشته تحصیلی",
                    "field_type": "select",
                    "description": "انتخاب رشته",
                    "required": False,
                    "is_active": True,
                    "sort_number": 2,
                    "is_deleted": False,
                    "options": [
                        {"id": self.opt_1.pk, "name": "علوم تربیتی (ویرایش‌شده)", "sort_number": 1, "is_active": True, "is_deleted": False},
                        {"id": self.opt_2.pk, "name": "ادبیات", "sort_number": 2, "is_active": True, "is_deleted": True},
                        {"id": None, "name": "روان‌شناسی", "sort_number": 3, "is_active": True, "is_deleted": False},
                    ],
                },
            ]
        }
        resp = self.client.post(
            reverse("admin_panel:form_edit", args=[self.form_obj.pk]),
            data={
                "name": self.form_obj.name,
                "slug": self.form_obj.slug,
                "tag": self.form_obj.tag,
                "category": self.form_cat.pk,
                "department": self.dept_root.pk,
                "event": self.event.pk,
                "short_description": self.form_obj.short_description,
                "description": self.form_obj.description,
                "complication_time": 5,
                "sort_number": 0,
                "is_active": "on",
                "builder_payload": json.dumps(payload),
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.field_name.refresh_from_db()
        self.opt_1.refresh_from_db()
        self.opt_2.refresh_from_db()
        self.assertEqual(self.field_name.name, "نام کامل کاربر")
        self.assertEqual(self.opt_1.name, "علوم تربیتی (ویرایش‌شده)")
        self.assertTrue(self.opt_2.is_deleted)
        self.assertTrue(self.field_choice.options.filter(name="روان‌شناسی", is_deleted=False).exists())

    def test_form_answers_exclude_uploaded_temps_and_map_fields(self):
        self.client.force_login(self.superuser)

        # 1. Index page lists forms (not individual submissions) and links to per-form table view
        list_resp = self.client.get(reverse("admin_panel:form_answer_list"))
        self.assertEqual(list_resp.status_code, 200)
        list_html = list_resp.content.decode("utf-8")
        table_url = reverse("admin_panel:form_answer_form_table", args=[self.form_obj.pk])
        self.assertIn(self.form_obj.name, list_html)
        self.assertIn(table_url, list_html)
        self.assertIn("۱ پاسخ", list_html)
        self.assertNotIn("form-test-001", list_html)
        self.assertNotIn("tmp/test.pdf", list_html)

        # Forms management list links directly to the per-form table view
        forms_list_html = self.client.get(reverse("admin_panel:form_list")).content.decode("utf-8")
        self.assertIn(table_url, forms_list_html)

        # Legacy ?form=<pk> redirects to the new per-form table view
        redir_resp = self.client.get(reverse("admin_panel:form_answer_list"), data={"form": self.form_obj.pk})
        self.assertRedirects(redir_resp, table_url)

        # 2. Per-form table view renders field names in <thead> and answer rows in <tbody>
        table_resp = self.client.get(table_url)
        self.assertEqual(table_resp.status_code, 200)
        table_html = table_resp.content.decode("utf-8")
        self.assertNotIn("tmp/test.pdf", table_html)

        thead_start = table_html.index("<thead>")
        thead_end = table_html.index("</thead>")
        tbody_start = table_html.index("<tbody>")
        tbody_end = table_html.index("</tbody>")
        thead_html = table_html[thead_start:thead_end]
        tbody_html = table_html[tbody_start:tbody_end]

        self.assertIn(self.field_name.name, thead_html)
        self.assertIn(self.field_choice.name, thead_html)
        self.assertLess(thead_html.index(self.field_name.name), thead_html.index(self.field_choice.name))
        self.assertIn("فیلد حذف‌شده یا ناشناس (#99999)", thead_html)

        self.assertIn("form-test-001", tbody_html)
        self.assertIn("علی رضایی", tbody_html)
        self.assertIn("علوم تربیتی", tbody_html)
        self.assertIn("کلید قدیمی حذف‌شده", tbody_html)

        # 3. Single-submission detail view still works and links back to the form's table view
        detail_resp = self.client.get(reverse("admin_panel:form_answer_detail", args=[self.answer.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        detail_html = detail_resp.content.decode("utf-8")
        self.assertIn("علی رضایی", detail_html)
        self.assertIn("علوم تربیتی", detail_html)
        self.assertIn("کلید قدیمی حذف‌شده", detail_html)
        self.assertIn(table_url, detail_html)

    def test_form_answer_table_cell_types_delete_restore_and_permissions(self):
        # Create a second form with varied field types and verify isolation
        other_form = Form.objects.create(
            name="فرم دوم نظرسنجی",
            slug="survey-form-2",
            tag="survey",
            category=self.form_cat,
            short_description="فرم دوم",
            description="<p>نظرسنجی</p>",
        )
        f_count = FormField.objects.create(form=other_form, field_type="number", name="تعداد نفرات", description="", sort_number=1)
        f_tags = FormField.objects.create(form=other_form, field_type="checkbox", name="علاقه‌مندی‌ها", description="", sort_number=2)
        f_date = FormField.objects.create(form=other_form, field_type="date", name="تاریخ پیشنهادی", description="", sort_number=3)
        f_file = FormField.objects.create(form=other_form, field_type="file", name="فایل رزومه", description="", sort_number=4)
        f_unused_deleted = FormField.objects.create(
            form=other_form, field_type="text", name="فیلد حذف‌شده بدون پاسخ", description="", sort_number=5, is_deleted=True
        )
        f_used_deleted = FormField.objects.create(
            form=other_form, field_type="text", name="فیلد بایگانی‌شده با پاسخ", description="", sort_number=6, is_deleted=True
        )

        ans_rich = FormAnswer.objects.create(
            field=f_count,
            json={
                "form_id": other_form.pk,
                "submission_ref": "survey-rich-001",
                "submitted_at": "2026-12-21T08:30:00+00:00",
                "answers": {
                    str(f_count.pk): 0,
                    str(f_tags.pk): ["فناوری", "رسانه"],
                    str(f_date.pk): "2026-12-21",
                    str(f_file.pk): {
                        "filename": "resume.pdf",
                        "file_path": "form/answers/2026/resume.pdf",
                        "file_url": "/media/form/answers/2026/resume.pdf",
                        "size": 2048,
                    },
                    str(f_used_deleted.pk): "مقدار تاریخی",
                },
            },
        )
        ans_legacy = FormAnswer.objects.create(
            field=f_count,
            description="پاسخ قدیمی بدون پاکت JSON",
            json={},
        )
        FormAnswer.objects.create(
            field=f_file,
            json={"status": "uploaded", "file_path": "tmp/ignored.pdf"},
        )

        # Viewer without form_answer permissions is denied
        self.client.force_login(self.post_viewer)
        other_table_url = reverse("admin_panel:form_answer_form_table", args=[other_form.pk])
        self.assertEqual(self.client.get(other_table_url).status_code, 403)

        # Viewer with only view_formanswer can view list & table without delete controls
        ans_viewer = User.objects.create_user(
            username="answer_viewer",
            email="av@example.com",
            password="StrongPassword123!",
            type_of_user=User.TypeOfUser.INSPECTOR,
        )
        ans_viewer.user_permissions.add(
            Permission.objects.get(content_type__app_label="form", codename="view_formanswer")
        )
        self.client.force_login(ans_viewer)
        self.assertEqual(self.client.get(reverse("admin_panel:form_answer_list")).status_code, 200)
        viewer_html = self.client.get(other_table_url).content.decode("utf-8")
        self.assertIn("survey-rich-001", viewer_html)
        self.assertNotIn("data-delete-url", viewer_html)
        self.assertNotIn("ویرایش فرم", viewer_html)

        # Superuser sees all cell types, excludes unused deleted fields & other form answers
        self.client.force_login(self.superuser)
        resp = self.client.get(other_table_url)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")
        self.assertNotIn("form-test-001", html)
        self.assertNotIn("tmp/ignored.pdf", html)

        thead_html = html[html.index("<thead>"):html.index("</thead>")]
        tbody_html = html[html.index("<tbody>"):html.index("</tbody>")]

        self.assertIn("تعداد نفرات", thead_html)
        self.assertIn("علاقه‌مندی‌ها", thead_html)
        self.assertIn("تاریخ پیشنهادی", thead_html)
        self.assertIn("فایل رزومه", thead_html)
        self.assertNotIn(f_unused_deleted.name, thead_html)
        self.assertIn(f_used_deleted.name, thead_html)

        # Value assertions inside tbody
        self.assertIn(">0<", tbody_html)
        self.assertIn("فناوری", tbody_html)
        self.assertIn("رسانه", tbody_html)
        self.assertIn("۱۴۰۵/۰۹/۳۰", tbody_html)
        self.assertIn("resume.pdf", tbody_html)
        self.assertIn("/media/form/answers/2026/resume.pdf", tbody_html)
        self.assertIn("مقدار تاریخی", tbody_html)
        self.assertIn("پاسخ قدیمی بدون پاکت JSON", tbody_html)
        self.assertIn("داده قدیمی", tbody_html)

        # Search filter narrows rows
        filtered_html = self.client.get(other_table_url, data={"q": "survey-rich-001"}).content.decode("utf-8")
        self.assertIn("survey-rich-001", filtered_html)
        self.assertNotIn("پاسخ قدیمی بدون پاکت JSON", filtered_html)

        # Soft delete & restore redirect back to the form's table view
        del_resp = self.client.post(reverse("admin_panel:form_answer_delete", args=[ans_rich.pk]))
        self.assertRedirects(del_resp, other_table_url)
        ans_rich.refresh_from_db()
        self.assertTrue(ans_rich.is_deleted)

        deleted_html = self.client.get(other_table_url, data={"deleted": "1"}).content.decode("utf-8")
        self.assertIn("survey-rich-001", deleted_html)

        restore_resp = self.client.post(reverse("admin_panel:form_answer_restore", args=[ans_rich.pk]))
        self.assertRedirects(restore_resp, other_table_url)
        ans_rich.refresh_from_db()
        self.assertFalse(ans_rich.is_deleted)

        # Verify legacy row pk is accessible in detail
        self.assertEqual(self.client.get(reverse("admin_panel:form_answer_detail", args=[ans_legacy.pk])).status_code, 200)

    def test_unified_settings_rejects_partial_save_and_saves_atomically(self):
        self.client.force_login(self.superuser)
        instances = get_all_singleton_instances()
        forms_map = _build_settings_forms(instances)
        original_name = instances["site"].name

        post_data = {}
        for prefix, form in forms_map.items():
            for fname, field in form.fields.items():
                val = form.initial.get(fname, getattr(form.instance, fname, ""))
                if val is None or fname in ("logo", "favicon", "hero_banner_image") or fname.startswith("social_media_icon_"):
                    continue
                if hasattr(val, "pk"):
                    val = val.pk
                elif isinstance(val, bool):
                    if val:
                        post_data[f"{prefix}-{fname}"] = "on"
                    continue
                post_data[f"{prefix}-{fname}"] = val

        # Trigger invalid URL in social media while modifying site-name (via compact settings_payload)
        bad_data = dict(post_data)
        bad_data["site-name"] = "نام نامعتبر نباید ذخیره شود"
        bad_data["social-social_media_url_1"] = "javascript:alert(1)"
        resp = self.client.post(
            reverse("admin_panel:settings_edit"),
            data={"settings_payload": json.dumps(bad_data)},
        )
        self.assertEqual(resp.status_code, 200)
        instances["site"].refresh_from_db()
        self.assertEqual(instances["site"].name, original_name)

        # Valid atomic save updates settings & invalidates cache
        good_data = dict(post_data)
        good_data["site-name"] = "نام جدید سایت تستی"
        resp = self.client.post(
            reverse("admin_panel:settings_edit"),
            data={"settings_payload": json.dumps(good_data)},
        )
        self.assertEqual(resp.status_code, 302)
        instances["site"].refresh_from_db()
        self.assertEqual(instances["site"].name, "نام جدید سایت تستی")
        self.assertEqual(get_site_settings()["name"], "نام جدید سایت تستی")

    def test_logout_requires_post(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(reverse("admin_panel:logout")).status_code, 405)
        self.assertEqual(self.client.post(reverse("admin_panel:logout")).status_code, 302)

    def test_parse_jalali_datetime_input_handles_jalali_gregorian_and_invalid(self):
        # Persian digits with standard " - " separator -> Asia/Tehran aware datetime
        parsed = parse_jalali_datetime_input("۱۴۰۵/۱۰/۰۶ - ۱۸:۳۰")
        local_dt = timezone.localtime(parsed)
        self.assertEqual(
            (local_dt.year, local_dt.month, local_dt.day, local_dt.hour, local_dt.minute),
            (2026, 12, 27, 18, 30),
        )
        self.assertEqual(format_jalali_datetime(parsed), "۱۴۰۵/۱۰/۰۶ - ۱۸:۳۰")
        self.assertEqual(parse_and_format_start_date("1405/10/06 - 18:30"), "۱۴۰۵/۱۰/۰۶ - ۱۸:۳۰")

        # Leap-year Esfand 30 valid in 1403, invalid in 1404
        leap_dt = parse_jalali_datetime_input("1403/12/30 09:15")
        self.assertEqual(jdatetime.date.fromgregorian(date=timezone.localtime(leap_dt).date()), jdatetime.date(1403, 12, 30))
        with self.assertRaises(ValueError):
            parse_jalali_datetime_input("۱۴۰۴/۱۲/۳۰ - ۰۹:۱۵")

        # Gregorian ISO backward compatibility & Arabic-Indic digits
        greg_dt = parse_jalali_datetime_input("٢٠٢٦-١٢-٢٧T١٤:٣٠:٠٠Z")
        self.assertEqual(greg_dt, dt.datetime(2026, 12, 27, 14, 30, tzinfo=dt.timezone.utc))
        self.assertEqual(format_jalali_datetime(greg_dt), "۱۴۰۵/۱۰/۰۶ - ۱۸:۰۰")

        # Missing time or out-of-range hour must fail
        with self.assertRaises(ValueError):
            parse_jalali_datetime_input("۱۴۰۵/۱۰/۰۶")
        with self.assertRaises(ValueError):
            parse_jalali_datetime_input("۱۴۰۵/۱۰/۰۶ - ۲۵:۰۰")
        self.assertIsNone(parse_jalali_datetime_input(""))

    def test_post_admin_jalali_datetime_input_roundtrip_and_invalid_echo(self):
        self.client.force_login(self.superuser)

        # GET renders single Jalali text input with picker hook (not datetime-local)
        get_resp = self.client.get(reverse("admin_panel:post_edit", args=[self.post.pk]))
        self.assertEqual(get_resp.status_code, 200)
        get_html = get_resp.content.decode("utf-8")
        self.assertIn('data-mcms-jalali-picker="datetime"', get_html)
        self.assertNotIn('type="datetime-local"', get_html)

        # POST valid Jalali datetime saves Gregorian UTC equivalent and re-displays Jalali
        resp = self.client.post(
            reverse("admin_panel:post_edit", args=[self.post.pk]),
            data={
                "name": self.post.name,
                "slug": self.post.slug,
                "tag": self.post.tag,
                "category": self.post_cat.pk,
                "department": self.dept_root.pk,
                "short_description": self.post.short_description,
                "description": self.post.description,
                "reading_time": 4,
                "published_at": "۱۴۰۵/۱۰/۰۶ - ۱۸:۱۵",
                "sort_number": 0,
                "is_active": "on",
                "schema_type": Post.SchemaType.BLOG_POSTING,
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.post.refresh_from_db()
        self.assertIsNotNone(self.post.published_at)
        self.assertEqual(format_jalali_datetime(self.post.published_at), "۱۴۰۵/۱۰/۰۶ - ۱۸:۱۵")

        edit_html = self.client.get(reverse("admin_panel:post_edit", args=[self.post.pk])).content.decode("utf-8")
        self.assertIn('value="۱۴۰۵/۱۰/۰۶ - ۱۸:۱۵"', edit_html)

        # POST invalid Jalali date rejects and echoes raw string back
        bad_resp = self.client.post(
            reverse("admin_panel:post_edit", args=[self.post.pk]),
            data={
                "name": self.post.name,
                "slug": self.post.slug,
                "tag": self.post.tag,
                "category": self.post_cat.pk,
                "department": self.dept_root.pk,
                "short_description": self.post.short_description,
                "description": self.post.description,
                "reading_time": 4,
                "published_at": "۱۴۰۴/۱۲/۳۰ - ۱۰:۰۰",
                "sort_number": 0,
                "is_active": "on",
                "schema_type": Post.SchemaType.BLOG_POSTING,
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        bad_html = bad_resp.content.decode("utf-8")
        self.assertIn("has-error", bad_html)
        self.assertIn('value="۱۴۰۴/۱۲/۳۰ - ۱۰:۰۰"', bad_html)

    def test_form_admin_jalali_window_validation_and_roundtrip(self):
        self.client.force_login(self.superuser)

        get_html = self.client.get(reverse("admin_panel:form_edit", args=[self.form_obj.pk])).content.decode("utf-8")
        self.assertIn('data-mcms-jalali-picker="datetime"', get_html)
        self.assertNotIn('type="datetime-local"', get_html)

        # finished_at before published_at must fail validation
        bad_resp = self.client.post(
            reverse("admin_panel:form_edit", args=[self.form_obj.pk]),
            data={
                "name": self.form_obj.name,
                "slug": self.form_obj.slug,
                "tag": self.form_obj.tag,
                "category": self.form_cat.pk,
                "department": self.dept_root.pk,
                "event": self.event.pk,
                "short_description": self.form_obj.short_description,
                "description": self.form_obj.description,
                "complication_time": 5,
                "published_at": "۱۴۰۵/۱۰/۱۰ - ۱۲:۰۰",
                "finished_at": "۱۴۰۵/۱۰/۰۸ - ۱۲:۰۰",
                "sort_number": 0,
                "is_active": "on",
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertIn("تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد.", bad_resp.content.decode("utf-8"))

        # Valid Jalali window saves cleanly and re-renders formatted in Persian
        ok_resp = self.client.post(
            reverse("admin_panel:form_edit", args=[self.form_obj.pk]),
            data={
                "name": self.form_obj.name,
                "slug": self.form_obj.slug,
                "tag": self.form_obj.tag,
                "category": self.form_cat.pk,
                "department": self.dept_root.pk,
                "event": self.event.pk,
                "short_description": self.form_obj.short_description,
                "description": self.form_obj.description,
                "complication_time": 5,
                "published_at": "۱۴۰۵/۱۰/۰۸ - ۰۸:۰۰",
                "finished_at": "۱۴۰۵/۱۰/۲۰ - ۲۳:۵۹",
                "sort_number": 0,
                "is_active": "on",
            },
        )
        self.assertEqual(ok_resp.status_code, 302)
        self.form_obj.refresh_from_db()
        self.assertEqual(format_jalali_datetime(self.form_obj.published_at), "۱۴۰۵/۱۰/۰۸ - ۰۸:۰۰")
        self.assertEqual(format_jalali_datetime(self.form_obj.finished_at), "۱۴۰۵/۱۰/۲۰ - ۲۳:۵۹")

        edit_html = self.client.get(reverse("admin_panel:form_edit", args=[self.form_obj.pk])).content.decode("utf-8")
        self.assertIn('value="۱۴۰۵/۱۰/۰۸ - ۰۸:۰۰"', edit_html)
        self.assertIn('value="۱۴۰۵/۱۰/۲۰ - ۲۳:۵۹"', edit_html)

    def test_event_admin_start_date_keeps_free_text_and_exposes_jalali_picker(self):
        self.client.force_login(self.superuser)

        get_html = self.client.get(reverse("admin_panel:event_edit", args=[self.event.pk])).content.decode("utf-8")
        self.assertIn('data-mcms-jalali-picker="datetime-optional"', get_html)

        # Free-text value remains accepted
        resp = self.client.post(
            reverse("admin_panel:event_edit", args=[self.event.pk]),
            data={
                "name": self.event.name,
                "short_description": self.event.short_description,
                "description": self.event.description,
                "location": self.event.location,
                "start_date": "پاییز ۱۴۰۵ - متعاقباً اعلام می‌شود",
                "presenter": self.event.presenter,
                "department": self.dept_root.pk,
                "sort_number": 0,
                "is_active": "on",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(self.event.start_date, "پاییز ۱۴۰۵ - متعاقباً اعلام می‌شود")

        # Jalali datetime string also saves cleanly
        resp2 = self.client.post(
            reverse("admin_panel:event_edit", args=[self.event.pk]),
            data={
                "name": self.event.name,
                "short_description": self.event.short_description,
                "description": self.event.description,
                "location": self.event.location,
                "start_date": "۱۴۰۵/۰۷/۱۵ - ۱۴:۰۰",
                "presenter": self.event.presenter,
                "department": self.dept_root.pk,
                "sort_number": 0,
                "is_active": "on",
            },
        )
        self.assertEqual(resp2.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(self.event.start_date, "۱۴۰۵/۰۷/۱۵ - ۱۴:۰۰")

    def test_form_category_crud_soft_delete_restore_and_permissions(self):
        # Anonymous redirects to login
        anon_resp = self.client.get(reverse("admin_panel:form_category_list"))
        self.assertEqual(anon_resp.status_code, 302)
        self.assertIn(reverse("user:login"), anon_resp["Location"])

        # User with unrelated permission is denied
        self.client.force_login(self.post_viewer)
        self.assertEqual(self.client.get(reverse("admin_panel:form_category_list")).status_code, 403)

        # User with only view_formcategory can access panel + list and see sidebar link,
        # but cannot create/edit/delete/restore or view other form sections
        viewer = User.objects.create_user(
            username="form_cat_viewer",
            email="fcv@example.com",
            password="StrongPassword123!",
            type_of_user=User.TypeOfUser.INSPECTOR,
        )
        view_perm = Permission.objects.get(content_type__app_label="form", codename="view_formcategory")
        add_perm = Permission.objects.get(content_type__app_label="form", codename="add_formcategory")
        change_perm = Permission.objects.get(content_type__app_label="form", codename="change_formcategory")
        delete_perm = Permission.objects.get(content_type__app_label="form", codename="delete_formcategory")
        viewer.user_permissions.add(view_perm)

        self.client.force_login(viewer)
        self.assertEqual(self.client.get(reverse("admin_panel:dashboard")).status_code, 200)
        list_resp = self.client.get(reverse("admin_panel:form_category_list"))
        self.assertEqual(list_resp.status_code, 200)
        list_html = list_resp.content.decode("utf-8")
        self.assertIn("دسته‌بندی فرم‌ها", list_html)
        self.assertIn("ثبت‌نام", list_html)
        self.assertIn("فرم‌ها و ثبت‌نام", list_html)
        self.assertNotIn("ایجاد دسته‌بندی جدید", list_html)
        self.assertEqual(self.client.get(reverse("admin_panel:form_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_panel:form_category_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_panel:form_category_edit", args=[self.form_cat.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("admin_panel:form_category_delete", args=[self.form_cat.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("admin_panel:form_category_restore", args=[self.form_cat.pk])).status_code, 403)

        # Grant add/change/delete and verify full lifecycle
        viewer.user_permissions.add(add_perm, change_perm, delete_perm)
        viewer = User.objects.get(pk=viewer.pk)
        self.client.force_login(viewer)

        # Create
        create_resp = self.client.post(
            reverse("admin_panel:form_category_create"),
            data={"name": "نظرسنجی", "slug": "survey", "sort_number": 5, "is_active": "on"},
        )
        self.assertEqual(create_resp.status_code, 302)
        created = FormCategory.objects.get(slug="survey")
        self.assertEqual(created.name, "نظرسنجی")
        self.assertEqual(created.sort_number, 5)
        self.assertTrue(created.is_active)

        # Duplicate slug rejected
        dup_resp = self.client.post(
            reverse("admin_panel:form_category_create"),
            data={"name": "تکراری", "slug": "survey", "sort_number": 1, "is_active": "on"},
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertIn("has-error", dup_resp.content.decode("utf-8"))

        # Update
        update_resp = self.client.post(
            reverse("admin_panel:form_category_edit", args=[created.pk]),
            data={"name": "نظرسنجی عمومی", "slug": "survey", "sort_number": 10},
        )
        self.assertEqual(update_resp.status_code, 302)
        created.refresh_from_db()
        self.assertEqual(created.name, "نظرسنجی عمومی")
        self.assertEqual(created.sort_number, 10)
        self.assertFalse(created.is_active)

        # List filters (search & inactive) and forms_count annotation
        search_html = self.client.get(
            reverse("admin_panel:form_category_list"),
            data={"q": "survey", "is_active": "0"},
        ).content.decode("utf-8")
        self.assertIn("نظرسنجی عمومی", search_html)
        self.assertNotIn("register", search_html)

        active_html = self.client.get(
            reverse("admin_panel:form_category_list"),
            data={"q": "ثبت‌نام"},
        ).content.decode("utf-8")
        self.assertIn("۱ فرم", active_html)

        # Soft delete category with active form warns and soft-deletes
        del_resp = self.client.post(reverse("admin_panel:form_category_delete", args=[self.form_cat.pk]), follow=True)
        self.assertEqual(del_resp.status_code, 200)
        self.form_cat.refresh_from_db()
        self.assertTrue(self.form_cat.is_deleted)
        self.assertFalse(self.form_cat.is_active)
        self.assertIn("دارای 1 فرم فعال/موجود است", del_resp.content.decode("utf-8"))

        # Appears under deleted=1 and restores cleanly
        deleted_html = self.client.get(
            reverse("admin_panel:form_category_list"),
            data={"deleted": "1"},
        ).content.decode("utf-8")
        self.assertIn("ثبت‌نام", deleted_html)

        restore_resp = self.client.post(reverse("admin_panel:form_category_restore", args=[self.form_cat.pk]))
        self.assertEqual(restore_resp.status_code, 302)
        self.form_cat.refresh_from_db()
        self.assertFalse(self.form_cat.is_deleted)
        self.assertTrue(self.form_cat.is_active)

        # Soft delete empty category shows normal success message
        del_empty = self.client.post(reverse("admin_panel:form_category_delete", args=[created.pk]), follow=True)
        self.assertEqual(del_empty.status_code, 200)
        created.refresh_from_db()
        self.assertTrue(created.is_deleted)
        self.assertIn("دسته‌بندی فرم با موفقیت حذف شد.", del_empty.content.decode("utf-8"))
