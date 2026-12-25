from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import reverse

from .forms import (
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
from common.sanitizer import sanitize_url

from .models import Site
from .services import get_all_singleton_instances, get_site_instance


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    """Single unified Django Admin entry point for all 9 settings models."""

    change_form_template = "admin/settings/unified_settings.html"

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied
        site = get_site_instance()
        return HttpResponseRedirect(reverse("admin:settings_site_change", args=[site.pk]))

    def add_view(self, request, form_url="", extra_context=None):
        return self.changelist_view(request, extra_context=extra_context)

    def _build_forms(self, instances, data=None, files=None):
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

    def _build_sections(self, bound_forms, instances):
        site_form = bound_forms["site"]
        site_general = [site_form[name] for name in SITE_GENERAL_FIELDS if name in site_form.fields]
        site_branding = [site_form[name] for name in SITE_BRANDING_FIELDS if name in site_form.fields]
        site_general_errors = sum(len(f.errors) for f in site_general)
        site_branding_errors = sum(len(f.errors) for f in site_branding)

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
                "logo_preview_url": instances["site"].logo.url if instances["site"].logo else "",
                "favicon_preview_url": instances["site"].favicon.url if instances["site"].favicon else "",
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
                "subtitle": "متن معرفی، ستون‌های سه‌گانه لینک‌ها، پیام‌های پایین صفحه و طرح خطی سی‌وسه‌پل",
                "fields": list(bound_forms["footer"]),
                "non_field_errors": bound_forms["footer"].non_field_errors(),
                "error_count": sum(len(e) for e in bound_forms["footer"].errors.values()),
            },
            {
                "id": "section-main-page",
                "title": "۶. تنظیمات صفحه اصلی",
                "subtitle": "صفحه ورود، هیرو، آمارها، نوار اخبار و تمام بخش‌های صفحه اصلی (با Cache ۲۴ ساعته)",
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

    @property
    def media(self):
        return super().media + forms.Media(
            css={"all": ("css/ckeditor_rtl.css",)},
            js=("django_ckeditor_5/dist/translations/fa.js",),
        )

    def change_view(self, request, object_id, form_url="", extra_context=None):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied

        instances = get_all_singleton_instances()
        site = instances["site"]

        if str(site.pk) != str(object_id):
            return HttpResponseRedirect(reverse("admin:settings_site_change", args=[site.pk]))

        _required_change_perms = (
            "settings.change_site",
            "settings.change_sitesocialmedia",
            "settings.change_siteheader",
            "settings.change_sitefooter",
            "settings.change_sitemainpage",
            "settings.change_sitepostpages",
            "settings.change_sitedepartmentpages",
            "settings.change_siteformspages",
            "settings.change_siteeventpages",
        )
        can_change = self.has_change_permission(request, site) and (
            request.user.is_superuser
            or all(request.user.has_perm(perm) for perm in _required_change_perms)
        )
        if request.method == "POST":
            if not can_change:
                raise PermissionDenied
            bound_forms = self._build_forms(instances, data=request.POST, files=request.FILES)
            # Validate ALL 9 ModelForms before saving any row so partial writes cannot happen.
            all_valid = all(form.is_valid() for form in bound_forms.values())
            if all_valid:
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
                return HttpResponseRedirect(reverse("admin:settings_site_change", args=[saved_site.pk]))
            messages.error(
                request,
                "ذخیره‌سازی انجام نشد. لطفاً خطاهای مشخص‌شده در بخش‌های فرم را برطرف کرده و دوباره تلاش کنید.",
            )
        else:
            bound_forms = self._build_forms(instances)

        combined_media = self.media
        for form in bound_forms.values():
            combined_media = combined_media + form.media

        sections = self._build_sections(bound_forms, instances)
        total_errors = sum(section["error_count"] for section in sections)

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": site,
            "title": "تنظیمات یکپارچه سایت",
            "sections": sections,
            "total_errors": total_errors,
            "can_change": can_change,
            "media": combined_media,
            "developer_message": instances["footer"].bottom_middle_developer_message,
            "developer_link": sanitize_url(
                instances["footer"].bottom_middle_developer_message_link,
                fallback="#",
                allow_relative=False,
                allow_mailto_tel=False,
            )
            if instances["footer"].bottom_middle_developer_message_link
            else "",
        }
        if extra_context:
            context.update(extra_context)
        return TemplateResponse(request, self.change_form_template, context)
