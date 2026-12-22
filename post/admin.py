
from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from jalali_suite.admin import JalaliDateFieldListFilter

from common.admin import BaseModelAdmin, DepartmentRelatedFieldListFilter

from .models import Post, PostCategory


# =========================================================
# Post Category Admin
# =========================================================

@admin.register(PostCategory)
class PostCategoryAdmin(BaseModelAdmin):
    list_display = (
        'id',
        'name',
        'slug',
        'posts_count',
        'is_active',
        'is_deleted',
        'sort_number',
        'created_at',
    )

    list_display_links = ('id', 'name')

    list_filter = (
        'is_active',
        'is_deleted',
        ('created_at', JalaliDateFieldListFilter),
    )

    search_fields = (
        'name',
        'slug',
    )

    list_editable = (
        'is_active',
        'sort_number',
    )

    prepopulated_fields = {
        'slug': ('name',),
    }

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
        'posts_count',
    )

    fieldsets = (
        ('اطلاعات دسته‌بندی', {
            'fields': (
                'name',
                'slug',
            )
        }),

        ('تنظیمات', {
            'fields': (
                'is_active',
                'is_deleted',
                'sort_number',
            )
        }),

        ('اطلاعات سیستمی', {
            'classes': ('collapse',),
            'fields': (
                'id',
                'created_at',
                'updated_at',
                'posts_count',
            )
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _posts_count=Count('posts', distinct=True)
        )

    @admin.display(description='تعداد مقالات', ordering='_posts_count')
    def posts_count(self, obj):
        return obj._posts_count


# =========================================================
# Post Admin
# =========================================================

@admin.register(Post)
class PostAdmin(BaseModelAdmin):

    list_display = (
        'id',
        'name',
        'category',
        'department',
        'reading_time',
        'published_at',
        'seo_status',
        'image_preview',
        'is_active',
        'is_deleted',
        'sort_number',
    )

    list_display_links = (
        'id',
        'name',
    )

    list_filter = (
        'category',
        ('department', DepartmentRelatedFieldListFilter),
        'schema_type',
        'is_active',
        'is_deleted',
        ('published_at', JalaliDateFieldListFilter),
        ('created_at', JalaliDateFieldListFilter),
    )

    search_fields = (
        'name',
        'tag',
        'slug',
        'short_description',
        'description',
        'seo_title',
        'seo_description',
        'focus_keyword',
        'category__name',
        'department__name',
    )

    list_editable = (
        'is_active',
        'sort_number',
    )

    autocomplete_fields = (
        'category',
        'department',
    )

    prepopulated_fields = {
        'slug': ('name',),
    }

    list_per_page = 25
    save_on_top = True

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
        'logo_preview',
        'image_preview',
        'seo_preview',
        'file_preview',
    )

    fieldsets = (

        # -------------------------------------------------
        # Basic Information
        # -------------------------------------------------

        ('اطلاعات اصلی مقاله', {
            'fields': (
                'name',
                'tag',
                'slug',
                'category',
                'department',
                'reading_time',
                'published_at',
            )
        }),

        # -------------------------------------------------
        # Content
        # -------------------------------------------------

        ('محتوای مقاله', {
            'fields': (
                'short_description',
                'description',
            )
        }),

        # -------------------------------------------------
        # SEO
        # -------------------------------------------------

        ('بهینه‌سازی موتورهای جستجو (SEO)', {
            'fields': (
                'seo_title',
                'seo_description',
                'focus_keyword',
                'seo_preview',
                'schema_type',
            ),
            'description': (
                'اطلاعات مربوط به نمایش مقاله در موتورهای جستجو '
                'و داده‌های ساختاریافته.'
            ),
        }),

        # -------------------------------------------------
        # Images
        # -------------------------------------------------

        ('تصاویر مقاله', {
            'fields': (
                'logo',
                'logo_alt',
                'logo_preview',
                'image',
                'image_alt',
                'image_preview',
            )
        }),

        # -------------------------------------------------
        # External Link
        # -------------------------------------------------

        ('لینک مرتبط', {
            'classes': ('collapse',),
            'fields': (
                'link',
                'link_name',
                'link_description',
            )
        }),

        # -------------------------------------------------
        # Attachment
        # -------------------------------------------------

        ('فایل ضمیمه', {
            'classes': ('collapse',),
            'fields': (
                'file',
                'file_preview',
            )
        }),

        # -------------------------------------------------
        # Settings
        # -------------------------------------------------

        ('تنظیمات انتشار', {
            'fields': (
                'is_active',
                'is_deleted',
                'sort_number',
            )
        }),

        # -------------------------------------------------
        # System Information
        # -------------------------------------------------

        ('اطلاعات سیستمی', {
            'classes': ('collapse',),
            'fields': (
                'id',
                'created_at',
                'updated_at',
            )
        }),
    )

    # =====================================================
    # Image Previews
    # =====================================================

    @admin.display(description='پیش‌نمایش لوگو')
    def logo_preview(self, obj):
        if obj and obj.logo:
            return format_html(
                '<img src="{}" width="120" height="80" '
                'style="object-fit:contain;border-radius:8px;" />',
                obj.logo.url,
            )
        return '-'

    @admin.display(description='پیش‌نمایش تصویر اصلی')
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" width="180" height="110" '
                'style="object-fit:cover;border-radius:8px;" />',
                obj.image.url,
            )
        return '-'

    # =====================================================
    # File Preview
    # =====================================================

    @admin.display(description='فایل ضمیمه')
    def file_preview(self, obj):
        if obj and obj.file:
            return format_html(
                '<a href="{}" target="_blank" '
                'rel="noopener noreferrer">مشاهده / دانلود فایل</a>',
                obj.file.url,
            )
        return '-'

    # =====================================================
    # SEO Preview
    # =====================================================

    @admin.display(description='پیش‌نمایش نتیجه جستجو')
    def seo_preview(self, obj):
        if not obj:
            return '-'

        title = obj.seo_title or obj.name
        description = obj.seo_description or obj.short_description

        return format_html(
            '''
            <div style="
                max-width: 600px;
                padding: 15px;
                border: 1px solid #444;
                border-radius: 10px;
                direction: rtl;
                text-align: right;
            ">
                <div style="font-size: 13px;color: #888;">
                    پیش‌نمایش نتیجه جستجو
                </div>
                <div style="
                    color: #8ab4f8;
                    font-size: 18px;
                    margin: 8px 0;
                ">{}</div>
                <div style="
                    color: #aaa;
                    font-size: 13px;
                    line-height: 1.8;
                ">{}</div>
            </div>
            ''',
            title,
            description,
        )

    # =====================================================
    # SEO Status
    # =====================================================

    @admin.display(description='وضعیت سئو')
    def seo_status(self, obj):
        if obj.seo_title and obj.seo_description:
            return format_html(
                '<span style="color:#16a34a;font-weight:bold;">'
                '{}</span>',
                "کامل"
            )

        return format_html(
            '<span style="color:#dc2626;font-weight:bold;">'
            '{}</span>',
            "نیازمند تکمیل"
        )

    # =====================================================
    # Query Optimization
    # =====================================================

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'category',
            'department',
            'department__parent',
        )
