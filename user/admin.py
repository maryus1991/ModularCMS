from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "username",
        "full_name",
        "department",
        "type_of_user",
        "login_temp",
        "is_active",
        "is_staff",
    )
    list_filter = (
        "type_of_user",
        "department",
        "is_active",
        "is_staff",
        "is_superuser",
    )
    search_fields = ("username", "first_name", "last_name", "email")
    list_select_related = ("department",)
    ordering = ("-pk",)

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

    @admin.display(description="نام و نام خانوادگی")
    def full_name(self, obj):
        return obj.get_full_name() or "-"

    @admin.action(description="باز کردن قفل حساب‌های انتخاب‌شده")
    def unlock_selected_accounts(self, request, queryset):
        updated = queryset.update(is_active=True, login_temp=0)
        self.message_user(request, f"قفل {updated} حساب کاربری باز شد.")

    @admin.action(description="قفل کردن حساب‌های انتخاب‌شده")
    def lock_selected_accounts(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} حساب کاربری قفل شد.")