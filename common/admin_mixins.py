"""Shared mixins, permission guards, and helpers for the ModularCMS custom admin panel."""

from __future__ import annotations

from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.urls import reverse_lazy

from common.views import BaseTemplateView
from settings.services import get_shared_layout_context


SETTINGS_MODELS = (
    "site",
    "sitesocialmedia",
    "siteheader",
    "sitefooter",
    "sitemainpage",
    "sitepostpages",
    "sitedepartmentpages",
    "siteformspages",
    "siteeventpages",
)

SETTINGS_CHANGE_PERMS = tuple(f"settings.change_{m}" for m in SETTINGS_MODELS)
SETTINGS_VIEW_PERMS = tuple(f"settings.view_{m}" for m in SETTINGS_MODELS)


def compute_panel_perms(user) -> dict[str, bool]:
    """Compute sidebar visibility flags strictly from real Django permissions."""
    if not user or not user.is_authenticated:
        return {
            "post": False,
            "post_category": False,
            "event": False,
            "department": False,
            "form": False,
            "form_category": False,
            "form_answer": False,
            "user": False,
            "permission": False,
            "settings": False,
        }

    def has_any(perms: tuple[str, ...]) -> bool:
        return user.is_superuser or any(user.has_perm(p) for p in perms)

    return {
        "post": has_any(("post.view_post", "post.add_post", "post.change_post", "post.delete_post")),
        "post_category": has_any(
            (
                "post.view_postcategory",
                "post.add_postcategory",
                "post.change_postcategory",
                "post.delete_postcategory",
            )
        ),
        "event": has_any(("event.view_event", "event.add_event", "event.change_event", "event.delete_event")),
        "department": has_any(
            (
                "department.view_department",
                "department.add_department",
                "department.change_department",
                "department.delete_department",
            )
        ),
        "form": has_any(("form.view_form", "form.add_form", "form.change_form", "form.delete_form")),
        "form_category": has_any(
            (
                "form.view_formcategory",
                "form.add_formcategory",
                "form.change_formcategory",
                "form.delete_formcategory",
            )
        ),
        "form_answer": has_any(
            ("form.view_formanswer", "form.change_formanswer", "form.delete_formanswer")
        ),
        "user": has_any(("user.view_user", "user.add_user", "user.change_user", "user.delete_user")),
        "permission": has_any(
            ("auth.view_group", "auth.add_group", "auth.change_group", "auth.delete_group", "auth.view_permission")
        ),
        "settings": has_any(SETTINGS_VIEW_PERMS + SETTINGS_CHANGE_PERMS),
    }


def user_can_access_panel(user) -> bool:
    """Allow active staff/superusers or users with at least one real panel permission."""
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return any(compute_panel_perms(user).values())


def querystring_without_page(request) -> str:
    """Preserve active search/filter params across pagination links without duplicating page."""
    params = request.GET.copy()
    params.pop("page", None)
    clean_items = []
    for key, values in params.lists():
        for value in values:
            if value != "":
                clean_items.append((key, value))
    return urlencode(clean_items)


def build_filter_field(name: str, label: str, options: list[tuple[str, str]], current_value: str) -> dict:
    """Build normalized filter config for templates/admin-panel/includes/search-filter.html."""
    current = str(current_value or "")
    return {
        "name": name,
        "label": label,
        "options": [
            {"value": str(value), "label": str(opt_label), "selected": str(value) == current}
            for value, opt_label in options
        ],
    }


def safe_int(value: str | None, default: int | None = None) -> int | None:
    if value in (None, ""):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def soft_delete_instance(obj) -> None:
    """Soft-delete a BaseModel subclass without hard-deleting records."""
    obj.is_deleted = True
    obj.is_active = False
    update_fields = ["is_deleted", "is_active"]
    if hasattr(obj, "updated_at"):
        update_fields.append("updated_at")
    obj.save(update_fields=update_fields)


def restore_instance(obj) -> None:
    """Restore a soft-deleted BaseModel subclass."""
    obj.is_deleted = False
    obj.is_active = True
    update_fields = ["is_deleted", "is_active"]
    if hasattr(obj, "updated_at"):
        update_fields.append("updated_at")
    obj.save(update_fields=update_fields)


class AdminPanelAccessMixin(LoginRequiredMixin):
    """Require authentication and panel-level access (staff, superuser, or assigned perms)."""

    login_url = reverse_lazy("user:login")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not user_can_access_panel(request.user):
            raise PermissionDenied("شما مجوز ورود به پنل مدیریت را ندارید.")
        return super().dispatch(request, *args, **kwargs)


class AdminPanelPermissionMixin(AdminPanelAccessMixin):
    """Enforce real Django model permissions per admin panel view."""

    required_perms: tuple[str, ...] = ()
    require_all_perms: bool = True

    def has_panel_permission(self, user) -> bool:
        if user.is_superuser:
            return True
        if not self.required_perms:
            return True
        checker = all if self.require_all_perms else any
        return checker(user.has_perm(perm) for perm in self.required_perms)

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not user_can_access_panel(request.user):
            raise PermissionDenied("شما مجوز ورود به پنل مدیریت را ندارید.")
        if not self.has_panel_permission(request.user):
            raise PermissionDenied("شما دسترسی لازم برای انجام این عملیات را ندارید.")
        return super(LoginRequiredMixin, self).dispatch(request, *args, **kwargs)


class AdminPanelContextMixin(BaseTemplateView):
    """Inject shared layout, navigation, breadcrumbs, and permission flags into RustTemplates views."""

    panel_active_nav: str = ""
    panel_page_title: str = "پیشخوان مدیریت"
    panel_page_subtitle: str = ""

    def get_panel_breadcrumbs(self) -> list[dict]:
        return [{"label": self.panel_page_title, "url": ""}]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        layout = get_shared_layout_context()
        for key, value in layout.items():
            context.setdefault(key, value)
        context["panel_perms"] = compute_panel_perms(self.request.user)
        context["panel_active_nav"] = self.panel_active_nav
        context["panel_page_title"] = self.panel_page_title
        context["panel_page_subtitle"] = self.panel_page_subtitle
        context["panel_breadcrumbs"] = self.get_panel_breadcrumbs()
        context["querystring_without_page"] = querystring_without_page(self.request)
        return context
