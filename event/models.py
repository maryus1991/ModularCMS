from django.db import models
from common.models import BaseModel
from common.path import UploadPath
from django_ckeditor_5.fields import CKEditor5Field
from django_resized import ResizedImageField
from department.models import Department

from django.core.validators import FileExtensionValidator
from common.validators import validate_image_size

# from django.db.models import (
#     OuterRef,
# )
# from django.db.models.functions import JSONObject
# from django.contrib.postgres.expressions import ArraySubquery

class Event(BaseModel):
    name = models.CharField(max_length=200, verbose_name="نام")
    short_description = models.CharField(max_length=200, verbose_name="توضیحات کوتاه")
    description = CKEditor5Field( verbose_name="توضیحات")
    location = models.CharField(max_length=200, verbose_name="محل برگذاری")
    start_date = models.CharField(max_length=200, verbose_name="زمان شروع")
    presenter = models.CharField(max_length=200, verbose_name="برگذار کننده")
    logo = ResizedImageField(
        upload_to=UploadPath('events/logo'),
        verbose_name="لوگو",
        validators=[
            FileExtensionValidator(allowed_extensions=["png", "jpg", "jpeg", "webp"]),
            validate_image_size
        ],
    )
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='events', null=True, blank=True, verbose_name="معاونت (می تواند خالی باشد)")

    # @classmethod
    # def get_full_event(cls, event_id):
    #     comments = EventComment.objects.filter(
    #         event_id=OuterRef('pk')
    #     ).order_by()
    #
    #     gallery = EventGallery.objects.filter(
    #         event_id=OuterRef('pk')
    #     ).order_by()
    #
    #     notifications = EventNotification.objects.filter(
    #         event_id=OuterRef('pk')
    #     ).order_by()
    #
    #     return cls.objects.filter(
    #         pk=event_id
    #     ).annotate(
    #         comments_data=ArraySubquery(
    #             comments.values(
    #                 data=JSONObject(
    #                     id='id',
    #                     name='name',
    #                     text='text',
    #                     person='person',
    #                     person_title='person_title',
    #                 )
    #             )
    #         ),
    #         gallery_data=ArraySubquery(
    #             gallery.values(
    #                 data=JSONObject(
    #                     id='id',
    #                     image='image',
    #                 )
    #             )
    #         ),
    #         notifications_data=ArraySubquery(
    #             notifications.values(
    #                 data=JSONObject(
    #                     id='id',
    #                     name='name',
    #                     text='text',
    #                     importance='importance',
    #                 )
    #             )
    #         ),
    #     ).first()

    def __str__(self):
        return f"{self.id} - {self.name} "

    class Meta:
        verbose_name_plural = "رویداد ها"
        verbose_name = "رویداد"


class EventComment(BaseModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='comments', verbose_name="رویداد")
    name = models.CharField("عنوان", max_length=200)
    text = models.CharField("توضیحات", max_length=500)

    person = models.CharField(max_length=200, verbose_name="نویسنده")
    person_title = models.CharField(max_length=300, verbose_name="لقب نویسنده")

    class Meta:
        verbose_name_plural = "نظرات"
        verbose_name = "نظر"

    def __str__(self):
        return f"{self.id} - {self.event.name} - {self.person} - {self.name} - {self.text}"

class EventGallery(BaseModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='gallery', verbose_name="رویداد")
    image = ResizedImageField(
        upload_to=UploadPath('event/logo'),
        verbose_name="عکس",
        validators=[
            FileExtensionValidator(allowed_extensions=["png", "jpg", "jpeg", "webp"]),
            validate_image_size
        ],
    )

    class Meta:
        verbose_name_plural = "گالری"
        verbose_name = "عکس"

    def __str__(self):
        return f"{self.id} - {self.event.name} "

class EventNotification(BaseModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='notifications', verbose_name="رویداد")
    name = models.CharField("نام", max_length=300)
    text = CKEditor5Field(verbose_name="توضیحات")
    importance = models.BooleanField(default=False, verbose_name="")

    class Meta:
        verbose_name_plural = "اطلاعیه ها"
        verbose_name = "اطلاعیه"

    def __str__(self): return f"{self.id} - {self.event.name} - {self.name}"

class EventGoals(BaseModel):
    name = models.CharField("نام", max_length=255)
    short_description = models.CharField("توضیحات", max_length=500)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, verbose_name="هدف", related_name="goals")

    def __str__(self):
        return f"{self.id} - {self.name} - {self.department.name}"

    class Meta:
        verbose_name = "هدف"
        verbose_name_plural = "اهداف"

class EventModules(BaseModel):
    title = models.CharField(max_length=255, verbose_name="عنوان")
    description = models.CharField(blank=True, verbose_name="توضیحات", max_length=500)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, verbose_name="ماژول", related_name="modules")

    class Meta:
        verbose_name = "ماژول"
        verbose_name_plural = "ماژول ها"


    def __str__(self):
        return self.title