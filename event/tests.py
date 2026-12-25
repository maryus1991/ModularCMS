from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from department.models import Department
from form.models import Form, FormCategory
from settings.services import get_shared_layout_context

from .models import Event, EventComment, EventGoals, EventModules, EventNotification


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "event-tests-cache",
        }
    }
)
class EventSecurityAndQueryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.dept = Department.objects.create(
            name="Dept", short_description="d", description="<p>heavy body</p>"
        )
        self.fcat = FormCategory.objects.create(name="Reg", slug="reg")
        self.event = Event.objects.create(
            name="Ev",
            short_description="es",
            description='<p>About</p><img src="x" onerror="alert(1)">',
            location="Hall",
            start_date="1405/01/01",
            presenter="Pres",
            department=self.dept,
        )
        get_shared_layout_context("event")

    def _seed_related(self, count: int, start_idx: int = 0):
        for i in range(start_idx, start_idx + count):
            EventComment.objects.create(
                event=self.event, name=f"C{i}", text="t", person="P", person_title="PT"
            )
            EventNotification.objects.create(
                event=self.event,
                name=f"N{i}",
                text='<p>Notice</p><script>alert(2)</script>',
                importance=(i == 0),
            )
            EventGoals.objects.create(
                name=f"G{i}", short_description="gd", department=self.dept
            )
            EventModules.objects.create(
                title=f"M{i}", description="md", department=self.dept
            )
            Form.objects.create(
                name=f"F{i}",
                slug=f"ev-form-{i}",
                tag="t",
                category=self.fcat,
                department=self.dept,
                event=self.event,
                short_description="fs",
                description="<p>fd</p>",
            )

    def test_event_detail_constant_query_count_no_n_plus_one(self):
        url = reverse("event:detail", args=[self.event.pk])
        self._seed_related(2, start_idx=0)
        with self.assertNumQueries(7):
            resp1 = self.client.get(url)
        self.assertEqual(resp1.status_code, 200)

        # Adding more forms/comments/notifications/goals/modules keeps query count flat.
        self._seed_related(6, start_idx=2)
        with self.assertNumQueries(7):
            resp2 = self.client.get(url)
        self.assertEqual(resp2.status_code, 200)

    def test_event_detail_without_department_uses_5_queries(self):
        ev = Event.objects.create(
            name="Solo",
            short_description="s",
            description="<p>solo</p>",
            location="Online",
            start_date="1405/01/02",
            presenter="P",
            department=None,
        )
        with self.assertNumQueries(5):
            resp = self.client.get(reverse("event:detail", args=[ev.pk]))
        self.assertEqual(resp.status_code, 200)

    def test_event_detail_sanitizes_xss_and_hides_inactive(self):
        self._seed_related(1, start_idx=0)
        Form.objects.create(
            name="Hidden Form",
            slug="hidden-form",
            tag="t",
            category=self.fcat,
            event=self.event,
            short_description="s",
            description="<p>s</p>",
            is_active=False,
        )
        inactive_ev = Event.objects.create(
            name="Inactive",
            short_description="s",
            description="<p>s</p>",
            location="L",
            start_date="1405/01/03",
            presenter="P",
            is_active=False,
        )
        self.assertEqual(
            self.client.get(reverse("event:detail", args=[inactive_ev.pk])).status_code,
            404,
        )
        resp = self.client.get(reverse("event:detail", args=[self.event.pk]))
        html = resp.content.decode("utf-8")
        self.assertNotIn("onerror=", html.lower())
        self.assertNotIn("<script>alert(2)</script>", html)
        self.assertIn("<p>About</p>", html)
        self.assertIn("<p>Notice</p>", html)
        self.assertNotIn("Hidden Form", html)
