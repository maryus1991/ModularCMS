"""Custom admin panel views for hierarchical Department management."""

from __future__ import annotations

from django import forms
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, TemplateView, UpdateView

from common.admin_mixins import (
    AdminPanelContextMixin,
    AdminPanelPermissionMixin,
    build_filter_field,
    restore_instance,
    soft_delete_instance,
)
from department.admin_forms import DepartmentAdminForm
from department.models import Department


def _ckeditor_media() -> forms.Media:
    return forms.Media(
        css={"all": ("css/ckeditor_rtl.css",)},
        js=("django_ckeditor_5/dist/translations/fa.js",),
    )


def _flatten_department_tree(departments: list[Department]) -> list[dict]:
    """Order departments hierarchically with depth metadata in O(n) from a single query."""
    by_id = {d.pk: d for d in departments}
    children_map: dict[int | None, list[Department]] = {}
    for dept in departments:
        parent_key = dept.parent_id if dept.parent_id in by_id else None
        children_map.setdefault(parent_key, []).append(dept)

    ordered: list[dict] = []
    visited: set[int] = set()

    def walk(node: Department, depth: int) -> None:
        if node.pk in visited:
            return
        visited.add(node.pk)
        ordered.append({"dept": node, "depth": depth, "indent_levels": range(depth)})
        for child in children_map.get(node.pk, []):
            walk(child, depth + 1)

    for root in children_map.get(None, []):
        walk(root, 0)

    for dept in departments:
        if dept.pk not in visited:
            walk(dept, 0)

    return ordered


class AdminDepartmentListView(AdminPanelContextMixin, AdminPanelPermissionMixin, TemplateView):
    template_name = "admin-panel/departments/list.html"
    required_perms = (
        "department.view_department",
        "department.add_department",
        "department.change_department",
        "department.delete_department",
    )
    require_all_perms = False
    panel_active_nav = "departments"
    panel_page_title = "مدیریت دپارتمان‌ها"
    panel_page_subtitle = "ساختار درختی معاونت‌ها، کارگروه‌های تخصصی و اهداف محوری"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        deleted_flag = self.request.GET.get("deleted", "")
        qs = (
            Department.objects.select_related("parent")
            .annotate(
                children_count=Count("children", filter=Q(children__is_deleted=False), distinct=True),
                working_groups_count=Count(
                    "specialized_working_group",
                    filter=Q(specialized_working_group__is_deleted=False),
                    distinct=True,
                ),
                core_objectives_count=Count(
                    "core_objective",
                    filter=Q(core_objective__is_deleted=False),
                    distinct=True,
                ),
            )
            .defer("description")
        )
        qs = qs.filter(is_deleted=True) if deleted_flag == "1" else qs.filter(is_deleted=False)

        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(short_description__icontains=q))

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        show_main = self.request.GET.get("show_in_main_page", "")
        if show_main == "1":
            qs = qs.filter(show_in_main_page=True)
        elif show_main == "0":
            qs = qs.filter(show_in_main_page=False)

        rows = list(qs.order_by("-sort_number", "-pk"))
        context["department_rows"] = _flatten_department_tree(rows)
        context["search_query"] = q
        context["show_deleted"] = deleted_flag == "1"
        context["filter_fields"] = [
            build_filter_field("show_in_main_page", "نمایش صفحه اصلی", [("1", "بله"), ("0", "خیر")], show_main),
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال")], active),
            build_filter_field("deleted", "سطل بازیافت", [("0", "موارد موجود"), ("1", "حذف‌شده")], deleted_flag),
        ]
        context["reset_url"] = reverse("admin_panel:department_list")
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("department.add_department")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("department.change_department")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("department.delete_department")
        return context


class AdminDepartmentCreateView(AdminPanelContextMixin, AdminPanelPermissionMixin, CreateView):
    model = Department
    form_class = DepartmentAdminForm
    template_name = "admin-panel/departments/form.html"
    success_url = reverse_lazy("admin_panel:department_list")
    required_perms = ("department.add_department",)
    panel_active_nav = "departments"
    panel_page_title = "ایجاد دپارتمان جدید"
    panel_page_subtitle = "تعریف معاونت یا زیرمجموعه جدید در ساختار سازمان"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت دپارتمان‌ها", "url": reverse("admin_panel:department_list")},
            {"label": "ایجاد دپارتمان", "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["media"] = context["form"].media + _ckeditor_media()
        return context

    def form_valid(self, form):
        messages.success(self.request, "دپارتمان جدید با موفقیت ایجاد شد.")
        return super().form_valid(form)


class AdminDepartmentUpdateView(AdminPanelContextMixin, AdminPanelPermissionMixin, UpdateView):
    model = Department
    form_class = DepartmentAdminForm
    template_name = "admin-panel/departments/form.html"
    success_url = reverse_lazy("admin_panel:department_list")
    required_perms = ("department.change_department",)
    panel_active_nav = "departments"
    panel_page_title = "ویرایش دپارتمان"
    panel_page_subtitle = "به‌روزرسانی اطلاعات، والد و مشاهده کارگروه‌ها و اهداف مرتبط"

    def get_queryset(self):
        return Department.objects.select_related("parent").prefetch_related(
            "specialized_working_group",
            "core_objective",
        )

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت دپارتمان‌ها", "url": reverse("admin_panel:department_list")},
            {"label": self.object.name, "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["media"] = context["form"].media + _ckeditor_media()
        context["working_groups"] = [
            wg for wg in self.object.specialized_working_group.all() if not wg.is_deleted
        ]
        context["core_objectives"] = [
            obj for obj in self.object.core_objective.all() if not obj.is_deleted
        ]
        return context

    def form_valid(self, form):
        messages.success(self.request, "تغییرات دپارتمان با موفقیت ذخیره شد.")
        return super().form_valid(form)


class AdminDepartmentDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("department.delete_department",)

    def post(self, request, pk):
        obj = get_object_or_404(Department.objects, pk=pk)
        soft_delete_instance(obj)
        messages.success(request, "دپارتمان با موفقیت به سطل بازیافت منتقل شد.")
        return redirect("admin_panel:department_list")


class AdminDepartmentRestoreView(AdminPanelPermissionMixin, View):
    required_perms = ("department.change_department",)

    def post(self, request, pk):
        obj = get_object_or_404(Department.objects, pk=pk)
        restore_instance(obj)
        messages.success(request, "دپارتمان با موفقیت بازیابی شد.")
        return redirect("admin_panel:department_list")
