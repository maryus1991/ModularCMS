"""Custom admin panel views for PostCategory and Post."""

from __future__ import annotations

from django import forms
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from common.admin_mixins import (
    AdminPanelContextMixin,
    AdminPanelPermissionMixin,
    build_filter_field,
    restore_instance,
    safe_int,
    soft_delete_instance,
)
from department.models import Department
from post.admin_forms import PostAdminForm, PostCategoryAdminForm
from post.models import Post, PostCategory


def _ckeditor_media() -> forms.Media:
    return forms.Media(
        css={"all": ("css/ckeditor_rtl.css",)},
        js=("django_ckeditor_5/dist/translations/fa.js",),
    )


class AdminPostCategoryListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/post-categories/list.html"
    context_object_name = "categories"
    paginate_by = 20
    required_perms = (
        "post.view_postcategory",
        "post.add_postcategory",
        "post.change_postcategory",
        "post.delete_postcategory",
    )
    require_all_perms = False
    panel_active_nav = "post_categories"
    panel_page_title = "دسته‌بندی پست‌ها"
    panel_page_subtitle = "مدیریت و سازماندهی دسته‌بندی‌های اخبار، بیانیه‌ها و مقالات"

    def get_queryset(self):
        deleted_flag = self.request.GET.get("deleted", "")
        qs = PostCategory.objects.annotate(
            posts_count=Count("posts", filter=Q(posts__is_deleted=False), distinct=True)
        )
        qs = qs.filter(is_deleted=True) if deleted_flag == "1" else qs.filter(is_deleted=False)

        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(slug__icontains=q))

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        return qs.order_by("-sort_number", "-id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["show_deleted"] = self.request.GET.get("deleted", "") == "1"
        context["filter_fields"] = [
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال")], self.request.GET.get("is_active", "")),
            build_filter_field("deleted", "سطل بازیافت", [("0", "موارد فعال/موجود"), ("1", "حذف‌شده")], self.request.GET.get("deleted", "")),
        ]
        context["reset_url"] = reverse("admin_panel:post_category_list")
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("post.add_postcategory")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("post.change_postcategory")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("post.delete_postcategory")
        return context


class AdminPostCategoryCreateView(AdminPanelContextMixin, AdminPanelPermissionMixin, CreateView):
    model = PostCategory
    form_class = PostCategoryAdminForm
    template_name = "admin-panel/post-categories/form.html"
    success_url = reverse_lazy("admin_panel:post_category_list")
    required_perms = ("post.add_postcategory",)
    panel_active_nav = "post_categories"
    panel_page_title = "ایجاد دسته‌بندی پست"
    panel_page_subtitle = "افزودن دسته‌بندی جدید برای مقالات و اطلاعیه‌ها"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "دسته‌بندی پست‌ها", "url": reverse("admin_panel:post_category_list")},
            {"label": "ایجاد دسته‌بندی", "url": ""},
        ]

    def form_valid(self, form):
        messages.success(self.request, "دسته‌بندی پست با موفقیت ایجاد شد.")
        return super().form_valid(form)


class AdminPostCategoryUpdateView(AdminPanelContextMixin, AdminPanelPermissionMixin, UpdateView):
    model = PostCategory
    form_class = PostCategoryAdminForm
    template_name = "admin-panel/post-categories/form.html"
    success_url = reverse_lazy("admin_panel:post_category_list")
    required_perms = ("post.change_postcategory",)
    panel_active_nav = "post_categories"
    panel_page_title = "ویرایش دسته‌بندی پست"
    panel_page_subtitle = "به‌روزرسانی مشخصات و وضعیت دسته‌بندی"

    def get_queryset(self):
        return PostCategory.objects.all()

    def get_panel_breadcrumbs(self):
        return [
            {"label": "دسته‌بندی پست‌ها", "url": reverse("admin_panel:post_category_list")},
            {"label": self.object.name, "url": ""},
        ]

    def form_valid(self, form):
        messages.success(self.request, "دسته‌بندی پست با موفقیت ویرایش شد.")
        return super().form_valid(form)


class AdminPostCategoryDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("post.delete_postcategory",)

    def post(self, request, pk):
        obj = get_object_or_404(PostCategory.objects, pk=pk)
        active_posts = obj.posts.filter(is_deleted=False).count()
        if active_posts > 0:
            messages.warning(
                request,
                f"این دسته‌بندی دارای {active_posts} پست فعال/موجود است. دسته‌بندی به‌صورت نرم حذف شد تا یکپارچگی داده‌ها حفظ شود.",
            )
        else:
            messages.success(request, "دسته‌بندی پست با موفقیت حذف شد.")
        soft_delete_instance(obj)
        return redirect("admin_panel:post_category_list")


class AdminPostCategoryRestoreView(AdminPanelPermissionMixin, View):
    required_perms = ("post.change_postcategory",)

    def post(self, request, pk):
        obj = get_object_or_404(PostCategory.objects, pk=pk)
        restore_instance(obj)
        messages.success(request, "دسته‌بندی پست با موفقیت بازیابی شد.")
        return redirect("admin_panel:post_category_list")


class AdminPostListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/posts/list.html"
    context_object_name = "posts"
    paginate_by = 20
    required_perms = ("post.view_post", "post.add_post", "post.change_post", "post.delete_post")
    require_all_perms = False
    panel_active_nav = "posts"
    panel_page_title = "مدیریت پست‌ها"
    panel_page_subtitle = "ایجاد، ویرایش، انتشار و بهینه‌سازی سئوی مقالات و اخبار"

    def get_queryset(self):
        deleted_flag = self.request.GET.get("deleted", "")
        qs = Post.objects.select_related("category", "department").defer("description")
        qs = qs.filter(is_deleted=True) if deleted_flag == "1" else qs.filter(is_deleted=False)

        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(slug__icontains=q) | Q(tag__icontains=q))

        cat_id = safe_int(self.request.GET.get("category"))
        if cat_id:
            qs = qs.filter(category_id=cat_id)

        dept_id = safe_int(self.request.GET.get("department"))
        if dept_id:
            qs = qs.filter(department_id=dept_id)

        published = self.request.GET.get("published", "")
        if published == "1":
            qs = qs.filter(published_at__isnull=False)
        elif published == "0":
            qs = qs.filter(published_at__isnull=True)

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        schema_type = (self.request.GET.get("schema_type") or "").strip()
        if schema_type in dict(Post.SchemaType.choices):
            qs = qs.filter(schema_type=schema_type)

        return qs.order_by("-sort_number", "-id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        categories = list(PostCategory.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        departments = list(Department.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["show_deleted"] = self.request.GET.get("deleted", "") == "1"
        context["filter_fields"] = [
            build_filter_field("category", "دسته‌بندی", [(str(k), v) for k, v in categories], self.request.GET.get("category", "")),
            build_filter_field("department", "معاونت", [(str(k), v) for k, v in departments], self.request.GET.get("department", "")),
            build_filter_field("published", "وضعیت انتشار", [("1", "دارای تاریخ انتشار"), ("0", "پیش‌نویس")], self.request.GET.get("published", "")),
            build_filter_field("schema_type", "نوع اسکیما", list(Post.SchemaType.choices), self.request.GET.get("schema_type", "")),
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال")], self.request.GET.get("is_active", "")),
            build_filter_field("deleted", "سطل بازیافت", [("0", "موارد موجود"), ("1", "حذف‌شده")], self.request.GET.get("deleted", "")),
        ]
        context["reset_url"] = reverse("admin_panel:post_list")
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("post.add_post")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("post.change_post")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("post.delete_post")
        return context


class AdminPostCreateView(AdminPanelContextMixin, AdminPanelPermissionMixin, CreateView):
    model = Post
    form_class = PostAdminForm
    template_name = "admin-panel/posts/form.html"
    success_url = reverse_lazy("admin_panel:post_list")
    required_perms = ("post.add_post",)
    panel_active_nav = "posts"
    panel_page_title = "ایجاد پست جدید"
    panel_page_subtitle = "نگارش مقاله، بارگذاری تصاویر و تنظیم اطلاعات سئو"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت پست‌ها", "url": reverse("admin_panel:post_list")},
            {"label": "ایجاد پست", "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["media"] = context["form"].media + _ckeditor_media()
        return context

    def form_valid(self, form):
        messages.success(self.request, "پست جدید با موفقیت ثبت شد.")
        return super().form_valid(form)


class AdminPostUpdateView(AdminPanelContextMixin, AdminPanelPermissionMixin, UpdateView):
    model = Post
    form_class = PostAdminForm
    template_name = "admin-panel/posts/form.html"
    success_url = reverse_lazy("admin_panel:post_list")
    required_perms = ("post.change_post",)
    panel_active_nav = "posts"
    panel_page_title = "ویرایش پست"
    panel_page_subtitle = "به‌روزرسانی محتوا، تصاویر، فایل ضمیمه و تنظیمات سئو"

    def get_queryset(self):
        return Post.objects.select_related("category", "department")

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت پست‌ها", "url": reverse("admin_panel:post_list")},
            {"label": self.object.name, "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["media"] = context["form"].media + _ckeditor_media()
        return context

    def form_valid(self, form):
        messages.success(self.request, "تغییرات پست با موفقیت ذخیره شد.")
        return super().form_valid(form)


class AdminPostDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("post.delete_post",)

    def post(self, request, pk):
        obj = get_object_or_404(Post.objects, pk=pk)
        soft_delete_instance(obj)
        messages.success(request, "پست با موفقیت به سطل بازیافت منتقل شد.")
        return redirect("admin_panel:post_list")


class AdminPostRestoreView(AdminPanelPermissionMixin, View):
    required_perms = ("post.change_post",)

    def post(self, request, pk):
        obj = get_object_or_404(Post.objects, pk=pk)
        restore_instance(obj)
        messages.success(request, "پست با موفقیت بازیابی شد.")
        return redirect("admin_panel:post_list")
