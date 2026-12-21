from tokenize import group

from django.db import models
from common.models import BaseModel
from common.path import UploadPath
from django_resized import ResizedImageField
from django_ckeditor_5.fields import CKEditor5Field
from django.core.validators import FileExtensionValidator
from common.validators import validate_image_size

class Department(BaseModel):
    name = models.CharField("نام", max_length=100)
    logo = ResizedImageField(
        verbose_name="لوگو ( نسبت عکس باید ۱۶ به ۹ باشد و حد اکثر سایز ۵۰ کیلوبایت میباشد)",
        upload_to=UploadPath("logo/departments"),
        validators=[
            FileExtensionValidator(allowed_extensions=["png", "jpg", "jpeg", "webp"]),
            validate_image_size
        ],
    )
    show_in_main_page = models.BooleanField("نمایش در صفحه اصلی", default=False)
    short_description = models.CharField("توضیحات کوتاه", max_length=250)
    description = CKEditor5Field("معرفی نامه")
    parent = models.ForeignKey("self", null=True, blank=True, related_name="children", verbose_name="والد",  on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.id} - {self.name} - {self.parent.name if self.parent else ''}"

    class Meta:
        db_table = "department"
        verbose_name = "معاونت"
        verbose_name_plural = "معاونت ها"

class DepartmentSpecializedWorkingGroup(BaseModel):
    name = models.CharField("نام", max_length=255)
    short_description = models.CharField("توضیحات کارگروه", max_length=500)
    department = models.ForeignKey(Department, related_name="specialized_working_group" ,on_delete=models.CASCADE, verbose_name="معاونت")

    def __str__(self):
        return f"{self.id} - {self.name} - {self.department.name}"

    class Meta:
        verbose_name = "کارگروه تخصصی"
        verbose_name_plural = "کارگروه‌های تخصصی"

class DepartmentCoreObjective(BaseModel):
    title = models.CharField(max_length=255, verbose_name="عنوان")
    description = models.CharField(blank=True, verbose_name="توضیحات", max_length=500)
    department = models.ForeignKey(Department, related_name="core_objective", on_delete=models.CASCADE, verbose_name="معاونت")

    class Meta:
        verbose_name = "هدف و اولویت محوری"
        verbose_name_plural = "اهداف و اولویت‌های محوری"


    def __str__(self):
        return self.title