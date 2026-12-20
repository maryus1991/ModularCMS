
from django.db import models
from django.core.validators import FileExtensionValidator, MinValueValidator
from django_resized import ResizedImageField
from django_ckeditor_5.fields import CKEditor5Field

from common.models import BaseModel
from common.path import UploadPath
from common.validators import validate_image_size
from department.models import Department


class PostCategory(BaseModel):
    name = models.CharField(
        "نام دسته‌بندی",
        max_length=100,
    )

    slug = models.SlugField(
        "نامک",
        max_length=100,
        unique=True,
    )

    def __str__(self):
        return f"{self.name} - {self.slug}"

    class Meta:
        verbose_name = "دسته‌بندی مقاله"
        verbose_name_plural = "دسته‌بندی‌های مقالات"


class Post(BaseModel):
    name = models.CharField(
        "عنوان مقاله",
        max_length=200,
    )

    tag = models.CharField(
        "برچسب مقاله",
        max_length=200,
        blank=True,
    )

    slug = models.SlugField(
        "نامک (Slug)",
        max_length=200,
        unique=True,
    )

    category = models.ForeignKey(
        PostCategory,
        on_delete=models.PROTECT,
        related_name="posts",
        verbose_name="دسته‌بندی",
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posts",
        verbose_name="معاونت مرتبط",
    )

    short_description = models.CharField(
        "توضیحات کوتاه",
        max_length=500,
    )

    description = CKEditor5Field(
        "محتوای مقاله",
    )

    reading_time = models.PositiveSmallIntegerField(
        "زمان مطالعه (دقیقه)",
        default=0,
    )

    published_at = models.DateTimeField(
        "تاریخ انتشار",
        null=True,
        blank=True,
    )
    seo_title = models.CharField(
        "عنوان سئو (Meta Title)",
        max_length=70,
        blank=True,
        help_text="عنوان اختصاصی صفحه برای موتورهای جستجو. پیشنهاد: حدود ۵۰ تا ۶۰ کاراکتر.",
    )

    seo_description = models.CharField(
        "توضیحات سئو (Meta Description)",
        max_length=320,
        blank=True,
        help_text="توضیحات اختصاصی صفحه. پیشنهاد: حدود ۱۵۰ تا ۱۶۰ کاراکتر.",
    )

    focus_keyword = models.CharField(
        "کلمه کلیدی کانونی",
        max_length=150,
        blank=True,
        help_text="برای مدیریت و بررسی محتوای مقاله؛ مستقیماً عامل رتبه‌بندی گوگل نیست.",
    )


    class SchemaType(models.TextChoices):
        ARTICLE = "Article", "مقاله"
        BLOG_POSTING = "BlogPosting", "پست وبلاگ"
        NEWS_ARTICLE = "NewsArticle", "مقاله خبری"

    schema_type = models.CharField(
        "نوع داده ساختاریافته",
        max_length=30,
        choices=SchemaType.choices,
        default=SchemaType.BLOG_POSTING,
    )

    link = models.URLField(
        "آدرس لینک مرتبط",
        max_length=500,
        null=True,
        blank=True,
    )

    link_name = models.CharField(
        "عنوان لینک مرتبط",
        max_length=250,
        null=True,
        blank=True,
    )

    link_description = models.CharField(
        "توضیحات لینک مرتبط",
        max_length=500,
        null=True,
        blank=True,
    )

    logo = ResizedImageField(
        "لوگوی مقاله",
        upload_to=UploadPath("posts/logo"),
        validators=[
            FileExtensionValidator(
                allowed_extensions=["png", "jpg", "jpeg"]
            ),
            validate_image_size,
        ],
    )

    logo_alt = models.CharField(
        "متن جایگزین لوگو (Alt)",
        max_length=250,
        blank=True,
        help_text="توصیف دقیق و قابل فهم از لوگو.",
    )

    image = ResizedImageField(
        "تصویر اصلی مقاله",
        upload_to=UploadPath("posts/images"),
        validators=[
            FileExtensionValidator(
                allowed_extensions=["png", "jpg", "jpeg"]
            ),
            validate_image_size,
        ],
    )

    image_alt = models.CharField(
        "متن جایگزین تصویر اصلی (Alt)",
        max_length=250,
        blank=True,
        help_text="توصیف محتوای تصویر برای موتورهای جستجو و کاربران نابینا.",
    )


    file = models.FileField(
        "فایل ضمیمه",
        upload_to=UploadPath("posts/files"),
        blank=True,
    )


    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "مقاله"
        verbose_name_plural = "مقالات"
        ordering = ("-sort_number", "-id", "-created_at")
        indexes = [
            models.Index(
                fields=["is_active", "published_at"],
                name="post_active_pub_idx",
            ),
            models.Index(
                fields=["category", "is_active"],
                name="post_category_active_idx",
            ),
        ]
