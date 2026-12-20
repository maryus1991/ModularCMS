from django.db import models
from common.models import BaseModel
from django_ckeditor_5.fields import CKEditor5Field

from common.path import UploadPath
from department.models import Department
from event.models import Event


class FormCategory(BaseModel):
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
        verbose_name = "دسته‌بندی فرم"
        verbose_name_plural = "دسته‌بندی‌ فرم ها"

class Form(BaseModel):
    name = models.CharField(
        "عنوان فرم",
        max_length=200,
    )

    slug = models.SlugField(
        "نامک (Slug)",
        max_length=200,
        unique=True,
    )
    tag = models.SlugField(
        "تگ",
        max_length=200,

    )

    category = models.ForeignKey(
        FormCategory,
        on_delete=models.PROTECT,
        related_name="forms",
        verbose_name="دسته‌بندی",
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="forms",
        verbose_name="معاونت مرتبط",
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="forms",
        verbose_name="رویداد",
    )

    short_description = models.CharField(
        "توضیحات کوتاه",
        max_length=500,
    )

    description = CKEditor5Field(
        "توضیحات",
    )

    complication_time = models.PositiveSmallIntegerField(
        "زمان تکمیل فرم (دقیقه)",
        default=0,
    )

    published_at = models.DateTimeField(
        "تاریخ شروع",
        null=True,
        blank=True,
    )
    finished_at = models.DateTimeField(
        "تاریخ پایان",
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

    def __str__(self):
        return f"{self.name} - {self.published_at} - {self.finished_at} "

    class Meta:
        verbose_name = " فرم"
        verbose_name_plural = " فرم ها"


class FormField(BaseModel):
    FIELD_TYPES = [
        ("text", "متن کوتاه"),
        ("textarea", "متن بلند"),
        ("number", "عدد"),
        ("email", "ایمیل"),
        ("ID", "کد ملی یا کد دانشجویی یا غیره"),
        ("date", "تاریخ"),
        ("select", "انتخابی"),
        ("checkbox", "چند انتخابی"),
        ("file", "فایل"),
    ]

    field_type = models.CharField(max_length=30, choices=FIELD_TYPES , verbose_name="نوع فیلد")
    form = models.ForeignKey(Form, on_delete=models.CASCADE, related_name="fields", verbose_name="فرم")
    name = models.CharField(max_length=255, verbose_name="عنوان")
    description = CKEditor5Field(verbose_name="توضیحات")
    required = models.BooleanField(default=False, verbose_name="اجباری")
    file = models.FileField(
        upload_to=UploadPath("form/fields/"),
        verbose_name="ضمیمه",
        blank=True,
    )

    def __str__(self):
        return f"{self.id} - {self.name} - {self.form.name} - {self.field_type}  "

    class Meta:
        verbose_name = " فیلد"
        verbose_name_plural = " فیلد ها"
        ordering = ("sort_number", "id")

class FormFieldOptions(BaseModel):
    name = models.CharField(max_length=255 , verbose_name="نام")
    field = models.ForeignKey(FormField, on_delete=models.CASCADE, related_name="options", verbose_name="فیلد")

    def __str__(self):
        return f"{self.id} - {self.name} - {self.field.name} "

    class Meta:
        verbose_name = "گزینه"
        verbose_name_plural = " گزینه ها"

class FormAnswer(BaseModel):
    field = models.ForeignKey(
        FormField,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="فیلد",
    )

    json = models.JSONField(
        verbose_name="پاسخ JSON",
        default=dict,
        blank=True,
    )

    description = models.TextField(
        verbose_name="توضیحات",
        blank=True,
    )

    file = models.FileField(
        upload_to=UploadPath("form/answers/"),
        verbose_name="ضمیمه",
        blank=True,
    )

    def __str__(self):
        return f"{self.id} - {self.field.name}"

    class Meta:
        verbose_name = "پاسخ"
        verbose_name_plural = "پاسخ‌ها"