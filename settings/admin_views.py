"""Unified Site Settings view for the ModularCMS custom admin panel.

Reuses all 9 existing ModelForms from settings/forms.py and
get_all_singleton_instances() from settings/services.py.
Cache invalidation runs automatically via settings/signals.py on_commit hooks.
"""

from __future__ import annotations

import json

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import QueryDict
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView

from common.admin_mixins import (
    AdminPanelContextMixin,
    AdminPanelPermissionMixin,
    SETTINGS_CHANGE_PERMS,
    SETTINGS_VIEW_PERMS,
)
from common.sanitizer import sanitize_url
from settings.forms import (
    SITE_BRANDING_FIELDS,
    SITE_GENERAL_FIELDS,
    SiteDepartmentPagesForm,
    SiteEventPagesForm,
    SiteFooterForm,
    SiteFormsPagesForm,
    SiteHeaderForm,
    SiteMainPageForm,
    SitePostPagesForm,
    SiteSettingsForm,
    SiteSocialMediaForm,
)
from settings.services import get_all_singleton_instances


def _build_settings_forms(instances, data=None, files=None) -> dict:
    return {
        "site": SiteSettingsForm(data=data, files=files, instance=instances["site"], prefix="site"),
        "social": SiteSocialMediaForm(data=data, files=files, instance=instances["social"], prefix="social"),
        "header": SiteHeaderForm(data=data, files=files, instance=instances["header"], prefix="header"),
        "footer": SiteFooterForm(data=data, files=files, instance=instances["footer"], prefix="footer"),
        "main": SiteMainPageForm(data=data, files=files, instance=instances["main"], prefix="main"),
        "post": SitePostPagesForm(data=data, files=files, instance=instances["post"], prefix="post"),
        "department": SiteDepartmentPagesForm(data=data, files=files, instance=instances["department"], prefix="department"),
        "forms": SiteFormsPagesForm(data=data, files=files, instance=instances["forms"], prefix="forms"),
        "event": SiteEventPagesForm(data=data, files=files, instance=instances["event"], prefix="event"),
    }


def _build_sections(bound_forms: dict, instances: dict) -> list[dict]:
    site_form = bound_forms["site"]
    site_general = [site_form[name] for name in SITE_GENERAL_FIELDS if name in site_form.fields]
    site_branding = [site_form[name] for name in SITE_BRANDING_FIELDS if name in site_form.fields]
    site_general_errors = sum(len(f.errors) for f in site_general)
    site_branding_errors = sum(len(f.errors) for f in site_branding)

    logo_preview_url = ""
    if instances["site"].logo and getattr(instances["site"].logo, "name", ""):
        try:
            logo_preview_url = instances["site"].logo.url
        except ValueError:
            logo_preview_url = ""

    favicon_preview_url = ""
    if instances["site"].favicon and getattr(instances["site"].favicon, "name", ""):
        try:
            favicon_preview_url = instances["site"].favicon.url
        except ValueError:
            favicon_preview_url = ""

    return [
        {
            "id": "section-site-general",
            "title": "۱. تنظیمات عمومی سایت",
            "subtitle": "نام پایگاه، برندینگ متنی، توضیحات و تنظیمات سئوی پایه",
            "fields": site_general,
            "non_field_errors": site_form.non_field_errors(),
            "error_count": site_general_errors + len(site_form.non_field_errors()),
        },
        {
            "id": "section-site-branding",
            "title": "۲. تنظیمات لوگو و هویت بصری",
            "subtitle": "لوگو، فاوآیکون، مسیرهای پیش‌فرض static و متن جایگزین (Alt)",
            "fields": site_branding,
            "non_field_errors": [],
            "error_count": site_branding_errors,
            "logo_preview_url": logo_preview_url,
            "favicon_preview_url": favicon_preview_url,
        },
        {
            "id": "section-social",
            "title": "۳. تنظیمات شبکه‌های اجتماعی",
            "subtitle": "لینک‌ها، آیکون‌ها، SVGهای امن و برچسب‌های درگاه‌های ارتباطی",
            "fields": list(bound_forms["social"]),
            "non_field_errors": bound_forms["social"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["social"].errors.values()),
        },
        {
            "id": "section-header",
            "title": "۴. تنظیمات هدر",
            "subtitle": "منوی اصلی، مگامنو، دکمه ورود، منوی موبایل و نوار سریع پایین صفحه",
            "fields": list(bound_forms["header"]),
            "non_field_errors": bound_forms["header"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["header"].errors.values()),
        },
        {
            "id": "section-footer",
            "title": "۵. تنظیمات فوتر",
            "subtitle": "متن معرفی، ستون‌های سه‌گانه لینک‌ها، پیام‌های پایین صفحه و طرح خطی",
            "fields": list(bound_forms["footer"]),
            "non_field_errors": bound_forms["footer"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["footer"].errors.values()),
        },
        {
            "id": "section-main-page",
            "title": "۶. تنظیمات صفحه اصلی",
            "subtitle": "صفحه ورود، هیرو، آمارها، نوار اخبار و تمام بخش‌های صفحه اصلی",
            "fields": list(bound_forms["main"]),
            "non_field_errors": bound_forms["main"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["main"].errors.values()),
        },
        {
            "id": "section-post-pages",
            "title": "۷. تنظیمات صفحات پست",
            "subtitle": "متن‌ها و تنظیمات مشترک صفحات لیست و جزئیات اخبار و اطلاعیه‌ها",
            "fields": list(bound_forms["post"]),
            "non_field_errors": bound_forms["post"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["post"].errors.values()),
        },
        {
            "id": "section-department-pages",
            "title": "۸. تنظیمات صفحات معاونت‌ها",
            "subtitle": "متن‌ها و تنظیمات مشترک صفحات لیست و جزئیات معاونت‌ها",
            "fields": list(bound_forms["department"]),
            "non_field_errors": bound_forms["department"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["department"].errors.values()),
        },
        {
            "id": "section-forms-pages",
            "title": "۹. تنظیمات صفحات فرم‌ها",
            "subtitle": "متن‌ها، راهنماها و تنظیمات مشترک صفحات لیست و جزئیات فرم‌ها",
            "fields": list(bound_forms["forms"]),
            "non_field_errors": bound_forms["forms"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["forms"].errors.values()),
        },
        {
            "id": "section-event-pages",
            "title": "۱۰. تنظیمات صفحات رویدادها",
            "subtitle": "متن‌ها، تب‌ها و تنظیمات مشترک صفحات لیست و جزئیات رویدادها",
            "fields": list(bound_forms["event"]),
            "non_field_errors": bound_forms["event"].non_field_errors(),
            "error_count": sum(len(e) for e in bound_forms["event"].errors.values()),
        },
    ]


class AdminSettingsEditView(AdminPanelContextMixin, AdminPanelPermissionMixin, TemplateView):
    template_name = "admin-panel/settings/edit.html"
    required_perms = SETTINGS_VIEW_PERMS + SETTINGS_CHANGE_PERMS
    require_all_perms = False
    panel_active_nav = "settings"
    panel_page_title = "تنظیمات یکپارچه سایت"
    panel_page_subtitle = "مدیریت اتمی تمامی ۹ مدل تنظیمات پویا، برندینگ، هدر، فوتر و صفحات سامانه"

    def get_panel_breadcrumbs(self):
        return [{"label": "تنظیمات سایت", "url": reverse("admin_panel:settings_edit")}]

    def _can_change_all(self, user) -> bool:
        return user.is_superuser or all(user.has_perm(p) for p in SETTINGS_CHANGE_PERMS)

    def _build_context(self, bound_forms: dict, instances: dict, can_change: bool) -> dict:
        context = self.get_context_data()
        combined_media = forms.Media(
            css={"all": ("css/ckeditor_rtl.css",)},
            js=("django_ckeditor_5/dist/translations/fa.js",),
        )
        for form in bound_forms.values():
            combined_media = combined_media + form.media

        sections = _build_sections(bound_forms, instances)
        total_errors = sum(sec["error_count"] for sec in sections)
        dev_link_raw = instances["footer"].bottom_middle_developer_message_link
        context.update(
            {
                "sections": sections,
                "total_errors": total_errors,
                "can_change": can_change,
                "media": combined_media,
                "developer_message": instances["footer"].bottom_middle_developer_message,
                "developer_link": sanitize_url(
                    dev_link_raw,
                    fallback="#",
                    allow_relative=False,
                    allow_mailto_tel=False,
                )
                if dev_link_raw
                else "",
            }
        )
        return context

    def get(self, request, *args, **kwargs):
        instances = get_all_singleton_instances()
        bound_forms = _build_settings_forms(instances)
        return self.render_to_response(
            self._build_context(bound_forms, instances, can_change=self._can_change_all(request.user))
        )

    @staticmethod
    def _unpack_post_data(request):
        raw_payload = request.POST.get("settings_payload")
        if raw_payload is None or raw_payload == "":
            return request.POST
        try:
            parsed = json.loads(raw_payload)
        except (TypeError, ValueError):
            return None
        if not isinstance(parsed, dict):
            return None
        qd = QueryDict(mutable=True)
        for key, value in parsed.items():
            if not isinstance(key, str):
                continue
            if isinstance(value, list):
                qd.setlist(key, ["" if v is None else str(v) for v in value])
            elif value is not None:
                qd[key] = str(value)
        return qd

    def post(self, request, *args, **kwargs):
        if not self._can_change_all(request.user):
            raise PermissionDenied("شما مجوز ویرایش کامل تنظیمات سایت را ندارید.")

        instances = get_all_singleton_instances()
        post_data = self._unpack_post_data(request)
        if post_data is None:
            messages.error(request, "ساختار داده‌های ارسالی تنظیمات نامعتبر است.")
            return self.render_to_response(
                self._build_context(_build_settings_forms(instances), instances, can_change=True)
            )
        bound_forms = _build_settings_forms(instances, data=post_data, files=request.FILES)

        # Validate ALL 9 forms before writing a single row so partial saves cannot occur.
        if all(form.is_valid() for form in bound_forms.values()):
            with transaction.atomic():
                saved_site = bound_forms["site"].save()
                saved_social = bound_forms["social"].save()

                header_obj = bound_forms["header"].save(commit=False)
                header_obj.site = saved_site
                header_obj.social_media_links = saved_social
                header_obj.save()

                footer_obj = bound_forms["footer"].save(commit=False)
                footer_obj.site = saved_site
                footer_obj.social_media_links = saved_social
                footer_obj.save()

                for key in ("main", "post", "department", "forms", "event"):
                    bound_forms[key].save()

            messages.success(
                request,
                "تمامی تنظیمات سایت با موفقیت ذخیره شد و کش‌های مرتبط پس از ثبت نهایی پاک‌سازی شدند.",
            )
            return redirect("admin_panel:settings_edit")

        messages.error(
            request,
            "ذخیره‌سازی انجام نشد. لطفاً خطاهای مشخص‌شده در بخش‌های فرم را برطرف کرده و دوباره تلاش کنید.",
        )
        return self.render_to_response(
            self._build_context(bound_forms, instances, can_change=True)
        )
