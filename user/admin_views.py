"""Custom admin panel views for User, Group, and Permission management."""

from __future__ import annotations

from collections import OrderedDict

from django.contrib import messages
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from common.admin_mixins import (
    AdminPanelContextMixin,
    AdminPanelPermissionMixin,
    build_filter_field,
    safe_int,
)
from department.models import Department
from user.admin_forms import GroupAdminForm, UserAdminCreateForm, UserAdminUpdateForm
from user.models import User


APP_LABELS_FA = {
    "auth": "احراز هویت و گروه‌ها",
    "contenttypes": "انواع محتوا",
    "sessions": "نشست‌ها",
    "admin": "تاریخچه پنل",
    "user": "کاربران",
    "post": "پست‌ها و دسته‌بندی‌ها",
    "event": "رویدادها",
    "department": "دپارتمان‌ها و معاونت‌ها",
    "form": "فرم‌ها و پاسخ‌ها",
    "settings": "تنظیمات سایت",
}


def _classify_perm_action(codename: str) -> tuple[str, str]:
    if codename.startswith("add_"):
        return ("افزودن", "success")
    if codename.startswith("change_"):
        return ("ویرایش", "info")
    if codename.startswith("delete_"):
        return ("حذف", "danger")
    if codename.startswith("view_"):
        return ("مشاهده", "teal")
    return ("سفارشی", "warning")


def _build_grouped_permissions(selected_ids: set[int]) -> list[dict]:
    apps: OrderedDict[str, dict] = OrderedDict()
    perms = Permission.objects.select_related("content_type").order_by(
        "content_type__app_label", "content_type__model", "codename"
    )
    for perm in perms:
        ct = perm.content_type
        app_key = ct.app_label
        model_key = f"{ct.app_label}__{ct.model}"
        if app_key not in apps:
            apps[app_key] = {
                "key": app_key,
                "label": APP_LABELS_FA.get(app_key, app_key),
                "models": OrderedDict(),
                "total": 0,
                "selected": 0,
            }
        models_map = apps[app_key]["models"]
        if model_key not in models_map:
            model_cls = ct.model_class()
            model_label = str(model_cls._meta.verbose_name) if model_cls else ct.model
            models_map[model_key] = {
                "key": model_key,
                "label": model_label,
                "model_code": ct.model,
                "items": [],
                "total": 0,
                "selected": 0,
            }
        action_label, action_variant = _classify_perm_action(perm.codename)
        is_selected = perm.pk in selected_ids
        models_map[model_key]["items"].append(
            {
                "id": perm.pk,
                "codename": perm.codename,
                "name": perm.name,
                "action_label": action_label,
                "action_variant": action_variant,
                "checked": is_selected,
                "search_text": f"{app_key} {APP_LABELS_FA.get(app_key, '')} {ct.model} {models_map[model_key]['label']} {perm.codename} {perm.name} {action_label}",
            }
        )
        models_map[model_key]["total"] += 1
        apps[app_key]["total"] += 1
        if is_selected:
            models_map[model_key]["selected"] += 1
            apps[app_key]["selected"] += 1

    result = []
    for app_data in apps.values():
        app_data["models"] = list(app_data["models"].values())
        app_data["all_selected"] = app_data["total"] > 0 and app_data["selected"] == app_data["total"]
        for m in app_data["models"]:
            m["all_selected"] = m["total"] > 0 and m["selected"] == m["total"]
        result.append(app_data)
    return result


class AdminUserListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/users/list.html"
    context_object_name = "users"
    paginate_by = 20
    required_perms = ("user.view_user", "user.add_user", "user.change_user", "user.delete_user")
    require_all_perms = False
    panel_active_nav = "users"
    panel_page_title = "مدیریت کاربران"
    panel_page_subtitle = "حساب‌های کاربری، نقش‌ها، قفل امنیتی و تخصیص معاونت‌ها"

    def get_queryset(self):
        qs = (
            User.objects.select_related("department")
            .prefetch_related("groups")
            .defer("password")
        )
        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
            )

        user_type = (self.request.GET.get("type_of_user") or "").strip()
        if user_type in dict(User.TypeOfUser.choices):
            qs = qs.filter(type_of_user=user_type)

        dept_id = safe_int(self.request.GET.get("department"))
        if dept_id:
            qs = qs.filter(department_id=dept_id)

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        locked = self.request.GET.get("locked", "")
        if locked == "1":
            qs = qs.filter(is_active=False, login_temp__gte=3)

        return qs.order_by("-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        departments = list(Department.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["filter_fields"] = [
            build_filter_field("type_of_user", "نوع حساب", list(User.TypeOfUser.choices), self.request.GET.get("type_of_user", "")),
            build_filter_field("department", "معاونت", [(str(k), v) for k, v in departments], self.request.GET.get("department", "")),
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال / قفل‌شده")], self.request.GET.get("is_active", "")),
            build_filter_field("locked", "قفل امنیتی", [("1", "حساب‌های قفل‌شده")], self.request.GET.get("locked", "")),
        ]
        context["reset_url"] = reverse("admin_panel:user_list")
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("user.add_user")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("user.change_user")
        return context


class AdminUserCreateView(AdminPanelContextMixin, AdminPanelPermissionMixin, CreateView):
    model = User
    form_class = UserAdminCreateForm
    template_name = "admin-panel/users/form.html"
    success_url = reverse_lazy("admin_panel:user_list")
    required_perms = ("user.add_user",)
    panel_active_nav = "users"
    panel_page_title = "ایجاد کاربر جدید"
    panel_page_subtitle = "تعریف حساب کاربری، نقش، گروه‌ها و رمز عبور امن"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["actor"] = self.request.user
        return kwargs

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت کاربران", "url": reverse("admin_panel:user_list")},
            {"label": "ایجاد کاربر", "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_create"] = True
        return context

    def form_valid(self, form):
        messages.success(self.request, "کاربر جدید با موفقیت ایجاد شد.")
        return super().form_valid(form)


class AdminUserUpdateView(AdminPanelContextMixin, AdminPanelPermissionMixin, UpdateView):
    model = User
    form_class = UserAdminUpdateForm
    template_name = "admin-panel/users/form.html"
    success_url = reverse_lazy("admin_panel:user_list")
    required_perms = ("user.change_user",)
    panel_active_nav = "users"
    panel_page_title = "ویرایش کاربر"
    panel_page_subtitle = "ویرایش مشخصات، نقش، معاونت و تغییر اختیاری رمز عبور"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.is_superuser and not self.request.user.is_superuser:
            raise PermissionDenied("تنها مدیر ارشد مجاز به ویرایش حساب مدیر ارشد است.")
        return obj

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["actor"] = self.request.user
        return kwargs

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت کاربران", "url": reverse("admin_panel:user_list")},
            {"label": self.object.username, "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_create"] = False
        return context

    def form_valid(self, form):
        messages.success(self.request, "اطلاعات کاربر با موفقیت به‌روزرسانی شد.")
        return super().form_valid(form)


class AdminUserToggleActiveView(AdminPanelPermissionMixin, View):
    required_perms = ("user.change_user",)

    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target.is_superuser and not request.user.is_superuser:
            raise PermissionDenied("تنها مدیر ارشد مجاز به تغییر وضعیت مدیر ارشد است.")
        if target.pk == request.user.pk:
            messages.error(request, "امکان غیرفعال کردن حساب کاربری خودتان وجود ندارد.")
            return redirect("admin_panel:user_list")
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        state_label = "فعال" if target.is_active else "غیرفعال"
        messages.success(request, f"وضعیت حساب «{target.username}» به {state_label} تغییر یافت.")
        return redirect("admin_panel:user_list")


class AdminUserToggleLockView(AdminPanelPermissionMixin, View):
    required_perms = ("user.change_user",)

    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target.is_superuser and not request.user.is_superuser:
            raise PermissionDenied("تنها مدیر ارشد مجاز به تغییر وضعیت قفل مدیر ارشد است.")
        if target.pk == request.user.pk:
            messages.error(request, "امکان قفل کردن حساب کاربری خودتان وجود ندارد.")
            return redirect("admin_panel:user_list")
        if target.is_active:
            target.lock_account()
            messages.warning(request, f"حساب «{target.username}» قفل شد.")
        else:
            target.unlock_account()
            messages.success(request, f"قفل حساب «{target.username}» باز شد و شمارنده تلاش ناموفق صفر گردید.")
        return redirect("admin_panel:user_list")


class AdminGroupListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/permissions/list.html"
    context_object_name = "groups"
    paginate_by = 20
    required_perms = (
        "auth.view_group",
        "auth.add_group",
        "auth.change_group",
        "auth.delete_group",
        "auth.view_permission",
    )
    require_all_perms = False
    panel_active_nav = "permissions"
    panel_page_title = "گروه‌ها و مجوزها"
    panel_page_subtitle = "مدیریت نقش‌ها و ماتریس مجوزهای Django Auth"

    def get_queryset(self):
        qs = Group.objects.annotate(
            users_count=Count("user", distinct=True),
            perms_count=Count("permissions", distinct=True),
        )
        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(name__icontains=q)
        return qs.order_by("name")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["filter_fields"] = []
        context["reset_url"] = reverse("admin_panel:permission_list")
        context["total_permissions_count"] = Permission.objects.count()
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("auth.add_group")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("auth.change_group")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("auth.delete_group")
        return context


class AdminGroupCreateView(AdminPanelContextMixin, AdminPanelPermissionMixin, CreateView):
    model = Group
    form_class = GroupAdminForm
    template_name = "admin-panel/permissions/form.html"
    success_url = reverse_lazy("admin_panel:permission_list")
    required_perms = ("auth.add_group",)
    panel_active_nav = "permissions"
    panel_page_title = "ایجاد گروه دسترسی جدید"
    panel_page_subtitle = "تعیین نام گروه و انتخاب مجوزهای مدل‌های سیستم"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "گروه‌ها و مجوزها", "url": reverse("admin_panel:permission_list")},
            {"label": "ایجاد گروه", "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]
        if form.is_bound:
            selected_ids = {int(v) for v in form.data.getlist("permissions") if str(v).isdigit()}
        else:
            selected_ids = set()
        context["permission_apps"] = _build_grouped_permissions(selected_ids)
        return context

    def form_valid(self, form):
        with transaction.atomic():
            self.object = form.save(commit=False)
            self.object.save()
            self.object.permissions.set(form.cleaned_data["permissions"])
        messages.success(self.request, "گروه دسترسی جدید با موفقیت ایجاد شد.")
        return redirect(self.get_success_url())


class AdminGroupUpdateView(AdminPanelContextMixin, AdminPanelPermissionMixin, UpdateView):
    model = Group
    form_class = GroupAdminForm
    template_name = "admin-panel/permissions/form.html"
    success_url = reverse_lazy("admin_panel:permission_list")
    required_perms = ("auth.change_group",)
    panel_active_nav = "permissions"
    panel_page_title = "ویرایش گروه دسترسی"
    panel_page_subtitle = "تنظیم دقیق مجوزهای گروه بر اساس اپلیکیشن و مدل"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "گروه‌ها و مجوزها", "url": reverse("admin_panel:permission_list")},
            {"label": self.object.name, "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]
        if form.is_bound:
            selected_ids = {int(v) for v in form.data.getlist("permissions") if str(v).isdigit()}
        else:
            selected_ids = set(self.object.permissions.values_list("id", flat=True))
        context["permission_apps"] = _build_grouped_permissions(selected_ids)
        return context

    def form_valid(self, form):
        with transaction.atomic():
            self.object = form.save(commit=False)
            self.object.save()
            self.object.permissions.set(form.cleaned_data["permissions"])
        messages.success(self.request, "مجوزهای گروه با موفقیت به‌روزرسانی شد.")
        return redirect(self.get_success_url())


class AdminGroupDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("auth.delete_group",)

    def post(self, request, pk):
        group = get_object_or_404(Group, pk=pk)
        name = group.name
        group.delete()
        messages.success(request, f"گروه «{name}» با موفقیت حذف شد.")
        return redirect("admin_panel:permission_list")
