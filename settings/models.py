from django.db import models
from django.core.validators import FileExtensionValidator
from django_resized import ResizedImageField
from django_ckeditor_5.fields import CKEditor5Field

from common.models import BaseModel
from common.path import UploadPath
from common.validators import validate_image_size


class Site(BaseModel):
    name = models.CharField(
        "عنوان ",
        max_length=200,
    )

    tag = models.CharField(
        "برچسب ",
        max_length=200,
        blank=True,
    )
    short_description = models.CharField(
        "توضیحات کوتاه",
        max_length=500,
    )

    description = CKEditor5Field(
        "محتوای ",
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
        "لوگوی ",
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

class SiteSocialMedia(BaseModel):

    social_media_links_head_name = models.CharField("هدر لینک ها",default="درگاه‌های رسمی ارتباطی" , max_length=100)


    social_media_url_1 = models.CharField("لینک برنامه اول", max_length=500)
    social_media_svg_1 = models.TextField("svg لوگو برنامه اول در ابعد۳۲ در ۳۲")
    social_media_title_1 = models.CharField("نام لینک برنامه اول", max_length=500)

    social_media_url_2= models.CharField("لینک برنامه دوم", max_length=500)
    social_media_svg_2= models.TextField("svg لوگو برنامه دوم در ابعد۳۲ در ۳۲")
    social_media_title_2= models.CharField("نام لینک برنامه دوم", max_length=500)

    social_media_url_3 = models.CharField("لینک برنامه سوم", max_length=500)
    social_media_svg_3 = models.TextField("svg لوگو برنامه سوم در ابعد۳۲ در ۳۲")
    social_media_title_3 = models.CharField("نام لینک برنامه سوم", max_length=500)

    def __str__(self): return str(self.id)

    class Meta:
        verbose_name = "تنظیمات لینک های فضای مجازی"
        verbose_name_plural = "تنظیمات لینک های فضای مجازی"



class SiteHeader(BaseModel):
    site = models.ForeignKey("Site", on_delete=models.CASCADE, related_name="header", verbose_name="تنظیمات")
    social_media_links = models.ForeignKey("SiteSocialMedia", on_delete=models.CASCADE, related_name="header", verbose_name="تنظیمات لینک های فضای مجازی")

    link_1_url = models.CharField("لینک اول", max_length=500)
    link_1_name = models.CharField("نام لینک اول", max_length=50)

    link_2_url = models.CharField("لینک دوم", max_length=500)
    link_2_name = models.CharField("نام لینک دوم", max_length=50)

    link_3_url = models.CharField("لینک سوم", max_length=500)
    link_3_name = models.CharField("نام لینک سوم", max_length=50)

    link_4_url = models.CharField("لینک چهارم", max_length=500)
    link_4_name = models.CharField("نام لینک چهارم", max_length=50)

    link_5_url = models.CharField("لینک پنجم", max_length=500)
    link_5_name = models.CharField("نام لینک پنجم", max_length=50)

    link_login_url = models.CharField("لینک سمت چپی", max_length=500)
    link_login_name = models.CharField("نام لینک سمت چپی", max_length=50)

    def __str__(self):
        return str(self.id)

    class Meta:
        verbose_name = "تنظیمات هدر"
        verbose_name_plural = "تنظیمات هدر"


class SiteFooter(BaseModel):
    site = models.ForeignKey("Site", on_delete=models.CASCADE, related_name="footer", verbose_name="تنظیمات")
    social_media_links = models.ForeignKey("SiteSocialMedia", on_delete=models.CASCADE, related_name="footer", verbose_name="تنظیمات لینک های فضای مجازی")

    right_links_head_name = models.CharField("هدر لینک های سمت راست",default="دسترسی سریع" , max_length=100)
    right_link_1_url = models.CharField("لینک سمت راست اول", max_length=500)
    right_link_1_name = models.CharField("نام لینک سمت راست اول", max_length=50)
    right_link_2_url = models.CharField("لینک سمت راست دوم", max_length=500)
    right_link_2_name = models.CharField("نام لینک سمت راست دوم", max_length=50)
    right_link_3_url = models.CharField("لینک سمت راست سوم", max_length=500)
    right_link_3_name = models.CharField("نام لینک سمت راست سوم", max_length=50)
    right_link_4_url = models.CharField("لینک سمت راست چهارم", max_length=500)
    right_link_4_name = models.CharField("نام لینک سمت راست چهارم", max_length=50)
    right_link_5_url = models.CharField("لینک سمت راست پنجم", max_length=500)
    right_link_5_name = models.CharField("نام لینک سمت راست پنجم", max_length=50)
    right_link_6_url = models.CharField("لینک سمت راست شیشم", max_length=500)
    right_link_6_name = models.CharField("نام لینک سمت راست شیشم", max_length=50)

    middle_links_head_name = models.CharField("هدر لینک های میانی",default="معاونت‌های شش‌گانه" , max_length=100)
    middle_link_1_url = models.CharField("لینک میانی اول", max_length=500)
    middle_link_1_name = models.CharField("نام لینک میانی اول", max_length=50)
    middle_link_2_url = models.CharField("لینک میانی دوم", max_length=500)
    middle_link_2_name = models.CharField("نام لینک میانی دوم", max_length=50)
    middle_link_3_url = models.CharField("لینک میانی سوم", max_length=500)
    middle_link_3_name = models.CharField("نام لینک میانی سوم", max_length=50)
    middle_link_4_url = models.CharField("لینک میانی چهارم", max_length=500)
    middle_link_4_name = models.CharField("نام لینک میانی چهارم", max_length=50)
    middle_link_5_url = models.CharField("لینک میانی پنجم", max_length=500)
    middle_link_5_name = models.CharField("نام لینک میانی پنجم", max_length=50)
    middle_link_6_url = models.CharField("لینک میانی شیشم", max_length=500)
    middle_link_6_name = models.CharField("نام لینک میانی شیشم", max_length=50)

    left_links_head_name = models.CharField("هدر لینک های سمت چپ",default="سامانه فرم‌ها و ثبت‌نام" , max_length=100)
    left_link_1_url = models.CharField("لینک سمت چپ اول", max_length=500)
    left_link_1_name = models.CharField("نام لینک سمت چپ اول", max_length=50)
    left_link_2_url = models.CharField("لینک سمت چپ دوم", max_length=500)
    left_link_2_name = models.CharField("نام لینک سمت چپ دوم", max_length=50)
    left_link_3_url = models.CharField("لینک سمت چپ سوم", max_length=500)
    left_link_3_name = models.CharField("نام لینک سمت چپ سوم", max_length=50)
    left_link_4_url = models.CharField("لینک سمت چپ چهارم", max_length=500)
    left_link_4_name = models.CharField("نام لینک سمت چپ چهارم", max_length=50)

    bottom_right_message = models.CharField("پیام پایین صفحه سمت راست", max_length=250)

    bottom_middle_developer_message = models.CharField("پیام توسعه دهنده", max_length=250, editable=False, default='طراحی و توسعه وب‌سایت توسط مصطفی ابراهیم‌زاده ')
    bottom_middle_developer_message_link = models.CharField("لینک توسعه دهنده", max_length=250, editable=False, default='mebram.ir')


    bottom_left_message = models.CharField("پیام پایین صفحه سمت چپ", max_length=250)


    def __str__(self):
        return str(self.id)

    class Meta:
        verbose_name =  "تنظیمات فوتر"
        verbose_name_plural = "تنظیمات فوتر"


class SiteMainPage(BaseModel): pass

class SitePostPages(BaseModel): pass

class SiteDepartmentPages(BaseModel): pass

class SiteFormsPages(BaseModel): pass

class SiteEventPages(BaseModel): pass



