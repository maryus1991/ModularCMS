import datetime
import json
import re

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from common.seo import parse_event_start_date_iso, resolve_canonical_origin
from department.models import Department
from event.models import Event, EventGallery
from form.models import Form, FormAnswer, FormCategory, FormField
from post.models import Post, PostCategory
from settings.cache import KEY_HOME_CACHE_GEN, get_cached, make_home_page_cache_key
from settings.models import Site
from settings.services import get_all_singleton_instances, get_shared_layout_context, get_site_settings
from settings.validators import (
    validate_canonical_base_url,
    validate_language_tag,
    validate_same_as_urls,
)

User = get_user_model()

_CANONICAL_RE = re.compile(r'<link\s+rel="canonical"\s+href="([^"]*)"\s*/?>', re.IGNORECASE)
_ROBOTS_RE = re.compile(r'<meta\s+name="robots"\s+content="([^"]*)"\s*/?>', re.IGNORECASE)
_JSON_LD_RE = re.compile(r'<script\s+type="application/ld\+json">(.*?)</script>', re.DOTALL | re.IGNORECASE)
_META_PROP_RE = re.compile(r'<meta\s+property="([^"]+)"\s+content="([^"]*)"\s*/?>', re.IGNORECASE)
_META_NAME_RE = re.compile(r'<meta\s+name="([^"]+)"\s+content="([^"]*)"\s*/?>', re.IGNORECASE)
_IMG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


def _extract_json_ld(html: str) -> list[dict]:
    blocks = _JSON_LD_RE.findall(html)
    return [json.loads(block) for block in blocks]


def _graph_by_type(doc: dict, schema_type: str) -> list[dict]:
    return [node for node in doc.get("@graph", []) if node.get("@type") == schema_type]


@override_settings(
    ALLOWED_HOSTS=["testserver", "example.com", "trusted.example.ir"],
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "seo-tests-cache",
        }
    },
)
class TechnicalSEOTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        instances = get_all_singleton_instances()
        self.site = instances["site"]
        self.site.seo_enabled = True
        self.site.structured_data_enabled = True
        self.site.canonical_base_url = "https://example.com"
        self.site.force_https_canonical = True
        self.site.organization_name = "سازمان تست"
        self.site.organization_description = "توضیح سازمان تستی"
        self.site.organization_url = "https://example.com"
        self.site.default_language = "fa-IR"
        self.site.form_detail_robots_policy = "noindex, follow"
        self.site.save()
        cache.clear()

        self.parent_dept = Department.objects.create(
            name="معاونت والد",
            short_description="توضیح معاونت والد",
            description="<p>شرح معاونت والد</p>",
            show_in_main_page=True,
        )
        self.dept = Department.objects.create(
            name="معاونت رسانه",
            short_description="خلاصه معاونت رسانه",
            description="<p>شرح کامل معاونت رسانه</p>",
            parent=self.parent_dept,
            show_in_main_page=True,
        )
        self.inactive_dept = Department.objects.create(
            name="معاونت پنهان",
            short_description="پنهان",
            description="<p>پنهان</p>",
            is_active=False,
        )

        self.post_cat = PostCategory.objects.create(name="اخبار", slug="news")
        self.inactive_post_cat = PostCategory.objects.create(
            name="دسته غیرفعال", slug="inactive-cat", is_active=False
        )
        self.published_dt = timezone.make_aware(datetime.datetime(2026, 12, 1, 10, 30, 0))
        self.post = Post.objects.create(
            name="مقاله تستی اصلی",
            slug="main-seo-post",
            category=self.post_cat,
            department=self.dept,
            short_description="خلاصه مقاله تستی",
            description="<p>متن کامل مقاله</p>",
            seo_title="عنوان سئوی مقاله",
            seo_description="توضیحات سئوی مقاله",
            schema_type=Post.SchemaType.BLOG_POSTING,
            published_at=self.published_dt,
            image_alt="تصویر شاخص مقاله تستی",
        )
        self.inactive_post = Post.objects.create(
            name="مقاله غیرفعال",
            slug="hidden-seo-post",
            category=self.post_cat,
            short_description="خلاصه",
            description="<p>متن</p>",
            is_active=False,
        )

        self.event = Event.objects.create(
            name="رویداد تخصصی",
            short_description="توضیح کوتاه رویداد",
            description="<p>توضیح کامل رویداد</p>",
            location="تالار مرکزی",
            start_date="۱۴۰۵/۱۰/۰۶ - ۱۸:۳۰",
            presenter="انجمن علمی",
            department=self.dept,
        )
        self.inactive_event = Event.objects.create(
            name="رویداد پنهان",
            short_description="پنهان",
            description="<p>پنهان</p>",
            location="نامشخص",
            start_date="1405/01/01",
            presenter="پنهان",
            is_active=False,
        )

        self.form_cat = FormCategory.objects.create(name="ثبت‌نام", slug="registration")
        self.inactive_form_cat = FormCategory.objects.create(
            name="دسته فرم غیرفعال", slug="inactive-form-cat", is_active=False
        )
        self.form = Form.objects.create(
            name="فرم ثبت‌نام محرمانه",
            slug="private-reg-form",
            tag="reg",
            category=self.form_cat,
            department=self.dept,
            event=self.event,
            short_description="خلاصه فرم ثبت‌نام",
            description="<p>توضیح فرم</p>",
            seo_title="فرم ثبت‌نام دوره",
            seo_description="توضیح سئوی فرم ثبت‌نام",
        )
        self.form_field = FormField.objects.create(
            form=self.form,
            name="کد ملی حساس",
            field_type="ID",
            description="<p>کد ملی خود را وارد کنید</p>",
            required=True,
        )
        FormAnswer.objects.create(
            field=self.form_field,
            json={"answers": {str(self.form_field.pk): "SECRET-NATIONAL-ID-12345"}},
            description="SECRET-SUBMISSION-RECORD",
        )

        self.superuser = User.objects.create_superuser(
            username="seo_admin",
            email="seo@example.com",
            password="StrongSeoPassword123!",
        )

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------
    def test_seo_validators(self):
        validate_canonical_base_url("")
        validate_canonical_base_url("https://example.com")
        validate_canonical_base_url("http://localhost:8000/")
        for bad in (
            "ftp://example.com",
            "https://example.com/subpath",
            "https://example.com?a=1",
            "https://user:pass@example.com",
            "//evil.example",
            "javascript:alert(1)",
        ):
            with self.assertRaises(ValidationError, msg=f"Should reject {bad!r}"):
                validate_canonical_base_url(bad)

        validate_same_as_urls("https://eitaa.com/test\nhttps://ble.ir/test")
        with self.assertRaises(ValidationError):
            validate_same_as_urls("javascript:alert(1)")

        validate_language_tag("fa-IR")
        validate_language_tag("fa")
        with self.assertRaises(ValidationError):
            validate_language_tag("fa_IR!!")

    # ------------------------------------------------------------------
    # Canonical URLs & HTTPS configuration
    # ------------------------------------------------------------------
    def test_canonical_urls_all_public_routes_and_single_tag(self):
        cases = (
            (reverse("settings:main"), "https://example.com/"),
            (reverse("department:list"), "https://example.com/departments/"),
            (reverse("department:detail", args=[self.dept.pk]), f"https://example.com/departments/{self.dept.pk}"),
            (reverse("post:list"), "https://example.com/posts/"),
            (reverse("post:list-by-category", args=[self.post_cat.pk]), f"https://example.com/posts/category/{self.post_cat.pk}"),
            (reverse("post:detail", args=[self.post.slug]), f"https://example.com/posts/{self.post.slug}/detail"),
            (reverse("event:list"), "https://example.com/events/"),
            (reverse("event:detail", args=[self.event.pk]), f"https://example.com/events/{self.event.pk}"),
            (reverse("form:list"), "https://example.com/forms/"),
            (reverse("form:list-by-category", args=[self.form_cat.pk]), f"https://example.com/forms/category/{self.form_cat.pk}"),
        )
        for url, expected in cases:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, url)
            canonicals = _CANONICAL_RE.findall(resp.content.decode("utf-8"))
            self.assertEqual(canonicals, [expected], f"Bad canonical on {url}: {canonicals}")

    def test_canonical_strips_tracking_params_and_preserves_pagination(self):
        # Create enough posts for page 2 (PostListView paginate_by = 18)
        for i in range(20):
            Post.objects.create(
                name=f"خبر {i}",
                slug=f"seo-page-post-{i}",
                category=self.post_cat,
                short_description="خلاصه",
                description="<p>متن</p>",
            )
        r1 = self.client.get(
            f"{reverse('post:list')}?utm_source=tg&utm_campaign=x&fbclid=abc&page=1"
        )
        self.assertEqual(_CANONICAL_RE.findall(r1.content.decode("utf-8")), ["https://example.com/posts/"])

        r2 = self.client.get(
            f"{reverse('post:list')}?page=2&utm_medium=social&gclid=999"
        )
        self.assertEqual(
            _CANONICAL_RE.findall(r2.content.decode("utf-8")),
            ["https://example.com/posts/?page=2"],
        )

        # Homepage tracking params also stripped
        rh = self.client.get("/?utm_source=newsletter&ref=foo")
        self.assertEqual(_CANONICAL_RE.findall(rh.content.decode("utf-8")), ["https://example.com/"])

    def test_force_https_canonical_enabled_vs_disabled_without_ssl_redirect(self):
        self.site.canonical_base_url = "http://trusted.example.ir"
        self.site.force_https_canonical = False
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()

        r_http = self.client.get(reverse("settings:main"))
        self.assertEqual(r_http.status_code, 200)
        self.assertEqual(
            _CANONICAL_RE.findall(r_http.content.decode("utf-8")),
            ["http://trusted.example.ir/"],
        )

        self.site.force_https_canonical = True
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()

        # Must stay HTTP 200 (not redirect!) while canonical switches to https://
        with override_settings(SECURE_SSL_REDIRECT=False):
            r_https = self.client.get(reverse("settings:main"))
            self.assertEqual(r_https.status_code, 200)
            self.assertEqual(
                _CANONICAL_RE.findall(r_https.content.decode("utf-8")),
                ["https://trusted.example.ir/"],
            )

    def test_invalid_host_header_is_rejected_for_canonical_origin(self):
        self.site.canonical_base_url = ""
        self.site.force_https_canonical = False
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()

        rf = RequestFactory()
        evil_req = rf.get("/", HTTP_HOST="evil-attacker.example")
        self.assertIsNone(resolve_canonical_origin(evil_req, get_site_settings()))

        # Spoofed X-Forwarded-Proto header must NOT be blindly trusted when SECURE_PROXY_SSL_HEADER is unset.
        with override_settings(SECURE_PROXY_SSL_HEADER=None):
            http_req = rf.get("/", HTTP_HOST="example.com", HTTP_X_FORWARDED_PROTO="https")
            self.assertEqual(resolve_canonical_origin(http_req, get_site_settings()), "http://example.com")

    def test_inactive_category_emits_no_canonical_and_noindex(self):
        for url in (
            reverse("post:list-by-category", args=[self.inactive_post_cat.pk]),
            reverse("form:list-by-category", args=[self.inactive_form_cat.pk]),
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
            html = resp.content.decode("utf-8")
            self.assertEqual(_CANONICAL_RE.findall(html), [])
            self.assertEqual(_ROBOTS_RE.findall(html), ["noindex, follow"])

    # ------------------------------------------------------------------
    # Robots policies & disabled SEO
    # ------------------------------------------------------------------
    def test_robots_policies_public_form_login_admin_and_non_html(self):
        # Public indexable page
        r_home = self.client.get(reverse("settings:main"))
        self.assertEqual(
            _ROBOTS_RE.findall(r_home.content.decode("utf-8")),
            ["index, follow, max-image-preview:large"],
        )

        # Form detail defaults to noindex, follow and omits canonical
        r_form = self.client.get(reverse("form:detail", args=[self.form.pk]))
        html_form = r_form.content.decode("utf-8")
        self.assertEqual(_ROBOTS_RE.findall(html_form), ["noindex, follow"])
        self.assertEqual(_CANONICAL_RE.findall(html_form), [])

        # Configurable form detail policy can opt into indexing
        self.site.form_detail_robots_policy = "index, follow"
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()
        r_form_idx = self.client.get(reverse("form:detail", args=[self.form.pk]))
        html_form_idx = r_form_idx.content.decode("utf-8")
        self.assertEqual(_ROBOTS_RE.findall(html_form_idx), ["index, follow"])
        self.assertEqual(
            _CANONICAL_RE.findall(html_form_idx),
            [f"https://example.com/forms/{self.form.pk}/detail"],
        )

        # Login page is always noindex, nofollow with no canonical/JSON-LD
        r_login = self.client.get(reverse("user:login"))
        html_login = r_login.content.decode("utf-8")
        self.assertEqual(_ROBOTS_RE.findall(html_login), ["noindex, nofollow"])
        self.assertEqual(_CANONICAL_RE.findall(html_login), [])
        self.assertEqual(_JSON_LD_RE.findall(html_login), [])

        # Custom admin panel & Django admin are noindex
        self.client.force_login(self.superuser)
        r_panel = self.client.get(reverse("admin_panel:dashboard"))
        self.assertEqual(_ROBOTS_RE.findall(r_panel.content.decode("utf-8")), ["noindex, nofollow"])
        r_dj_admin = self.client.get(reverse("admin:index"))
        self.assertEqual(_ROBOTS_RE.findall(r_dj_admin.content.decode("utf-8")), ["NONE,NOARCHIVE"])

        # Non-HTML endpoints return JSON with no HTML robots meta tag
        r_post = self.client.post(
            reverse("form:detail", args=[self.form.pk]),
            data=json.dumps({"form_id": self.form.pk, "answers": {}}),
            content_type="application/json",
        )
        self.assertIn("application/json", r_post["Content-Type"])
        self.assertNotIn(b'<meta name="robots"', r_post.content)

    def test_disabled_seo_suppresses_public_output_but_keeps_login_noindex(self):
        self.site.seo_enabled = False
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()

        r_home = self.client.get(reverse("settings:main"))
        html_home = r_home.content.decode("utf-8")
        self.assertEqual(_CANONICAL_RE.findall(html_home), [])
        self.assertEqual(_ROBOTS_RE.findall(html_home), [])
        self.assertEqual(_JSON_LD_RE.findall(html_home), [])
        self.assertEqual(_META_PROP_RE.findall(html_home), [])

        r_login = self.client.get(reverse("user:login"))
        self.assertEqual(_ROBOTS_RE.findall(r_login.content.decode("utf-8")), ["noindex, nofollow"])

    # ------------------------------------------------------------------
    # JSON-LD Structured Data & Breadcrumbs & XSS escaping
    # ------------------------------------------------------------------
    def test_homepage_json_ld_organization_website_and_webpage(self):
        self.site.organization_contact_phone = "+98-31-12345678"
        self.site.organization_same_as = "https://eitaa.com/org\nhttps://ble.ir/org"
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()

        resp = self.client.get(reverse("settings:main"))
        docs = _extract_json_ld(resp.content.decode("utf-8"))
        self.assertEqual(len(docs), 1)
        doc = docs[0]
        self.assertEqual(doc["@context"], "https://schema.org")

        orgs = _graph_by_type(doc, "Organization")
        self.assertEqual(len(orgs), 1)
        self.assertEqual(orgs[0]["name"], "سازمان تست")
        self.assertEqual(orgs[0]["url"], "https://example.com/")
        self.assertEqual(orgs[0]["sameAs"], ["https://eitaa.com/org", "https://ble.ir/org"])
        self.assertEqual(orgs[0]["contactPoint"]["telephone"], "+98-31-12345678")

        websites = _graph_by_type(doc, "WebSite")
        self.assertEqual(len(websites), 1)
        self.assertEqual(websites[0]["inLanguage"], "fa-IR")
        self.assertNotIn("potentialAction", websites[0])  # No fake SearchAction

        webpages = _graph_by_type(doc, "WebPage")
        self.assertEqual(len(webpages), 1)
        self.assertEqual(webpages[0]["isPartOf"]["@id"], websites[0]["@id"])
        self.assertEqual(webpages[0]["about"]["@id"], orgs[0]["@id"])

    def test_post_schema_types_and_xss_escaping_and_no_fake_author(self):
        for schema_type in (
            Post.SchemaType.BLOG_POSTING,
            Post.SchemaType.NEWS_ARTICLE,
            Post.SchemaType.ARTICLE,
        ):
            self.post.schema_type = schema_type
            self.post.seo_title = 'عنوان </script><script>alert(1)</script>'
            self.post.save(update_fields=["schema_type", "seo_title"])
            resp = self.client.get(reverse("post:detail", args=[self.post.slug]))
            html = resp.content.decode("utf-8")
            self.assertNotIn("</script><script>alert(1)</script>", html)
            doc = _extract_json_ld(html)[0]
            nodes = _graph_by_type(doc, schema_type)
            self.assertEqual(len(nodes), 1)
            node = nodes[0]
            self.assertEqual(node["articleSection"], "اخبار")
            self.assertIn("datePublished", node)
            self.assertIn("dateModified", node)
            self.assertNotIn("author", node)
            self.assertEqual(node["url"], f"https://example.com/posts/{self.post.slug}/detail")
            bc = _graph_by_type(doc, "BreadcrumbList")
            self.assertEqual(len(bc), 1)
            self.assertEqual(len(bc[0]["itemListElement"]), 4)

            # og:type on post detail is article
            props = dict(_META_PROP_RE.findall(html))
            self.assertEqual(props.get("og:type"), "article")
            self.assertEqual(props.get("og:locale"), "fa_IR")

        # Post without published_at must NOT emit datePublished
        self.post.published_at = None
        self.post.save(update_fields=["published_at"])
        resp_np = self.client.get(reverse("post:detail", args=[self.post.slug]))
        doc_np = _extract_json_ld(resp_np.content.decode("utf-8"))[0]
        self.assertNotIn("datePublished", _graph_by_type(doc_np, self.post.schema_type)[0])

    def test_post_list_excludes_inactive_posts_from_itemlist(self):
        resp = self.client.get(reverse("post:list"))
        doc = _extract_json_ld(resp.content.decode("utf-8"))[0]
        cp = _graph_by_type(doc, "CollectionPage")[0]
        names = [item["name"] for item in cp["mainEntity"]["itemListElement"]]
        self.assertIn(self.post.name, names)
        self.assertNotIn(self.inactive_post.name, names)

    def test_department_and_event_schema_and_invalid_event_date_handling(self):
        # Department detail
        r_dept = self.client.get(reverse("department:detail", args=[self.dept.pk]))
        doc_dept = _extract_json_ld(r_dept.content.decode("utf-8"))[0]
        orgs = _graph_by_type(doc_dept, "Organization")
        dept_node = next(o for o in orgs if o.get("name") == self.dept.name)
        self.assertEqual(dept_node["parentOrganization"]["name"], self.parent_dept.name)
        self.assertEqual(len(_graph_by_type(doc_dept, "BreadcrumbList")), 1)

        # Event detail with valid Jalali datetime
        self.assertTrue(parse_event_start_date_iso("۱۴۰۵/۱۰/۰۶ - ۱۸:۳۰").startswith("2026-12-27T18:30:00"))
        self.assertEqual(parse_event_start_date_iso("1404/12/30"), "")  # non-leap invalid date
        self.assertEqual(parse_event_start_date_iso("به زودی اعلام می‌شود"), "")

        r_ev = self.client.get(reverse("event:detail", args=[self.event.pk]))
        doc_ev = _extract_json_ld(r_ev.content.decode("utf-8"))[0]
        ev_node = _graph_by_type(doc_ev, "Event")[0]
        self.assertTrue(ev_node["startDate"].startswith("2026-12-27T18:30:00"))
        self.assertEqual(ev_node["location"]["name"], "تالار مرکزی")
        self.assertEqual(ev_node["organizer"]["name"], "انجمن علمی")
        self.assertNotIn("endDate", ev_node)
        self.assertNotIn("eventStatus", ev_node)
        self.assertNotIn("eventAttendanceMode", ev_node)

        # Free-text event start_date must omit startDate completely
        self.event.start_date = "پاییز آینده"
        self.event.save(update_fields=["start_date"])
        r_ev2 = self.client.get(reverse("event:detail", args=[self.event.pk]))
        doc_ev2 = _extract_json_ld(r_ev2.content.decode("utf-8"))[0]
        self.assertNotIn("startDate", _graph_by_type(doc_ev2, "Event")[0])

        # Event list excludes inactive events
        r_ev_list = self.client.get(reverse("event:list"))
        doc_ev_list = _extract_json_ld(r_ev_list.content.decode("utf-8"))[0]
        ev_names = [i["name"] for i in _graph_by_type(doc_ev_list, "CollectionPage")[0]["mainEntity"]["itemListElement"]]
        self.assertIn(self.event.name, ev_names)
        self.assertNotIn(self.inactive_event.name, ev_names)

    def test_form_pages_never_expose_answers_or_sensitive_fields(self):
        r_list = self.client.get(reverse("form:list"))
        html_list = r_list.content.decode("utf-8")
        doc_list = _extract_json_ld(html_list)[0]
        self.assertEqual(len(_graph_by_type(doc_list, "CollectionPage")), 1)
        self.assertNotIn("SECRET-NATIONAL-ID-12345", html_list)
        self.assertNotIn("SECRET-SUBMISSION-RECORD", html_list)

        r_detail = self.client.get(reverse("form:detail", args=[self.form.pk]))
        html_detail = r_detail.content.decode("utf-8")
        doc_detail = _extract_json_ld(html_detail)[0]
        self.assertEqual(len(_graph_by_type(doc_detail, "WebPage")), 1)
        self.assertEqual(len(_graph_by_type(doc_detail, "BreadcrumbList")), 1)
        ld_blob = json.dumps(doc_detail, ensure_ascii=False)
        self.assertNotIn("SECRET-NATIONAL-ID-12345", ld_blob)
        self.assertNotIn("SECRET-SUBMISSION-RECORD", ld_blob)
        self.assertNotIn("کد ملی حساس", ld_blob)

    # ------------------------------------------------------------------
    # Image Accessibility
    # ------------------------------------------------------------------
    def test_every_rendered_img_has_explicit_alt_attribute(self):
        EventGallery.objects.create(event=self.event, image="events/sample-gallery.webp")
        self.post.image = "posts/sample-post.webp"
        self.post.save(update_fields=["image"])
        self.dept.logo = "logo/departments/sample-dept.webp"
        self.dept.save(update_fields=["logo"])
        self.event.logo = "events/logo/sample-event.webp"
        self.event.save(update_fields=["logo"])

        urls = (
            reverse("settings:main"),
            reverse("department:list"),
            reverse("department:detail", args=[self.dept.pk]),
            reverse("post:list"),
            reverse("post:detail", args=[self.post.slug]),
            reverse("event:list"),
            reverse("event:detail", args=[self.event.pk]),
            reverse("form:list"),
            reverse("form:detail", args=[self.form.pk]),
            reverse("user:login"),
        )
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, url)
            html = resp.content.decode("utf-8")
            for img_tag in _IMG_RE.findall(html):
                self.assertIn("alt=", img_tag.lower(), f"Missing alt on {url}: {img_tag}")

        # Verify model image_alt is respected and gallery alt is indexed
        post_html = self.client.get(reverse("post:detail", args=[self.post.slug])).content.decode("utf-8")
        self.assertIn('alt="تصویر شاخص مقاله تستی"', post_html)
        event_html = self.client.get(reverse("event:detail", args=[self.event.pk])).content.decode("utf-8")
        self.assertIn('alt="تصویر 1 از گالری رویداد رویداد تخصصی"', event_html)
        dept_html = self.client.get(reverse("department:detail", args=[self.dept.pk])).content.decode("utf-8")
        self.assertIn('alt="لوگوی معاونت رسانه"', dept_html)

    # ------------------------------------------------------------------
    # Caching isolation, invalidation & query counts
    # ------------------------------------------------------------------
    def test_homepage_cache_isolated_by_origin_and_invalidated_on_seo_change(self):
        self.site.canonical_base_url = ""
        self.site.force_https_canonical = False
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()

        r1 = self.client.get("/", HTTP_HOST="example.com")
        r2 = self.client.get("/", HTTP_HOST="trusted.example.ir")
        self.assertEqual(
            _CANONICAL_RE.findall(r1.content.decode("utf-8")),
            ["http://example.com/"],
        )
        self.assertEqual(
            _CANONICAL_RE.findall(r2.content.decode("utf-8")),
            ["http://trusted.example.ir/"],
        )
        gen_before = get_cached(KEY_HOME_CACHE_GEN)
        key_before = make_home_page_cache_key("http://example.com")
        self.assertIsNotNone(get_cached(key_before))

        self.site.force_https_canonical = True
        with self.captureOnCommitCallbacks(execute=True):
            self.site.save()

        self.assertNotEqual(get_cached(KEY_HOME_CACHE_GEN), gen_before)
        r3 = self.client.get("/", HTTP_HOST="example.com")
        self.assertEqual(
            _CANONICAL_RE.findall(r3.content.decode("utf-8")),
            ["https://example.com/"],
        )

    def test_public_page_query_counts_remain_minimal_and_flat(self):
        for key in ("main", "post", "department", "event", "forms"):
            get_shared_layout_context(key)

        with self.assertNumQueries(4):
            self.client.get(reverse("settings:main"))
        with self.assertNumQueries(0):
            self.client.get(reverse("settings:main"))
        with self.assertNumQueries(1):
            self.client.get(reverse("post:detail", args=[self.post.slug]))
        with self.assertNumQueries(7):
            self.client.get(reverse("event:detail", args=[self.event.pk]))
        with self.assertNumQueries(7):
            self.client.get(reverse("department:detail", args=[self.dept.pk]))
        with self.assertNumQueries(1):
            self.client.get(reverse("form:detail", args=[self.form.pk]))
        with self.assertNumQueries(0):
            self.client.get(reverse("user:login"))

    def test_admin_unified_settings_pages_render_seo_section(self):
        self.client.force_login(self.superuser)
        r_dj = self.client.get(reverse("admin:settings_site_change", args=[self.site.pk]))
        self.assertEqual(r_dj.status_code, 200)
        self.assertContains(r_dj, "section-site-seo")
        self.assertContains(r_dj, "force_https_canonical")
        self.assertContains(r_dj, "settings_payload")

        r_panel = self.client.get(reverse("admin_panel:settings_edit"))
        self.assertEqual(r_panel.status_code, 200)
        self.assertContains(r_panel, "section-site-seo")
        self.assertContains(r_panel, "force_https_canonical")

    def test_django_admin_unified_settings_atomic_save_via_payload(self):
        from django.contrib.admin import site as django_admin
        from settings.admin import SiteAdmin

        # Clear missing default media paths in-memory for clean form save verification
        Site.objects.filter(pk=self.site.pk).update(logo="", favicon="")
        instances = get_all_singleton_instances()
        instances["social"].social_media_icon_1 = ""
        instances["social"].save(update_fields=["social_media_icon_1"])

        ma = SiteAdmin(Site, django_admin)
        forms_map = ma._build_forms(instances)
        payload = {}
        for prefix, form in forms_map.items():
            for fname in form.fields:
                if fname in ("logo", "favicon", "hero_banner_image", "default_og_image", "organization_logo") or fname.startswith("social_media_icon_"):
                    continue
                val = form.initial.get(fname, getattr(form.instance, fname, ""))
                if val is None:
                    continue
                if hasattr(val, "pk"):
                    val = val.pk
                elif isinstance(val, bool):
                    if val:
                        payload[f"{prefix}-{fname}"] = "on"
                    continue
                payload[f"{prefix}-{fname}"] = str(val)

        self.client.force_login(self.superuser)
        url = reverse("admin:settings_site_change", args=[self.site.pk])

        # Invalid canonical_base_url rejects the whole atomic save
        bad_payload = dict(payload)
        bad_payload["site-organization_name"] = "نباید ذخیره شود"
        bad_payload["site-canonical_base_url"] = "https://example.com/bad-path"
        r_bad = self.client.post(url, data={"settings_payload": json.dumps(bad_payload)})
        self.assertEqual(r_bad.status_code, 200)
        self.site.refresh_from_db()
        self.assertEqual(self.site.organization_name, "سازمان تست")

        # Valid payload saves atomically and invalidates cache on commit
        good_payload = dict(payload)
        good_payload["site-organization_name"] = "سازمان جدید"
        good_payload["site-force_https_canonical"] = "on"
        with self.captureOnCommitCallbacks(execute=True):
            r_ok = self.client.post(url, data={"settings_payload": json.dumps(good_payload)})
        self.assertEqual(r_ok.status_code, 302)
        self.site.refresh_from_db()
        self.assertEqual(self.site.organization_name, "سازمان جدید")
        self.assertEqual(get_site_settings()["organization_name"], "سازمان جدید")
