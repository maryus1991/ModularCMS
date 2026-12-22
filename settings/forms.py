from django import forms
from django_ckeditor_5.widgets import CKEditor5Widget

from .models import (
    Site,
    SiteDepartmentPages,
    SiteEventPages,
    SiteFooter,
    SiteFormsPages,
    SiteHeader,
    SiteMainPage,
    SitePostPages,
    SiteSocialMedia,
)

SITE_GENERAL_FIELDS = (
    "name",
    "brand_title",
    "brand_subtitle",
    "tag",
    "short_description",
    "description",
    "seo_title",
    "seo_description",
    "storage_warning_text",
)

SITE_BRANDING_FIELDS = (
    "logo",
    "logo_static_path",
    "logo_alt",
    "footer_logo_alt",
    "favicon",
    "favicon_static_path",
)


class _UnifiedSettingsFormMixin:
    """Apply consistent admin widget styling and RTL hints without touching global admin CSS."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.TextInput, forms.URLInput, forms.NumberInput)):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{existing} vTextField unified-input".strip()
            elif isinstance(widget, forms.Textarea) and not isinstance(widget, CKEditor5Widget):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{existing} vLargeTextField unified-textarea".strip()
                widget.attrs.setdefault("rows", 3)


class SiteSettingsForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = Site
        fields = (*SITE_GENERAL_FIELDS, *SITE_BRANDING_FIELDS)
        widgets = {
            "description": CKEditor5Widget(config_name="default"),
        }


class SiteSocialMediaForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SiteSocialMedia
        exclude = ("singleton_key", "is_active", "is_deleted", "sort_number")
        widgets = {
            "social_media_svg_1": forms.Textarea(attrs={"dir": "ltr", "rows": 4}),
            "social_media_svg_2": forms.Textarea(attrs={"dir": "ltr", "rows": 4}),
            "social_media_svg_3": forms.Textarea(attrs={"dir": "ltr", "rows": 4}),
            "social_media_url_1": forms.TextInput(attrs={"dir": "ltr"}),
            "social_media_url_2": forms.TextInput(attrs={"dir": "ltr"}),
            "social_media_url_3": forms.TextInput(attrs={"dir": "ltr"}),
            "social_media_icon_static_path_1": forms.TextInput(attrs={"dir": "ltr"}),
            "social_media_icon_static_path_2": forms.TextInput(attrs={"dir": "ltr"}),
            "social_media_icon_static_path_3": forms.TextInput(attrs={"dir": "ltr"}),
        }


class SiteHeaderForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SiteHeader
        exclude = ("singleton_key", "site", "social_media_links", "is_active", "is_deleted", "sort_number")
        widgets = {
            f"link_{i}_url": forms.TextInput(attrs={"dir": "ltr"})
            for i in range(1, 6)
        } | {"link_login_url": forms.TextInput(attrs={"dir": "ltr"})}


class SiteFooterForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SiteFooter
        exclude = (
            "singleton_key",
            "site",
            "social_media_links",
            "bottom_middle_developer_message",
            "bottom_middle_developer_message_link",
            "is_active",
            "is_deleted",
            "sort_number",
        )
        widgets = (
            {f"right_link_{i}_url": forms.TextInput(attrs={"dir": "ltr"}) for i in range(1, 7)}
            | {f"middle_link_{i}_url": forms.TextInput(attrs={"dir": "ltr"}) for i in range(1, 7)}
            | {f"left_link_{i}_url": forms.TextInput(attrs={"dir": "ltr"}) for i in range(1, 5)}
            | {"bridge_svg": forms.Textarea(attrs={"dir": "ltr", "rows": 5})}
        )


class SiteMainPageForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SiteMainPage
        exclude = ("singleton_key", "is_active", "is_deleted", "sort_number")
        widgets = {
            "hero_primary_cta_url": forms.TextInput(attrs={"dir": "ltr"}),
            "hero_secondary_cta_url": forms.TextInput(attrs={"dir": "ltr"}),
        }


class SitePostPagesForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SitePostPages
        exclude = ("singleton_key", "is_active", "is_deleted", "sort_number")


class SiteDepartmentPagesForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SiteDepartmentPages
        exclude = ("singleton_key", "is_active", "is_deleted", "sort_number")


class SiteFormsPagesForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SiteFormsPages
        exclude = ("singleton_key", "is_active", "is_deleted", "sort_number")


class SiteEventPagesForm(_UnifiedSettingsFormMixin, forms.ModelForm):
    class Meta:
        model = SiteEventPages
        exclude = ("singleton_key", "is_active", "is_deleted", "sort_number")
