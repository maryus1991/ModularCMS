"""Dashboard and logout views for the ModularCMS custom admin panel."""

from __future__ import annotations

from datetime import timedelta

import jdatetime
from django.contrib.auth.views import LogoutView
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import TemplateView

from common.admin_mixins import AdminPanelAccessMixin, AdminPanelContextMixin
from department.models import Department
from event.models import Event
from form.models import Form, FormAnswer
from post.models import Post


PERSIAN_WEEKDAYS = ("دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه")


def _build_weekly_activity_chart() -> dict:
    """Build real 7-day submission polyline points from FormAnswer (excluding uploaded temps)."""
    today = timezone.localdate()
    start_day = today - timedelta(days=6)

    daily_rows = (
        FormAnswer.objects.filter(
            is_deleted=False,
            created_at__date__gte=start_day,
            created_at__date__lte=today,
        )
        .filter(Q(json__status__isnull=True) | ~Q(json__status="uploaded"))
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("id"))
    )
    counts_by_day = {row["day"]: row["total"] for row in daily_rows}

    days = [start_day + timedelta(days=offset) for offset in range(7)]
    values = [counts_by_day.get(day, 0) for day in days]
    max_val = max(values) if values else 0
    scale_max = max(max_val, 1)

    x_start, x_end = 40.0, 560.0
    y_top, y_bottom = 40.0, 190.0
    step_x = (x_end - x_start) / 6.0

    points = []
    line_parts = []
    for idx, (day, count) in enumerate(zip(days, values)):
        x = round(x_start + idx * step_x, 2)
        ratio = (count / scale_max) if max_val > 0 else 0.0
        y = round(y_bottom - ratio * (y_bottom - y_top), 2)
        jdate = jdatetime.date.fromgregorian(date=day)
        points.append(
            {
                "x": x,
                "y": y,
                "count": count,
                "weekday": PERSIAN_WEEKDAYS[day.weekday()],
                "label": jdate.strftime("%m/%d"),
            }
        )
        cmd = "M" if idx == 0 else "L"
        line_parts.append(f"{cmd} {x} {y}")

    line_path = " ".join(line_parts)
    area_path = f"{line_path} L {x_end} {y_bottom} L {x_start} {y_bottom} Z"
    return {
        "line_path": line_path,
        "area_path": area_path,
        "points": points,
        "total_7d": sum(values),
        "max_7d": max_val,
    }


class AdminDashboardView(AdminPanelContextMixin, AdminPanelAccessMixin, TemplateView):
    template_name = "admin-panel/admin-dashboard.html"
    panel_active_nav = "dashboard"
    panel_page_title = "پیشخوان مدیریت"
    panel_page_subtitle = "نمای کلی محتوا، رویدادها، معاونت‌ها و ثبت‌نام‌های ثبت‌شده"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        perms = context["panel_perms"]
        now = timezone.now()

        answers_base_qs = FormAnswer.objects.filter(is_deleted=False).filter(
            Q(json__status__isnull=True) | ~Q(json__status="uploaded")
        )

        context["stats"] = {
            "answers_total": answers_base_qs.count() if perms["form_answer"] else None,
            "active_forms": (
                Form.objects.filter(is_deleted=False, is_active=True)
                .filter(Q(published_at__isnull=True) | Q(published_at__lte=now))
                .filter(Q(finished_at__isnull=True) | Q(finished_at__gte=now))
                .count()
                if perms["form"]
                else None
            ),
            "forms_total": Form.objects.filter(is_deleted=False).count() if perms["form"] else None,
            "posts_total": Post.objects.filter(is_deleted=False).count() if perms["post"] else None,
            "posts_active": Post.objects.filter(is_deleted=False, is_active=True).count() if perms["post"] else None,
            "events_total": Event.objects.filter(is_deleted=False).count() if perms["event"] else None,
            "departments_total": Department.objects.filter(is_deleted=False).count() if perms["department"] else None,
        }

        context["weekly_chart"] = _build_weekly_activity_chart() if perms["form_answer"] else None

        if perms["form_answer"]:
            recent_answers_raw = (
                answers_base_qs.select_related("field", "field__form")
                .order_by("-created_at", "-id")[:6]
            )
            recent_answers = []
            for ans in recent_answers_raw:
                payload = ans.json if isinstance(ans.json, dict) else {}
                recent_answers.append(
                    {
                        "pk": ans.pk,
                        "form_name": ans.field.form.name if ans.field_id and ans.field.form_id else "فرم نامشخص",
                        "submission_ref": payload.get("submission_ref") or f"#{ans.pk}",
                        "created_at": ans.created_at,
                        "is_active": ans.is_active,
                    }
                )
            context["recent_answers"] = recent_answers
        else:
            context["recent_answers"] = []

        if perms["post"]:
            context["recent_posts"] = (
                Post.objects.filter(is_deleted=False)
                .select_related("category", "department")
                .order_by("-created_at", "-id")[:5]
            )
        else:
            context["recent_posts"] = []

        if perms["event"]:
            context["recent_events"] = (
                Event.objects.filter(is_deleted=False)
                .select_related("department")
                .order_by("-sort_number", "-id")[:5]
            )
        else:
            context["recent_events"] = []

        return context


class AdminLogoutView(LogoutView):
    """POST-only logout for the custom admin panel."""

    http_method_names = ["post"]
    next_page = reverse_lazy("user:login")
