from django.db import models
from common.models import BaseModel
from common.path import UploadPath
from django_resized import ResizedImageField
from django_ckeditor_5.fields import CKEditor5Field

class Department(BaseModel):
    name = models.CharField("", max_length=100)
    logo = ResizedImageField(
        verbose_name="لوگو ( نسبت عکس باید ۱۶ به ۹ باشد )",
        upload_to=UploadPath("logo/departments"),
    )
    short_description = models.CharField("توضیحات کوناه", max_length=250)
    description = CKEditor5Field("معرفی نامه")
    parent = models.ForeignKey("self", null=True, blank=True, related_name="children", verbose_name="والد",  on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.id} - {self.name} - {self.parent.name if self.parent else ''}"

    class Meta:
        db_table = "department"
        verbose_name = "معاونت"
        verbose_name_plural = "معاونت ها"