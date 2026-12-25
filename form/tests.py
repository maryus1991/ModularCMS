import datetime
import json
from io import BytesIO

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Form, FormAnswer, FormCategory, FormField


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "form-tests-cache",
        }
    }
)
class DynamicFormSecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.cat = FormCategory.objects.create(name="General", slug="general")
        self.form = Form.objects.create(
            name="Public Form",
            slug="public-form",
            tag="reg",
            category=self.cat,
            short_description="short",
            description='<p>Welcome</p><script>alert("f")</script>',
        )
        self.text_field = FormField.objects.create(
            form=self.form,
            name="Name",
            field_type="text",
            description='<p>Enter name</p><img src=x onerror="alert(9)">',
            required=True,
        )
        self.file_field = FormField.objects.create(
            form=self.form,
            name="Attachment",
            field_type="file",
            description="<p>Upload file</p>",
            required=False,
        )
        self.other_form = Form.objects.create(
            name="Other Form",
            slug="other-form",
            tag="other",
            category=self.cat,
            short_description="o",
            description="<p>o</p>",
        )
        self.other_field = FormField.objects.create(
            form=self.other_form,
            name="Secret Field",
            field_type="file",
            description="<p>s</p>",
            required=False,
        )

    def test_get_sanitizes_form_and_field_html_in_payload(self):
        resp = self.client.get(reverse("form:detail", args=[self.form.pk]))
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode("utf-8")
        self.assertNotIn('<script>alert("f")</script>', body)
        self.assertNotIn('onerror=', body.lower())
        self.assertIn("<p>Welcome</p>", body)
        self.assertIn(r"<p>Enter name<\/p>", body)

    def test_rejects_manipulated_cross_form_field_id(self):
        resp = self.client.post(
            reverse("form:detail", args=[self.form.pk]),
            data=json.dumps(
                {
                    "form_id": self.form.pk,
                    "answers": {
                        str(self.text_field.pk): "Alice",
                        str(self.other_field.pk): "injected",
                    },
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(FormAnswer.objects.count(), 0)

    def test_rejects_expired_and_future_form_submission(self):
        now = timezone.now()
        self.form.finished_at = now - datetime.timedelta(hours=1)
        self.form.save(update_fields=["finished_at"])

        resp = self.client.post(
            reverse("form:detail", args=[self.form.pk]),
            data=json.dumps(
                {"form_id": self.form.pk, "answers": {str(self.text_field.pk): "Late"}}
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 403)

        self.form.published_at = now + datetime.timedelta(days=1)
        self.form.finished_at = now + datetime.timedelta(days=2)
        self.form.save(update_fields=["published_at", "finished_at"])

        resp_future = self.client.post(
            reverse("form:upload", args=[self.form.pk]),
            data={
                "field_id": str(self.file_field.pk),
                "file": SimpleUploadedFile("note.txt", b"hello", content_type="text/plain"),
            },
        )
        self.assertEqual(resp_future.status_code, 403)

    def test_rejects_forged_cross_form_file_answer_id(self):
        other_answer = FormAnswer.objects.create(
            field=self.other_field,
            file=SimpleUploadedFile("secret.txt", b"private", content_type="text/plain"),
            json={"form_id": self.other_form.pk, "field_type": "file", "status": "uploaded"},
        )
        resp = self.client.post(
            reverse("form:detail", args=[self.form.pk]),
            data=json.dumps(
                {
                    "form_id": self.form.pk,
                    "answers": {
                        str(self.text_field.pk): "Alice",
                        str(self.file_field.pk): {
                            "answer_id": other_answer.pk,
                            "file_path": "javascript:alert(1)",
                        },
                    },
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_rejects_spoofed_file_uploads_and_accepts_valid_png(self):
        url = reverse("form:upload", args=[self.form.pk])
        # HTML disguised as PNG
        spoof_png = SimpleUploadedFile(
            "xss.png", b"<html><script>alert(1)</script></html>", content_type="image/png"
        )
        r1 = self.client.post(url, data={"field_id": str(self.file_field.pk), "file": spoof_png})
        self.assertEqual(r1.status_code, 400)

        # Fake PDF without %PDF- header
        spoof_pdf = SimpleUploadedFile("fake.pdf", b"not a pdf", content_type="application/pdf")
        r2 = self.client.post(url, data={"field_id": str(self.file_field.pk), "file": spoof_pdf})
        self.assertEqual(r2.status_code, 400)

        # Real PNG succeeds
        buf = BytesIO()
        Image.new("RGB", (2, 2), color="blue").save(buf, format="PNG")
        real_png = SimpleUploadedFile("ok.png", buf.getvalue(), content_type="image/png")
        r3 = self.client.post(url, data={"field_id": str(self.file_field.pk), "file": real_png})
        self.assertEqual(r3.status_code, 201)

    def test_csrf_enforced_on_form_submit(self):
        csrf_client = Client(enforce_csrf_checks=True)
        resp = csrf_client.post(
            reverse("form:detail", args=[self.form.pk]),
            data=json.dumps(
                {"form_id": self.form.pk, "answers": {str(self.text_field.pk): "Alice"}}
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 403)

    def test_rate_limiting_blocks_upload_flood(self):
        url = reverse("form:upload", args=[self.form.pk])
        statuses = []
        for _ in range(11):
            r = self.client.post(
                url,
                data={
                    "field_id": str(self.file_field.pk),
                    "file": SimpleUploadedFile("bad.exe", b"MZ", content_type="application/octet-stream"),
                },
            )
            statuses.append(r.status_code)
        self.assertIn(429, statuses)
