from django.db import models
from django.core.validators import FileExtensionValidator
from django_resized import ResizedImageField
from django_ckeditor_5.fields import CKEditor5Field

from common.models import BaseModel
from common.path import UploadPath
from common.validators import validate_image_size


class Site(BaseModel):
    name = models.CharField(
        "عنوان مقاله",
        max_length=200,
    )

    tag = models.CharField(
        "برچسب مقاله",
        max_length=200,
        blank=True,
    )
    short_description = models.CharField(
        "توضیحات کوتاه",
        max_length=500,
    )

    description = CKEditor5Field(
        "محتوای مقاله",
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
    logo = ResizedImageField(
        "لوگوی مقاله",
        upload_to=UploadPath("posts/logo"),
        validators=[
            FileExtensionValidator(
                allowed_extensions=["png", "jpg", "jpeg", "webp"]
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

    def __str__(self): return self.name

    class Meta:
        verbose_name = "تنظیمات"
        verbose_name_plural = "تنظیمات"