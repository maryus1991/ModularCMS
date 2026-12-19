from django.db import models

class BaseModel(models.Model):
    updated_at = models.DateTimeField("اخرین تاریخ بروزرسانی", auto_now=True)
    created_at = models.DateTimeField("تاریخ ساخت", auto_now_add=True)
    is_deleted = models.BooleanField("حذف نرم", default=False)
    is_active = models.BooleanField("فعال / غیر فعال", default=True)
    sort_number = models.SmallIntegerField("ترتیب  ", default=0)


    class Meta:
        abstract = True
        ordering = ("-sort_number", '-id', "-created_at")
