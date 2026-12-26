"""Admin panel forms for PostCategory and Post."""

from __future__ import annotations

from django import forms
from django_ckeditor_5.widgets import CKEditor5Widget

from common.admin_forms import DarkGlassFormMixin
from department.models import Department
from post.models import Post, PostCategory


class PostCategoryAdminForm(DarkGlassFormMixin, forms.ModelForm):
    class Meta:
        model = PostCategory
        fields = ("name", "slug", "sort_number", "is_active")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_admin_fields()
        self.fields["name"].widget.attrs.setdefault("data-slug-target", "id_slug")
        self.fields["slug"].widget.attrs.setdefault("dir", "ltr")


class PostAdminForm(DarkGlassFormMixin, forms.ModelForm):
    class Meta:
        model = Post
        fields = (
            "name",
            "slug",
            "tag",
            "category",
            "department",
            "short_description",
            "description",
            "reading_time",
            "published_at",
            "sort_number",
            "is_active",
            "seo_title",
            "seo_description",
            "focus_keyword",
            "schema_type",
            "link",
            "link_name",
            "link_description",
            "logo",
            "logo_alt",
            "image",
            "image_alt",
            "file",
        )
        widgets = {
            "description": CKEditor5Widget(config_name="default"),
            "short_description": forms.Textarea(attrs={"rows": 3}),
            "seo_description": forms.Textarea(attrs={"rows": 3}),
            "link_description": forms.Textarea(attrs={"rows": 2}),
            "published_at": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = PostCategory.objects.filter(is_deleted=False).order_by("-sort_number", "name")
        self.fields["department"].queryset = Department.objects.filter(is_deleted=False).order_by("-sort_number", "name")
        self.fields["department"].empty_label = "بدون معاونت"
        self._format_datetime_initial(("published_at",))
        self._style_admin_fields()
        self.fields["name"].widget.attrs.setdefault("data-slug-target", "id_slug")
        self.fields["slug"].widget.attrs.setdefault("dir", "ltr")
        self.fields["link"].widget.attrs.setdefault("dir", "ltr")

    def clean_link(self):
        return self.clean_safe_url("link", allow_relative=False)

    def clean_logo(self):
        return self._validate_uploaded_image("logo", max_kb=100)

    def clean_image(self):
        return self._validate_uploaded_image("image", max_kb=100)
