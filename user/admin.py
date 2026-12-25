from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from jalali_suite.admin import JalaliDateAdminMixin, JalaliDateFieldListFilter

from common.admin import (
    DepartmentFKSelectOptimizationMixin,
    DepartmentRelatedFieldListFilter,
)

from .models import User


@admin.register(User)
class UserAdmin(
    DepartmentFKSelectOptimizationMixin,
    JalaliDateAdminMixin,
    BaseUserAdmin,
):
    jalali_widgets_for_gregorian_fields = True
    jalali_date_hierarchy = True

    list_display = (
        "username",
        "full_name",
        "department",
        "type_of_user",
        "login_temp",
        "date_joined",
        "last_login",
        "is_active",
        "is_staff",
    )
    list_filter = (
        "type_of_user",
        ("department", DepartmentRelatedFieldListFilter),
        "is_active",
        "is_staff",
        "is_superuser",
        ("date_joined", JalaliDateFieldListFilter),
        ("last_login", JalaliDateFieldListFilter),
    )
    search_fields = ("username", "first_name", "last_name", "email", "department__name")
    list_select_related = ("department", "department__parent")
    ordering = ("-pk",)
    date_hierarchy = "date_joined"

    # اضافه کردن فیلدهای سفارشی به صفحه ویرایش کاربر
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "اطلاعات سازمانی و امنیتی",
            {
                "fields": ("department", "type_of_user", "login_temp"),
            },
        ),
    )

    # اضافه کردن فیلدهای سفارشی به صفحه ایجاد کاربر جدید
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (
            "اطلاعات سازمانی",
            {
                "fields": ("department", "type_of_user"),
            },
        ),
    )

    actions = ["unlock_selected_accounts", "lock_selected_accounts"]

    @property
    def media(self):
        return super().media + forms.Media(
            css={"all": ("css/ckeditor_rtl.css",)},
        )

    @admin.display(description="نام و نام خانوادگی")
    def full_name(self, obj):
        return obj.get_full_name() or "-"

    @admin.action(
        description="باز کردن قفل حساب‌های انتخاب‌شده",
        permissions=["change"],
    )
    def unlock_selected_accounts(self, request, queryset):
        target_qs = queryset if request.user.is_superuser else queryset.filter(is_superuser=False)
        updated = target_qs.update(is_active=True, login_temp=0)
        self.message_user(request, f"قفل {updated} حساب کاربری باز شد.")

    @admin.action(
        description="قفل کردن حساب‌های انتخاب‌شده",
        permissions=["change"],
    )
    def lock_selected_accounts(self, request, queryset):
        target_qs = queryset if request.user.is_superuser else queryset.filter(is_superuser=False)
        target_qs = target_qs.exclude(pk=request.user.pk)
        updated = target_qs.update(is_active=False)
        self.message_user(request, f"{updated} حساب کاربری قفل شد.")
