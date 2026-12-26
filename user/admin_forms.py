"""Admin panel forms for User, Group, and Permission management."""

from __future__ import annotations

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError

from common.admin_forms import DarkGlassFormMixin
from department.models import Department
from user.models import User


class UserAdminCreateForm(DarkGlassFormMixin, forms.ModelForm):
    password1 = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        required=True,
    )
    password2 = forms.CharField(
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        required=True,
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "type_of_user",
            "department",
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
        )

    def __init__(self, *args, actor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        self.fields["department"].queryset = Department.objects.filter(is_deleted=False).order_by("name")
        self.fields["department"].empty_label = "بدون معاونت"
        self.fields["groups"].queryset = Group.objects.all().order_by("name")
        if not (actor and actor.is_superuser):
            self.fields.pop("is_superuser", None)
        self._style_admin_fields()
        self.fields["username"].widget.attrs.setdefault("dir", "ltr")
        self.fields["email"].widget.attrs.setdefault("dir", "ltr")

    def clean(self):
        cleaned = super().clean()
        pw1 = cleaned.get("password1")
        pw2 = cleaned.get("password2")
        if pw1 and pw2 and pw1 != pw2:
            self.add_error("password2", "رمز عبور و تکرار آن یکسان نیستند.")
        elif pw1:
            try:
                password_validation.validate_password(pw1, user=self.instance)
            except ValidationError as exc:
                self.add_error("password1", exc)
        return cleaned

    def save(self, commit=True):
        password = self.cleaned_data["password1"]
        user = super().save(commit=False)
        user.set_password(password)
        if not (self.actor and self.actor.is_superuser):
            user.is_superuser = False
        if commit:
            user.save()
            self.save_m2m()
        return user


class UserAdminUpdateForm(DarkGlassFormMixin, forms.ModelForm):
    new_password1 = forms.CharField(
        label="رمز عبور جدید (اختیاری)",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        required=False,
        help_text="اگر نمی‌خواهید رمز عبور تغییر کند، این فیلد را خالی بگذارید.",
    )
    new_password2 = forms.CharField(
        label="تکرار رمز عبور جدید",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        required=False,
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "type_of_user",
            "department",
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
        )

    def __init__(self, *args, actor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        self.fields["department"].queryset = Department.objects.filter(is_deleted=False).order_by("name")
        self.fields["department"].empty_label = "بدون معاونت"
        self.fields["groups"].queryset = Group.objects.all().order_by("name")
        if not (actor and actor.is_superuser):
            self.fields.pop("is_superuser", None)
        self._style_admin_fields()
        self.fields["username"].widget.attrs.setdefault("dir", "ltr")
        self.fields["email"].widget.attrs.setdefault("dir", "ltr")

    def clean(self):
        cleaned = super().clean()
        pw1 = cleaned.get("new_password1")
        pw2 = cleaned.get("new_password2")
        if pw1 or pw2:
            if pw1 != pw2:
                self.add_error("new_password2", "رمز عبور جدید و تکرار آن یکسان نیستند.")
            else:
                try:
                    password_validation.validate_password(pw1, user=self.instance)
                except ValidationError as exc:
                    self.add_error("new_password1", exc)

        if self.actor and self.instance.pk == self.actor.pk:
            if cleaned.get("is_active") is False:
                self.add_error("is_active", "امکان غیرفعال کردن حساب کاربری خودتان وجود ندارد.")
            if "is_superuser" in self.fields and cleaned.get("is_superuser") is False and self.actor.is_superuser:
                self.add_error("is_superuser", "امکان لغو دسترسی مدیر ارشد از حساب خودتان وجود ندارد.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        new_pw = self.cleaned_data.get("new_password1")
        if new_pw:
            user.set_password(new_pw)
        if not (self.actor and self.actor.is_superuser):
            # Preserve existing superuser flag untouched for non-superusers (guarded at view level too)
            if self.instance.pk:
                user.is_superuser = User.objects.filter(pk=self.instance.pk).values_list("is_superuser", flat=True).first() or False
            else:
                user.is_superuser = False
        if commit:
            user.save()
            self.save_m2m()
        return user


class GroupAdminForm(DarkGlassFormMixin, forms.ModelForm):
    permissions = forms.ModelMultipleChoiceField(
        queryset=Permission.objects.select_related("content_type").order_by(
            "content_type__app_label", "content_type__model", "codename"
        ),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="مجوزها",
    )

    class Meta:
        model = Group
        fields = ("name", "permissions")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_admin_fields()
