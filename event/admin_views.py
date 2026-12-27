"""Custom admin panel views for Event CRUD."""

from __future__ import annotations

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from common.admin_mixins import (
    AdminPanelContextMixin,
    AdminPanelPermissionMixin,
    build_filter_field,
    restore_instance,
    safe_int,
    soft_delete_instance,
)
from department.models import Department
from event.admin_forms import EventAdminForm
from event.models import Event


def _ckeditor_media() -> forms.Media:
    return forms.Media(
        css={"all": ("css/ckeditor_rtl.css",)},
        js=("django_ckeditor_5/dist/translations/fa.js",),
    )


class AdminEventListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/events/list.html"
    context_object_name = "events"
    paginate_by = 20
    required_perms = ("event.view_event", "event.add_event", "event.change_event", "event.delete_event")
    require_all_perms = False
    panel_active_nav = "events"
    panel_page_title = "مدیریت رویدادها"
    panel_page_subtitle = "برنامه‌ها، دوره‌ها، یادواره‌ها و زمان‌بندی رویدادها"

    def get_queryset(self):
        deleted_flag = self.request.GET.get("deleted", "")
        qs = Event.objects.select_related("department").defer("description")
        qs = qs.filter(is_deleted=True) if deleted_flag == "1" else qs.filter(is_deleted=False)

        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(location__icontains=q) | Q(presenter__icontains=q))

        dept_id = safe_int(self.request.GET.get("department"))
        if dept_id:
            qs = qs.filter(department_id=dept_id)

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        return qs.order_by("-sort_number", "-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        departments = list(Department.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["show_deleted"] = self.request.GET.get("deleted", "") == "1"
        context["filter_fields"] = [
            build_filter_field("department", "معاونت", [(str(k), v) for k, v in departments], self.request.GET.get("department", "")),
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال")], self.request.GET.get("is_active", "")),
            build_filter_field("deleted", "سطل بازیافت", [("0", "موارد موجود"), ("1", "حذف‌شده")], self.request.GET.get("deleted", "")),
        ]
        context["reset_url"] = reverse("admin_panel:event_list")
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("event.add_event")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("event.change_event")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("event.delete_event")
        return context


class AdminEventCreateView(AdminPanelContextMixin, AdminPanelPermissionMixin, CreateView):
    model = Event
    form_class = EventAdminForm
    template_name = "admin-panel/events/form.html"
    success_url = reverse_lazy("admin_panel:event_list")
    required_perms = ("event.add_event",)
    panel_active_nav = "events"
    panel_page_title = "ایجاد رویداد جدید"
    panel_page_subtitle = "ثبت اطلاعات برنامه، محل و زمان برگزاری"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت رویدادها", "url": reverse("admin_panel:event_list")},
            {"label": "ایجاد رویداد", "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["media"] = context["form"].media + _ckeditor_media()
        return context

    def form_valid(self, form):
        messages.success(self.request, "رویداد جدید با موفقیت ایجاد شد.")
        return super().form_valid(form)


class AdminEventUpdateView(AdminPanelContextMixin, AdminPanelPermissionMixin, UpdateView):
    model = Event
    form_class = EventAdminForm
    template_name = "admin-panel/events/form.html"
    success_url = reverse_lazy("admin_panel:event_list")
    required_perms = ("event.change_event",)
    panel_active_nav = "events"
    panel_page_title = "ویرایش رویداد"
    panel_page_subtitle = "به‌روزرسانی جزئیات و وضعیت نمایش رویداد"

    def get_queryset(self):
        return Event.objects.select_related("department")

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت رویدادها", "url": reverse("admin_panel:event_list")},
            {"label": self.object.name, "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["media"] = context["form"].media + _ckeditor_media()
        return context

    def form_valid(self, form):
        messages.success(self.request, "تغییرات رویداد با موفقیت ذخیره شد.")
        return super().form_valid(form)


class AdminEventDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("event.delete_event",)

    def post(self, request, pk):
        obj = get_object_or_404(Event.objects, pk=pk)
        soft_delete_instance(obj)
        messages.success(request, "رویداد با موفقیت به سطل بازیافت منتقل شد.")
        return redirect("admin_panel:event_list")


class AdminEventRestoreView(AdminPanelPermissionMixin, View):
    required_perms = ("event.change_event",)

    def post(self, request, pk):
        obj = get_object_or_404(Event.objects, pk=pk)
        restore_instance(obj)
        messages.success(request, "رویداد با موفقیت بازیابی شد.")
        return redirect("admin_panel:event_list")
