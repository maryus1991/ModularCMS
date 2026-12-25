from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from event.models import Event
from post.models import Post, PostCategory
from settings.services import get_shared_layout_context

from .models import Department, DepartmentCoreObjective, DepartmentSpecializedWorkingGroup


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "dept-tests-cache",
        }
    }
)
class DepartmentSecurityAndQueryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.parent = Department.objects.create(
            name="Parent", short_description="p", description="<p>parent</p>"
        )
        self.dept = Department.objects.create(
            name="Main Dept",
            short_description="main",
            description='<p>Hello</p><script>alert("xss")</script>',
            parent=self.parent,
            show_in_main_page=True,
        )
        self.cat = PostCategory.objects.create(name="News", slug="news")
        self.other = Department.objects.create(
            name="Other", short_description="o", description="<p>o</p>"
        )
        # Warm shared layout cache so assertions isolate page-specific queries
        get_shared_layout_context("department")

    def _seed_children_and_events(self, count: int, start_idx: int = 0):
        for i in range(start_idx, start_idx + count):
            Department.objects.create(
                name=f"Child {i}", short_description="c", description="<p>c</p>", parent=self.dept
            )
            DepartmentCoreObjective.objects.create(
                title=f"Obj {i}", description="od", department=self.dept
            )
            DepartmentSpecializedWorkingGroup.objects.create(
                name=f"WG {i}", short_description="wgd", department=self.dept
            )
            Event.objects.create(
                name=f"Event {i}",
                short_description="es",
                description="<p>ed</p>",
                location="Hall",
                start_date="1405/01/01",
                presenter="Presenter",
                department=self.dept,
            )
            Post.objects.create(
                name=f"Post {i}",
                slug=f"dept-post-{i}",
                category=self.cat,
                department=self.dept,
                short_description="ps",
                description="<p>pd</p>",
            )

    def test_department_detail_constant_query_count_no_n_plus_one(self):
        url = reverse("department:detail", args=[self.dept.pk])
        self._seed_children_and_events(2, start_idx=0)
        with self.assertNumQueries(7):
            resp1 = self.client.get(url)
        self.assertEqual(resp1.status_code, 200)
        body1 = resp1.content.decode("utf-8")
        self.assertIn("( 2 )", body1)
        self.assertIn("Event 1", body1)

        # Adding many more related objects must NOT increase SQL query count.
        self._seed_children_and_events(6, start_idx=2)
        with self.assertNumQueries(7):
            resp2 = self.client.get(url)
        self.assertEqual(resp2.status_code, 200)
        body2 = resp2.content.decode("utf-8")
        self.assertIn("( 8 )", body2)
        self.assertIn("Event 7", body2)

    def test_department_detail_sanitizes_xss_and_hides_inactive(self):
        inactive_dept = Department.objects.create(
            name="Hidden", short_description="h", description="<p>h</p>", is_active=False
        )
        self.assertEqual(
            self.client.get(reverse("department:detail", args=[inactive_dept.pk])).status_code,
            404,
        )
        Event.objects.create(
            name="Secret Event",
            short_description="s",
            description="<p>s</p>",
            location="Hall",
            start_date="1405/01/01",
            presenter="P",
            department=self.dept,
            is_active=False,
        )
        resp = self.client.get(reverse("department:detail", args=[self.dept.pk]))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")
        self.assertNotIn('<script>alert("xss")</script>', html)
        self.assertIn("<p>Hello</p>", html)
        self.assertNotIn("Secret Event", html)
