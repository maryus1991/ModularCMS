from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q
from django_ckeditor_5.fields import CKEditor5Field
from django_resized import ResizedImageField

from common.models import BaseModel
from common.path import UploadPath
from common.validators import validate_image_size

from .defaults import (
    DEPARTMENT_PAGES_DEFAULTS,
    EVENT_PAGES_DEFAULTS,
    FOOTER_DEFAULTS,
    FORMS_PAGES_DEFAULTS,
    HEADER_DEFAULTS,
    MAIN_PAGE_DEFAULTS,
    POST_PAGES_DEFAULTS,
    SITE_DEFAULTS,
    SOCIAL_MEDIA_DEFAULTS,
)
from .validators import validate_safe_link_url, validate_safe_svg

_IMAGE_VALIDATORS = [
    FileExtensionValidator(allowed_extensions=["png", "jpg", "jpeg", "webp"]),
    validate_image_size,
]


class SingletonSettingsMixin(models.Model):
    """Enforce a single active settings record per model without blocking legacy rows."""

    singleton_key = models.PositiveSmallIntegerField(
        "کلید یکتای تنظیمات",
        default=1,
        null=True,
        blank=True,
        editable=False,
        help_text="برای تضمین وجود فقط یک رکورد تنظیمات فعال در دیتابیس.",
    )

    class Meta:
        abstract = True


class Site(SingletonSettingsMixin, BaseModel):
    name = models.CharField(
        "عنوان ",
        max_length=200,
        default=SITE_DEFAULTS["name"],
    )
    brand_title = models.CharField(
        "عنوان کوتاه برند",
        max_length=120,
        default=SITE_DEFAULTS["brand_title"],
        help_text="در هدر و فوتر کنار لوگو نمایش داده می‌شود.",
    )
    brand_subtitle = models.CharField(
        "زیرعنوان برند",
        max_length=200,
        default=SITE_DEFAULTS["brand_subtitle"],
        help_text="متن توضیحی زیر عنوان برند در هدر و فوتر.",
    )
    tag = models.CharField(
        "برچسب ",
        max_length=200,
        blank=True,
        default=SITE_DEFAULTS["tag"],
    )
    short_description = models.CharField(
        "توضیحات کوتاه",
        max_length=500,
        default=SITE_DEFAULTS["short_description"],
    )
    description = CKEditor5Field(
        "محتوای ",
        default=SITE_DEFAULTS["description"],
    )
    seo_title = models.CharField(
        "عنوان سئو (Meta Title)",
        max_length=70,
        blank=True,
        default=SITE_DEFAULTS["seo_title"],
        help_text="عنوان اختصاصی صفحه برای موتورهای جستجو. پیشنهاد: حدود ۵۰ تا ۶۰ کاراکتر.",
    )
    seo_description = models.CharField(
        "توضیحات سئو (Meta Description)",
        max_length=320,
        blank=True,
        default=SITE_DEFAULTS["seo_description"],
        help_text="توضیحات اختصاصی صفحه. پیشنهاد: حدود ۱۵۰ تا ۱۶۰ کاراکتر.",
    )
    logo = ResizedImageField(
        "لوگوی ",
        upload_to=UploadPath("posts/logo"),
        blank=True,
        null=True,
        default="images/basij-logo.webp",
        validators=_IMAGE_VALIDATORS,
        help_text="در صورت آپلود نکردن تصویر، لوگوی پیش‌فرض مسیر static استفاده می‌شود.",
    )
    logo_static_path = models.CharField(
        "مسیر استاتیک لوگوی پیش‌فرض",
        max_length=255,
        default=SITE_DEFAULTS["logo_static_path"],
        help_text="مسیر نسبی فایل در پوشه static (فقط زمانی که لوگویی آپلود نشده است).",
    )
    logo_alt = models.CharField(
        "متن جایگزین لوگو (Alt)",
        max_length=250,
        blank=True,
        default=SITE_DEFAULTS["logo_alt"],
        help_text="توصیف دقیق و قابل فهم از لوگو.",
    )
    footer_logo_alt = models.CharField(
        "متن جایگزین لوگوی فوتر (Alt)",
        max_length=250,
        blank=True,
        default=SITE_DEFAULTS["footer_logo_alt"],
    )
    favicon = ResizedImageField(
        "فاوآیکون اختصاصی",
        upload_to=UploadPath("settings/favicon"),
        blank=True,
        null=True,
        default="images/basij-logo.webp",
        validators=_IMAGE_VALIDATORS,
        help_text="در صورت خالی بودن از لوگوی استاتیک پیش‌فرض استفاده می‌شود.",
    )
    favicon_static_path = models.CharField(
        "مسیر استاتیک فاوآیکون پیش‌فرض",
        max_length=255,
        default=SITE_DEFAULTS["favicon_static_path"],
    )
    storage_warning_text = models.CharField(
        "پیام هشدار در دسترس نبودن ذخیره‌سازی مرورگر",
        max_length=250,
        default=SITE_DEFAULTS["storage_warning_text"],
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "تنظیمات"
        verbose_name_plural = "تنظیمات"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_site_singleton",
            )
        ]


class SiteSocialMedia(SingletonSettingsMixin, BaseModel):
    social_media_links_head_name = models.CharField(
        "هدر لینک ها",
        default=SOCIAL_MEDIA_DEFAULTS["social_media_links_head_name"],
        max_length=100,
    )
    mobile_links_label = models.CharField(
        "برچسب شبکه‌های رسمی در منوی موبایل",
        default=SOCIAL_MEDIA_DEFAULTS["mobile_links_label"],
        max_length=100,
    )

    social_media_url_1 = models.CharField(
        "لینک برنامه اول",
        max_length=500,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_url_1"],
        validators=[validate_safe_link_url],
    )
    social_media_svg_1 = models.TextField(
        "svg لوگو برنامه اول در ابعد۳۲ در ۳۲",
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_svg_1"],
        validators=[validate_safe_svg],
    )
    social_media_icon_1 = ResizedImageField(
        "تصویر آیکون برنامه اول",
        upload_to=UploadPath("settings/social"),
        blank=True,
        default="images/basij-logo.webp",
        null=True,
        validators=_IMAGE_VALIDATORS,
    )
    social_media_icon_static_path_1 = models.CharField(
        "مسیر استاتیک آیکون برنامه اول",
        max_length=255,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_icon_static_path_1"],
    )
    social_media_title_1 = models.CharField(
        "نام لینک برنامه اول",
        max_length=500,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_title_1"],
    )
    social_media_aria_label_1 = models.CharField(
        "توضیح دسترس‌پذیری برنامه اول (aria-label)",
        max_length=250,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_aria_label_1"],
    )
    social_media_tooltip_1 = models.CharField(
        "عنوان راهنمای برنامه اول (title)",
        max_length=250,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_tooltip_1"],
    )

    social_media_url_2 = models.CharField(
        "لینک برنامه دوم",
        max_length=500,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_url_2"],
        validators=[validate_safe_link_url],
    )
    social_media_svg_2 = models.TextField(
        "svg لوگو برنامه دوم در ابعد۳۲ در ۳۲",
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_svg_2"],
        validators=[validate_safe_svg],
    )
    social_media_icon_2 = ResizedImageField(
        "تصویر آیکون برنامه دوم",
        upload_to=UploadPath("settings/social"),

        blank=True,
        null=True,
        validators=_IMAGE_VALIDATORS,
    )
    social_media_icon_static_path_2 = models.CharField(
        "مسیر استاتیک آیکون برنامه دوم",
        max_length=255,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_icon_static_path_2"],
    )
    social_media_title_2 = models.CharField(
        "نام لینک برنامه دوم",
        max_length=500,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_title_2"],
    )
    social_media_aria_label_2 = models.CharField(
        "توضیح دسترس‌پذیری برنامه دوم (aria-label)",
        max_length=250,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_aria_label_2"],
    )
    social_media_tooltip_2 = models.CharField(
        "عنوان راهنمای برنامه دوم (title)",
        max_length=250,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_tooltip_2"],
    )

    social_media_url_3 = models.CharField(
        "لینک برنامه سوم",
        max_length=500,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_url_3"],
        validators=[validate_safe_link_url],
    )
    social_media_svg_3 = models.TextField(
        "svg لوگو برنامه سوم در ابعد۳۲ در ۳۲",
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_svg_3"],
        validators=[validate_safe_svg],
    )
    social_media_icon_3 = ResizedImageField(
        "تصویر آیکون برنامه سوم",
        upload_to=UploadPath("settings/social"),
        blank=True,
        null=True,
        validators=_IMAGE_VALIDATORS,
    )
    social_media_icon_static_path_3 = models.CharField(
        "مسیر استاتیک آیکون برنامه سوم",
        max_length=255,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_icon_static_path_3"],
    )
    social_media_title_3 = models.CharField(
        "نام لینک برنامه سوم",
        max_length=500,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_title_3"],
    )
    social_media_aria_label_3 = models.CharField(
        "توضیح دسترس‌پذیری برنامه سوم (aria-label)",
        max_length=250,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_aria_label_3"],
    )
    social_media_tooltip_3 = models.CharField(
        "عنوان راهنمای برنامه سوم (title)",
        max_length=250,
        blank=True,
        default=SOCIAL_MEDIA_DEFAULTS["social_media_tooltip_3"],
    )

    def __str__(self):
        return self.social_media_links_head_name or str(self.id)

    class Meta:
        verbose_name = "تنظیمات لینک های فضای مجازی"
        verbose_name_plural = "تنظیمات لینک های فضای مجازی"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_social_singleton",
            )
        ]


class SiteHeader(SingletonSettingsMixin, BaseModel):
    site = models.ForeignKey(
        "Site",
        on_delete=models.CASCADE,
        related_name="header",
        verbose_name="تنظیمات",
    )
    social_media_links = models.ForeignKey(
        "SiteSocialMedia",
        on_delete=models.CASCADE,
        related_name="header",
        verbose_name="تنظیمات لینک های فضای مجازی",
    )
    nav_aria_label = models.CharField(
        "برچسب دسترس‌پذیری منوی اصلی",
        max_length=120,
        default=HEADER_DEFAULTS["nav_aria_label"],
    )
    mobile_nav_aria_label = models.CharField(
        "برچسب دسترس‌پذیری منوی موبایل",
        max_length=120,
        default=HEADER_DEFAULTS["mobile_nav_aria_label"],
    )
    mobile_menu_toggle_aria_label = models.CharField(
        "برچسب دکمه باز کردن منوی موبایل",
        max_length=120,
        default=HEADER_DEFAULTS["mobile_menu_toggle_aria_label"],
    )
    link_1_url = models.CharField(
        "لینک اول",
        max_length=500,
        blank=True,
        default=HEADER_DEFAULTS["link_1_url"],
        validators=[validate_safe_link_url],
        help_text="در صورت خالی بودن به صفحه اصلی متصل می‌شود.",
    )
    link_1_name = models.CharField("نام لینک اول", max_length=50, default=HEADER_DEFAULTS["link_1_name"])
    link_2_url = models.CharField(
        "لینک دوم",
        max_length=500,
        blank=True,
        default=HEADER_DEFAULTS["link_2_url"],
        validators=[validate_safe_link_url],
        help_text="در صورت خالی بودن به آرشیو اخبار متصل می‌شود.",
    )
    link_2_name = models.CharField("نام لینک دوم", max_length=50, default=HEADER_DEFAULTS["link_2_name"])
    link_3_url = models.CharField(
        "لینک سوم",
        max_length=500,
        blank=True,
        default=HEADER_DEFAULTS["link_3_url"],
        validators=[validate_safe_link_url],
        help_text="در صورت خالی بودن به فهرست معاونت‌ها متصل می‌شود.",
    )
    link_3_name = models.CharField("نام لینک سوم", max_length=50, default=HEADER_DEFAULTS["link_3_name"])
    link_4_url = models.CharField(
        "لینک چهارم",
        max_length=500,
        blank=True,
        default=HEADER_DEFAULTS["link_4_url"],
        validators=[validate_safe_link_url],
        help_text="در صورت خالی بودن به فهرست رویدادها متصل می‌شود.",
    )
    link_4_name = models.CharField("نام لینک چهارم", max_length=50, default=HEADER_DEFAULTS["link_4_name"])
    link_5_url = models.CharField(
        "لینک پنجم",
        max_length=500,
        blank=True,
        default=HEADER_DEFAULTS["link_5_url"],
        validators=[validate_safe_link_url],
        help_text="در صورت خالی بودن به سامانه فرم‌ها متصل می‌شود.",
    )
    link_5_name = models.CharField("نام لینک پنجم", max_length=50, default=HEADER_DEFAULTS["link_5_name"])
    link_login_url = models.CharField(
        "لینک سمت چپی",
        max_length=500,
        blank=True,
        default=HEADER_DEFAULTS["link_login_url"],
        validators=[validate_safe_link_url],
        help_text="در صورت خالی بودن به صفحه ورود پنل مدیریت متصل می‌شود.",
    )
    link_login_name = models.CharField("نام لینک سمت چپی", max_length=50, default=HEADER_DEFAULTS["link_login_name"])
    mobile_forms_label = models.CharField(
        "عنوان دکمه فرم‌ها در منوی موبایل",
        max_length=80,
        default=HEADER_DEFAULTS["mobile_forms_label"],
    )
    mobile_admin_label = models.CharField(
        "عنوان دکمه مدیریت در منوی موبایل",
        max_length=80,
        default=HEADER_DEFAULTS["mobile_admin_label"],
    )
    mega_title = models.CharField("عنوان مگامنو معاونت‌ها", max_length=120, default=HEADER_DEFAULTS["mega_title"])
    mega_subtitle = models.CharField("زیرعنوان مگامنو", max_length=120, default=HEADER_DEFAULTS["mega_subtitle"])
    mega_all_title = models.CharField("عنوان لینک همه معاونت‌ها در مگامنو", max_length=120, default=HEADER_DEFAULTS["mega_all_title"])
    mega_all_description = models.CharField(
        "توضیح لینک همه معاونت‌ها در مگامنو",
        max_length=250,
        default=HEADER_DEFAULTS["mega_all_description"],
    )
    mega_active_heading = models.CharField(
        "عنوان بخش معاونت‌های فعال در مگامنو",
        max_length=120,
        default=HEADER_DEFAULTS["mega_active_heading"],
    )
    dock_home_label = models.CharField("عنوان خانه در نوار موبایل", max_length=40, default=HEADER_DEFAULTS["dock_home_label"])
    dock_posts_label = models.CharField("عنوان اخبار در نوار موبایل", max_length=40, default=HEADER_DEFAULTS["dock_posts_label"])
    dock_departments_label = models.CharField("عنوان معاونت‌ها در نوار موبایل", max_length=40, default=HEADER_DEFAULTS["dock_departments_label"])
    dock_forms_label = models.CharField("عنوان ثبت‌نام در نوار موبایل", max_length=40, default=HEADER_DEFAULTS["dock_forms_label"])
    dock_events_label = models.CharField("عنوان رویدادها در نوار موبایل", max_length=40, default=HEADER_DEFAULTS["dock_events_label"])
    dock_admin_label = models.CharField("عنوان مدیریت در نوار موبایل", max_length=40, default=HEADER_DEFAULTS["dock_admin_label"])

    def __str__(self):
        return f"هدر - {self.site.brand_title}"

    class Meta:
        verbose_name = "تنظیمات هدر"
        verbose_name_plural = "تنظیمات هدر"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_header_singleton",
            )
        ]


class SiteFooter(SingletonSettingsMixin, BaseModel):
    site = models.ForeignKey(
        "Site",
        on_delete=models.CASCADE,
        related_name="footer",
        verbose_name="تنظیمات",
    )
    social_media_links = models.ForeignKey(
        "SiteSocialMedia",
        on_delete=models.CASCADE,
        related_name="footer",
        verbose_name="تنظیمات لینک های فضای مجازی",
    )
    description_text = models.TextField(
        "متن معرفی فوتر",
        default=FOOTER_DEFAULTS["description_text"],
    )

    right_links_head_name = models.CharField(
        "هدر لینک های سمت راست",
        default=FOOTER_DEFAULTS["right_links_head_name"],
        max_length=100,
    )
    right_link_1_url = models.CharField("لینک سمت راست اول", max_length=500, blank=True, default=FOOTER_DEFAULTS["right_link_1_url"], validators=[validate_safe_link_url])
    right_link_1_name = models.CharField("نام لینک سمت راست اول", max_length=80, blank=True, default=FOOTER_DEFAULTS["right_link_1_name"])
    right_link_2_url = models.CharField("لینک سمت راست دوم", max_length=500, blank=True, default=FOOTER_DEFAULTS["right_link_2_url"], validators=[validate_safe_link_url])
    right_link_2_name = models.CharField("نام لینک سمت راست دوم", max_length=80, blank=True, default=FOOTER_DEFAULTS["right_link_2_name"])
    right_link_3_url = models.CharField("لینک سمت راست سوم", max_length=500, blank=True, default=FOOTER_DEFAULTS["right_link_3_url"], validators=[validate_safe_link_url])
    right_link_3_name = models.CharField("نام لینک سمت راست سوم", max_length=80, blank=True, default=FOOTER_DEFAULTS["right_link_3_name"])
    right_link_4_url = models.CharField("لینک سمت راست چهارم", max_length=500, blank=True, default=FOOTER_DEFAULTS["right_link_4_url"], validators=[validate_safe_link_url])
    right_link_4_name = models.CharField("نام لینک سمت راست چهارم", max_length=80, blank=True, default=FOOTER_DEFAULTS["right_link_4_name"])
    right_link_5_url = models.CharField("لینک سمت راست پنجم", max_length=500, blank=True, default=FOOTER_DEFAULTS["right_link_5_url"], validators=[validate_safe_link_url])
    right_link_5_name = models.CharField("نام لینک سمت راست پنجم", max_length=80, blank=True, default=FOOTER_DEFAULTS["right_link_5_name"])
    right_link_6_url = models.CharField("لینک سمت راست شیشم", max_length=500, blank=True, default=FOOTER_DEFAULTS["right_link_6_url"], validators=[validate_safe_link_url])
    right_link_6_name = models.CharField("نام لینک سمت راست شیشم", max_length=80, blank=True, default=FOOTER_DEFAULTS["right_link_6_name"])

    middle_links_head_name = models.CharField(
        "هدر لینک های میانی",
        default=FOOTER_DEFAULTS["middle_links_head_name"],
        max_length=100,
    )
    middle_link_1_url = models.CharField("لینک میانی اول", max_length=500, blank=True, default=FOOTER_DEFAULTS["middle_link_1_url"], validators=[validate_safe_link_url])
    middle_link_1_name = models.CharField("نام لینک میانی اول", max_length=80, blank=True, default=FOOTER_DEFAULTS["middle_link_1_name"])
    middle_link_2_url = models.CharField("لینک میانی دوم", max_length=500, blank=True, default=FOOTER_DEFAULTS["middle_link_2_url"], validators=[validate_safe_link_url])
    middle_link_2_name = models.CharField("نام لینک میانی دوم", max_length=80, blank=True, default=FOOTER_DEFAULTS["middle_link_2_name"])
    middle_link_3_url = models.CharField("لینک میانی سوم", max_length=500, blank=True, default=FOOTER_DEFAULTS["middle_link_3_url"], validators=[validate_safe_link_url])
    middle_link_3_name = models.CharField("نام لینک میانی سوم", max_length=80, blank=True, default=FOOTER_DEFAULTS["middle_link_3_name"])
    middle_link_4_url = models.CharField("لینک میانی چهارم", max_length=500, blank=True, default=FOOTER_DEFAULTS["middle_link_4_url"], validators=[validate_safe_link_url])
    middle_link_4_name = models.CharField("نام لینک میانی چهارم", max_length=80, blank=True, default=FOOTER_DEFAULTS["middle_link_4_name"])
    middle_link_5_url = models.CharField("لینک میانی پنجم", max_length=500, blank=True, default=FOOTER_DEFAULTS["middle_link_5_url"], validators=[validate_safe_link_url])
    middle_link_5_name = models.CharField("نام لینک میانی پنجم", max_length=80, blank=True, default=FOOTER_DEFAULTS["middle_link_5_name"])
    middle_link_6_url = models.CharField("لینک میانی شیشم", max_length=500, blank=True, default=FOOTER_DEFAULTS["middle_link_6_url"], validators=[validate_safe_link_url])
    middle_link_6_name = models.CharField("نام لینک میانی شیشم", max_length=80, blank=True, default=FOOTER_DEFAULTS["middle_link_6_name"])

    left_links_head_name = models.CharField(
        "هدر لینک های سمت چپ",
        default=FOOTER_DEFAULTS["left_links_head_name"],
        max_length=100,
    )
    left_link_1_url = models.CharField("لینک سمت چپ اول", max_length=500, blank=True, default=FOOTER_DEFAULTS["left_link_1_url"], validators=[validate_safe_link_url])
    left_link_1_name = models.CharField("نام لینک سمت چپ اول", max_length=80, blank=True, default=FOOTER_DEFAULTS["left_link_1_name"])
    left_link_2_url = models.CharField("لینک سمت چپ دوم", max_length=500, blank=True, default=FOOTER_DEFAULTS["left_link_2_url"], validators=[validate_safe_link_url])
    left_link_2_name = models.CharField("نام لینک سمت چپ دوم", max_length=80, blank=True, default=FOOTER_DEFAULTS["left_link_2_name"])
    left_link_3_url = models.CharField("لینک سمت چپ سوم", max_length=500, blank=True, default=FOOTER_DEFAULTS["left_link_3_url"], validators=[validate_safe_link_url])
    left_link_3_name = models.CharField("نام لینک سمت چپ سوم", max_length=80, blank=True, default=FOOTER_DEFAULTS["left_link_3_name"])
    left_link_4_url = models.CharField("لینک سمت چپ چهارم", max_length=500, blank=True, default=FOOTER_DEFAULTS["left_link_4_url"], validators=[validate_safe_link_url])
    left_link_4_name = models.CharField("نام لینک سمت چپ چهارم", max_length=80, blank=True, default=FOOTER_DEFAULTS["left_link_4_name"])
    left_note_text = models.TextField(
        "توضیح پایین ستون فرم‌ها در فوتر",
        blank=True,
        default=FOOTER_DEFAULTS["left_note_text"],
    )
    back_to_top_label = models.CharField(
        "عنوان دکمه بازگشت به بالا",
        max_length=60,
        default=FOOTER_DEFAULTS["back_to_top_label"],
    )

    bottom_right_message = models.CharField(
        "پیام پایین صفحه سمت راست",
        max_length=250,
        default=FOOTER_DEFAULTS["bottom_right_message"],
    )
    bottom_middle_developer_message = models.CharField(
        "پیام توسعه دهنده",
        max_length=250,
        editable=False,
        default=FOOTER_DEFAULTS["bottom_middle_developer_message"],
    )
    bottom_middle_developer_message_link = models.CharField(
        "لینک توسعه دهنده",
        max_length=250,
        editable=False,
        default=FOOTER_DEFAULTS["bottom_middle_developer_message_link"],
    )
    bottom_left_message = models.CharField(
        "پیام پایین صفحه سمت چپ",
        max_length=250,
        default=FOOTER_DEFAULTS["bottom_left_message"],
    )
    bridge_aria_label = models.CharField(
        "توضیح دسترس‌پذیری طرح خطی فوتر",
        max_length=150,
        default=FOOTER_DEFAULTS["bridge_aria_label"],
    )
    bridge_svg = models.TextField(
        "کد SVG سفارشی طرح خطی فوتر",
        blank=True,
        default=FOOTER_DEFAULTS["bridge_svg"],
        validators=[validate_safe_svg],
        help_text="در صورت خالی بودن از طرح خطی سی‌وسه‌پل پیش‌فرض قالب استفاده می‌شود.",
    )

    def __str__(self):
        return f"فوتر - {self.site.brand_title}"

    class Meta:
        verbose_name = "تنظیمات فوتر"
        verbose_name_plural = "تنظیمات فوتر"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_footer_singleton",
            )
        ]


class SiteMainPage(SingletonSettingsMixin, BaseModel):
    seo_title = models.CharField("عنوان سئو صفحه اصلی", max_length=120, default=MAIN_PAGE_DEFAULTS["seo_title"])
    seo_description = models.CharField("توضیحات سئو صفحه اصلی", max_length=320, blank=True, default=MAIN_PAGE_DEFAULTS["seo_description"])

    intro_title = models.CharField("عنوان صفحه ورود (Intro)", max_length=200, default=MAIN_PAGE_DEFAULTS["intro_title"])
    intro_subtitle = models.CharField("زیرعنوان صفحه ورود", max_length=250, default=MAIN_PAGE_DEFAULTS["intro_subtitle"])
    intro_cta_label = models.CharField("متن دکمه ورود به پایگاه", max_length=80, default=MAIN_PAGE_DEFAULTS["intro_cta_label"])
    intro_scroll_label = models.CharField("متن راهنمای اسکرول", max_length=80, default=MAIN_PAGE_DEFAULTS["intro_scroll_label"])

    hero_aria_label = models.CharField("برچسب دسترس‌پذیری بخش هیرو", max_length=100, default=MAIN_PAGE_DEFAULTS["hero_aria_label"])
    hero_axis_label = models.CharField("برچسب محور فعالیت", max_length=80, default=MAIN_PAGE_DEFAULTS["hero_axis_label"])
    hero_axis_text = models.CharField("متن محور فعالیت", max_length=120, default=MAIN_PAGE_DEFAULTS["hero_axis_text"])
    hero_location_label = models.CharField("برچسب موقعیت جغرافیایی", max_length=80, default=MAIN_PAGE_DEFAULTS["hero_location_label"])
    hero_title_line_1 = models.CharField("خط اول تیتر اصلی", max_length=150, default=MAIN_PAGE_DEFAULTS["hero_title_line_1"])
    hero_title_line_2 = models.CharField("خط دوم تیتر اصلی", max_length=150, default=MAIN_PAGE_DEFAULTS["hero_title_line_2"])
    hero_description = models.TextField("توضیح بخش هیرو", default=MAIN_PAGE_DEFAULTS["hero_description"])
    hero_primary_cta_label = models.CharField("عنوان دکمه اصلی هیرو", max_length=100, default=MAIN_PAGE_DEFAULTS["hero_primary_cta_label"])
    hero_primary_cta_url = models.CharField("لینک دکمه اصلی هیرو", max_length=500, blank=True, default=MAIN_PAGE_DEFAULTS["hero_primary_cta_url"], validators=[validate_safe_link_url], help_text="در صورت خالی بودن به سامانه فرم‌ها متصل می‌شود.")
    hero_secondary_cta_label = models.CharField("عنوان دکمه دوم هیرو", max_length=100, default=MAIN_PAGE_DEFAULTS["hero_secondary_cta_label"])
    hero_secondary_cta_url = models.CharField("لینک دکمه دوم هیرو", max_length=500, blank=True, default=MAIN_PAGE_DEFAULTS["hero_secondary_cta_url"], validators=[validate_safe_link_url], help_text="در صورت خالی بودن به فهرست معاونت‌ها متصل می‌شود.")
    hero_banner_image = ResizedImageField(
        "تصویر پس‌زمینه اختیاری هیرو",
        upload_to=UploadPath("settings/main"),
        blank=True,
        null=True,
        validators=_IMAGE_VALIDATORS,
    )
    stat_departments_label = models.CharField("برچسب آمار معاونت‌ها", max_length=80, default=MAIN_PAGE_DEFAULTS["stat_departments_label"])
    stat_forms_label = models.CharField("برچسب آمار فرم‌ها", max_length=80, default=MAIN_PAGE_DEFAULTS["stat_forms_label"])
    stat_posts_label = models.CharField("برچسب آمار اخبار", max_length=80, default=MAIN_PAGE_DEFAULTS["stat_posts_label"])
    hero_latest_badge = models.CharField("نشان تازه‌ترین خبر اسلایدر", max_length=80, default=MAIN_PAGE_DEFAULTS["hero_latest_badge"])
    hero_slide_cta_label = models.CharField("دکمه مطالعه اسلایدر", max_length=80, default=MAIN_PAGE_DEFAULTS["hero_slide_cta_label"])
    hero_empty_badge = models.CharField("نشان حالت خالی اسلایدر", max_length=80, default=MAIN_PAGE_DEFAULTS["hero_empty_badge"])
    hero_empty_text = models.CharField("پیام حالت خالی اسلایدر", max_length=200, default=MAIN_PAGE_DEFAULTS["hero_empty_text"])
    hero_empty_cta_label = models.CharField("دکمه حالت خالی اسلایدر", max_length=100, default=MAIN_PAGE_DEFAULTS["hero_empty_cta_label"])

    ticker_label = models.CharField("برچسب نوار اخبار", max_length=60, default=MAIN_PAGE_DEFAULTS["ticker_label"])
    ticker_all_label = models.CharField("لینک همه اخبار در نوار", max_length=80, default=MAIN_PAGE_DEFAULTS["ticker_all_label"])

    news_eyebrow = models.CharField("برچسب بالای بخش اخبار", max_length=100, default=MAIN_PAGE_DEFAULTS["news_eyebrow"])
    news_title = models.CharField("عنوان بخش اخبار", max_length=160, default=MAIN_PAGE_DEFAULTS["news_title"])
    news_filter_all_label = models.CharField("برچسب فیلتر همه اخبار", max_length=50, default=MAIN_PAGE_DEFAULTS["news_filter_all_label"])
    news_headline_cta_label = models.CharField("دکمه خبر اصلی", max_length=80, default=MAIN_PAGE_DEFAULTS["news_headline_cta_label"])
    news_card_cta_label = models.CharField("دکمه کارت‌های اخبار", max_length=80, default=MAIN_PAGE_DEFAULTS["news_card_cta_label"])
    news_all_cta_label = models.CharField("دکمه مشاهده همه اخبار", max_length=100, default=MAIN_PAGE_DEFAULTS["news_all_cta_label"])
    news_empty_text = models.CharField("پیام نبود خبر", max_length=200, default=MAIN_PAGE_DEFAULTS["news_empty_text"])

    departments_eyebrow = models.CharField("برچسب بالای بخش معاونت‌ها", max_length=100, default=MAIN_PAGE_DEFAULTS["departments_eyebrow"])
    departments_title = models.CharField("عنوان بخش معاونت‌ها", max_length=160, default=MAIN_PAGE_DEFAULTS["departments_title"])
    departments_description = models.TextField("توضیح بخش معاونت‌ها", default=MAIN_PAGE_DEFAULTS["departments_description"])
    departments_latest_post_label = models.CharField("برچسب آخرین عنوان مرتبط", max_length=100, default=MAIN_PAGE_DEFAULTS["departments_latest_post_label"])
    departments_card_cta_label = models.CharField("دکمه ورود به صفحه معاونت", max_length=100, default=MAIN_PAGE_DEFAULTS["departments_card_cta_label"])
    departments_mobile_cta_label = models.CharField("دکمه موبایل ورود به معاونت", max_length=80, default=MAIN_PAGE_DEFAULTS["departments_mobile_cta_label"])
    departments_all_cta_label = models.CharField("دکمه مشاهده همه معاونت‌ها", max_length=100, default=MAIN_PAGE_DEFAULTS["departments_all_cta_label"])
    departments_empty_text = models.CharField("پیام نبود معاونت", max_length=220, default=MAIN_PAGE_DEFAULTS["departments_empty_text"])

    events_eyebrow = models.CharField("برچسب بالای بخش رویدادها", max_length=100, default=MAIN_PAGE_DEFAULTS["events_eyebrow"])
    events_title = models.CharField("عنوان بخش رویدادها", max_length=160, default=MAIN_PAGE_DEFAULTS["events_title"])
    events_description = models.TextField("توضیح بخش رویدادها", default=MAIN_PAGE_DEFAULTS["events_description"])
    events_all_cta_label = models.CharField("دکمه همه رویدادها", max_length=80, default=MAIN_PAGE_DEFAULTS["events_all_cta_label"])
    events_default_badge = models.CharField("نشان پیش‌فرض کارت رویداد", max_length=80, default=MAIN_PAGE_DEFAULTS["events_default_badge"])
    events_default_dept_label = models.CharField("برچسب پیش‌فرض رویداد بدون معاونت", max_length=80, default=MAIN_PAGE_DEFAULTS["events_default_dept_label"])
    events_presenter_prefix = models.CharField("پیشوند برگزارکننده", max_length=60, default=MAIN_PAGE_DEFAULTS["events_presenter_prefix"])
    events_card_cta_label = models.CharField("دکمه جزئیات رویداد", max_length=80, default=MAIN_PAGE_DEFAULTS["events_card_cta_label"])
    events_empty_text = models.CharField("پیام نبود رویداد", max_length=200, default=MAIN_PAGE_DEFAULTS["events_empty_text"])

    forms_eyebrow = models.CharField("برچسب بالای بخش فرم‌ها", max_length=140, default=MAIN_PAGE_DEFAULTS["forms_eyebrow"])
    forms_title = models.CharField("عنوان بخش فرم‌ها", max_length=160, default=MAIN_PAGE_DEFAULTS["forms_title"])
    forms_description = models.TextField("توضیح بخش فرم‌ها", default=MAIN_PAGE_DEFAULTS["forms_description"])
    forms_all_cta_label = models.CharField("دکمه ورود به همه فرم‌ها", max_length=100, default=MAIN_PAGE_DEFAULTS["forms_all_cta_label"])
    forms_time_prefix = models.CharField("پیشوند زمان تکمیل فرم", max_length=80, default=MAIN_PAGE_DEFAULTS["forms_time_prefix"])
    forms_card_cta_label = models.CharField("دکمه ورود به ثبت‌نام", max_length=80, default=MAIN_PAGE_DEFAULTS["forms_card_cta_label"])
    forms_empty_text = models.CharField("پیام نبود فرم فعال", max_length=220, default=MAIN_PAGE_DEFAULTS["forms_empty_text"])

    def __str__(self):
        return "تنظیمات صفحه اصلی"

    class Meta:
        verbose_name = "تنظیمات صفحه اصلی"
        verbose_name_plural = "تنظیمات صفحه اصلی"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_main_page_singleton",
            )
        ]


class SitePostPages(SingletonSettingsMixin, BaseModel):
    list_seo_title = models.CharField("عنوان سئو صفحه لیست اخبار", max_length=140, default=POST_PAGES_DEFAULTS["list_seo_title"])
    list_seo_description = models.CharField("توضیحات سئو صفحه لیست اخبار", max_length=320, blank=True, default=POST_PAGES_DEFAULTS["list_seo_description"])
    list_eyebrow = models.CharField("برچسب بالای عنوان لیست اخبار", max_length=100, default=POST_PAGES_DEFAULTS["list_eyebrow"])
    list_title = models.CharField("عنوان صفحه لیست اخبار", max_length=180, default=POST_PAGES_DEFAULTS["list_title"])
    list_description = models.TextField("توضیح صفحه لیست اخبار", default=POST_PAGES_DEFAULTS["list_description"])
    filter_tablist_aria_label = models.CharField("برچسب دسترس‌پذیری فیلتر دسته‌بندی", max_length=100, default=POST_PAGES_DEFAULTS["filter_tablist_aria_label"])
    filter_all_label = models.CharField("برچسب فیلتر همه", max_length=50, default=POST_PAGES_DEFAULTS["filter_all_label"])
    reading_time_unit = models.CharField("واحد زمان مطالعه", max_length=40, default=POST_PAGES_DEFAULTS["reading_time_unit"])
    card_cta_label = models.CharField("دکمه کارت خبر", max_length=80, default=POST_PAGES_DEFAULTS["card_cta_label"])
    empty_text = models.CharField("پیام خالی بودن لیست اخبار", max_length=220, default=POST_PAGES_DEFAULTS["empty_text"])

    detail_seo_suffix = models.CharField("پسوند عنوان سئو صفحه جزئیات خبر", max_length=140, default=POST_PAGES_DEFAULTS["detail_seo_suffix"])
    detail_back_label = models.CharField("متن دکمه بازگشت به همه مطالب", max_length=80, default=POST_PAGES_DEFAULTS["detail_back_label"])
    detail_reading_time_prefix = models.CharField("پیشوند زمان مطالعه در جزئیات", max_length=60, default=POST_PAGES_DEFAULTS["detail_reading_time_prefix"])
    detail_related_link_badge = models.CharField("برچسب پیوند مرتبط", max_length=80, default=POST_PAGES_DEFAULTS["detail_related_link_badge"])
    detail_related_link_default_title = models.CharField("عنوان پیش‌فرض پیوند مرتبط", max_length=120, default=POST_PAGES_DEFAULTS["detail_related_link_default_title"])
    detail_related_link_default_cta = models.CharField("متن پیش‌فرض دکمه پیوند مرتبط", max_length=80, default=POST_PAGES_DEFAULTS["detail_related_link_default_cta"])
    detail_attachment_badge = models.CharField("برچسب فایل ضمیمه", max_length=80, default=POST_PAGES_DEFAULTS["detail_attachment_badge"])
    detail_attachment_title = models.CharField("عنوان کارت فایل ضمیمه", max_length=120, default=POST_PAGES_DEFAULTS["detail_attachment_title"])
    detail_attachment_cta_label = models.CharField("دکمه دانلود فایل ضمیمه", max_length=80, default=POST_PAGES_DEFAULTS["detail_attachment_cta_label"])

    def __str__(self):
        return "تنظیمات صفحات پست"

    class Meta:
        verbose_name = "تنظیمات صفحات پست"
        verbose_name_plural = "تنظیمات صفحات پست"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_post_pages_singleton",
            )
        ]


class SiteDepartmentPages(SingletonSettingsMixin, BaseModel):
    list_seo_title = models.CharField("عنوان سئو صفحه لیست معاونت‌ها", max_length=140, default=DEPARTMENT_PAGES_DEFAULTS["list_seo_title"])
    list_seo_description = models.CharField("توضیحات سئو صفحه لیست معاونت‌ها", max_length=320, blank=True, default=DEPARTMENT_PAGES_DEFAULTS["list_seo_description"])
    list_eyebrow = models.CharField("برچسب بالای عنوان لیست معاونت‌ها", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["list_eyebrow"])
    list_title = models.CharField("عنوان صفحه لیست معاونت‌ها", max_length=180, default=DEPARTMENT_PAGES_DEFAULTS["list_title"])
    list_description = models.TextField("توضیح صفحه لیست معاونت‌ها", default=DEPARTMENT_PAGES_DEFAULTS["list_description"])
    card_badge_prefix = models.CharField("پیشوند نشان کارت بدون لوگو", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["card_badge_prefix"])
    card_label_prefix = models.CharField("پیشوند شماره کارت معاونت", max_length=60, default=DEPARTMENT_PAGES_DEFAULTS["card_label_prefix"])
    card_cta_label = models.CharField("دکمه کارت معاونت", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["card_cta_label"])
    empty_text = models.CharField("پیام خالی بودن لیست معاونت‌ها", max_length=200, default=DEPARTMENT_PAGES_DEFAULTS["empty_text"])

    detail_seo_middle = models.CharField("بخش میانی عنوان سئو جزئیات", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["detail_seo_middle"])
    detail_seo_suffix = models.CharField("پسوند عنوان سئو جزئیات", max_length=140, default=DEPARTMENT_PAGES_DEFAULTS["detail_seo_suffix"])
    detail_back_label = models.CharField("متن بازگشت به فهرست معاونت‌ها", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["detail_back_label"])
    detail_parent_prefix = models.CharField("پیشوند معاونت والد", max_length=60, default=DEPARTMENT_PAGES_DEFAULTS["detail_parent_prefix"])
    detail_badge_label = models.CharField("برچسب نوع معاونت", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["detail_badge_label"])
    stat_events_label = models.CharField("برچسب آمار رویدادها", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["stat_events_label"])
    stat_posts_label = models.CharField("برچسب آمار اخبار", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["stat_posts_label"])
    stat_groups_label = models.CharField("برچسب آمار کارگروه‌ها", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["stat_groups_label"])
    stat_objectives_label = models.CharField("برچسب آمار اهداف", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["stat_objectives_label"])
    tab_about_label = models.CharField("عنوان تب معرفی", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["tab_about_label"])
    tab_courses_label = models.CharField("عنوان تب دوره‌ها", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["tab_courses_label"])
    tab_news_label = models.CharField("عنوان تب اخبار", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["tab_news_label"])
    about_heading = models.CharField("عنوان بخش درباره مأموریت", max_length=120, default=DEPARTMENT_PAGES_DEFAULTS["about_heading"])
    objectives_heading = models.CharField("عنوان بخش اهداف", max_length=120, default=DEPARTMENT_PAGES_DEFAULTS["objectives_heading"])
    groups_heading = models.CharField("عنوان بخش کارگروه‌ها", max_length=120, default=DEPARTMENT_PAGES_DEFAULTS["groups_heading"])
    groups_empty_text = models.CharField("پیام نبود کارگروه", max_length=220, default=DEPARTMENT_PAGES_DEFAULTS["groups_empty_text"])
    children_heading = models.CharField("عنوان بخش زیرمجموعه‌ها", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["children_heading"])
    event_location_prefix = models.CharField("پیشوند محل برگزاری رویداد", max_length=60, default=DEPARTMENT_PAGES_DEFAULTS["event_location_prefix"])
    event_start_prefix = models.CharField("پیشوند زمان شروع رویداد", max_length=60, default=DEPARTMENT_PAGES_DEFAULTS["event_start_prefix"])
    event_cta_label = models.CharField("دکمه جزئیات رویداد", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["event_cta_label"])
    events_empty_text = models.CharField("پیام نبود رویداد", max_length=220, default=DEPARTMENT_PAGES_DEFAULTS["events_empty_text"])
    post_cta_label = models.CharField("دکمه مطالعه خبر", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["post_cta_label"])
    posts_empty_text = models.CharField("پیام نبود خبر", max_length=220, default=DEPARTMENT_PAGES_DEFAULTS["posts_empty_text"])
    other_departments_label = models.CharField("عنوان بخش سایر معاونت‌ها", max_length=100, default=DEPARTMENT_PAGES_DEFAULTS["other_departments_label"])
    all_departments_cta_label = models.CharField("دکمه همه معاونت‌ها", max_length=80, default=DEPARTMENT_PAGES_DEFAULTS["all_departments_cta_label"])

    def __str__(self):
        return "تنظیمات صفحات معاونت‌ها"

    class Meta:
        verbose_name = "تنظیمات صفحات معاونت‌ها"
        verbose_name_plural = "تنظیمات صفحات معاونت‌ها"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_department_pages_singleton",
            )
        ]


class SiteFormsPages(SingletonSettingsMixin, BaseModel):
    list_seo_title = models.CharField("عنوان سئو صفحه لیست فرم‌ها", max_length=140, default=FORMS_PAGES_DEFAULTS["list_seo_title"])
    list_seo_description = models.CharField("توضیحات سئو صفحه لیست فرم‌ها", max_length=320, blank=True, default=FORMS_PAGES_DEFAULTS["list_seo_description"])
    list_eyebrow = models.CharField("برچسب بالای عنوان فرم‌ها", max_length=140, default=FORMS_PAGES_DEFAULTS["list_eyebrow"])
    list_title = models.CharField("عنوان صفحه لیست فرم‌ها", max_length=180, default=FORMS_PAGES_DEFAULTS["list_title"])
    list_description = models.TextField("توضیح صفحه لیست فرم‌ها", default=FORMS_PAGES_DEFAULTS["list_description"])
    filter_nav_aria_label = models.CharField("برچسب دسترس‌پذیری فیلتر فرم‌ها", max_length=100, default=FORMS_PAGES_DEFAULTS["filter_nav_aria_label"])
    filter_all_label = models.CharField("برچسب فیلتر همه", max_length=50, default=FORMS_PAGES_DEFAULTS["filter_all_label"])
    time_prefix = models.CharField("پیشوند زمان تکمیل", max_length=40, default=FORMS_PAGES_DEFAULTS["time_prefix"])
    time_unit = models.CharField("واحد زمان تکمیل", max_length=40, default=FORMS_PAGES_DEFAULTS["time_unit"])
    card_cta_label = models.CharField("دکمه کارت فرم", max_length=100, default=FORMS_PAGES_DEFAULTS["card_cta_label"])
    deadline_prefix = models.CharField("پیشوند مهلت تکمیل", max_length=60, default=FORMS_PAGES_DEFAULTS["deadline_prefix"])
    empty_text = models.CharField("پیام خالی بودن لیست فرم‌ها", max_length=220, default=FORMS_PAGES_DEFAULTS["empty_text"])

    detail_seo_suffix = models.CharField("پسوند عنوان سئو جزئیات فرم", max_length=140, default=FORMS_PAGES_DEFAULTS["detail_seo_suffix"])
    detail_back_label = models.CharField("متن دکمه بازگشت به همه فرم‌ها", max_length=80, default=FORMS_PAGES_DEFAULTS["detail_back_label"])
    detail_event_prefix = models.CharField("پیشوند رویداد مرتبط", max_length=60, default=FORMS_PAGES_DEFAULTS["detail_event_prefix"])
    detail_time_prefix = models.CharField("پیشوند زمان تقریبی تکمیل", max_length=80, default=FORMS_PAGES_DEFAULTS["detail_time_prefix"])
    detail_tag_prefix = models.CharField("پیشوند برچسب فرم", max_length=60, default=FORMS_PAGES_DEFAULTS["detail_tag_prefix"])
    detail_fields_heading = models.CharField("عنوان بخش فیلدهای فرم", max_length=120, default=FORMS_PAGES_DEFAULTS["detail_fields_heading"])
    detail_required_label = models.CharField("نشان فیلد اجباری", max_length=40, default=FORMS_PAGES_DEFAULTS["detail_required_label"])
    detail_text_placeholder = models.CharField("راهنمای فیلد متنی", max_length=120, default=FORMS_PAGES_DEFAULTS["detail_text_placeholder"])
    detail_number_placeholder = models.CharField("راهنمای فیلد عددی", max_length=120, default=FORMS_PAGES_DEFAULTS["detail_number_placeholder"])
    detail_email_placeholder = models.CharField("راهنمای فیلد ایمیل", max_length=120, default=FORMS_PAGES_DEFAULTS["detail_email_placeholder"])
    detail_date_placeholder = models.CharField("راهنمای فیلد تاریخ", max_length=120, default=FORMS_PAGES_DEFAULTS["detail_date_placeholder"])
    detail_textarea_placeholder = models.CharField("راهنمای فیلد چندخطی", max_length=120, default=FORMS_PAGES_DEFAULTS["detail_textarea_placeholder"])
    detail_attachment_cta_label = models.CharField("متن دانلود ضمیمه سوال", max_length=100, default=FORMS_PAGES_DEFAULTS["detail_attachment_cta_label"])
    detail_notice_text = models.TextField("پیام اطلاع‌رسانی پایین فرم", default=FORMS_PAGES_DEFAULTS["detail_notice_text"])

    def __str__(self):
        return "تنظیمات صفحات فرم‌ها"

    class Meta:
        verbose_name = "تنظیمات صفحات فرم‌ها"
        verbose_name_plural = "تنظیمات صفحات فرم‌ها"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_forms_pages_singleton",
            )
        ]


class SiteEventPages(SingletonSettingsMixin, BaseModel):
    list_seo_title = models.CharField("عنوان سئو صفحه لیست رویدادها", max_length=140, default=EVENT_PAGES_DEFAULTS["list_seo_title"])
    list_seo_description = models.CharField("توضیحات سئو صفحه لیست رویدادها", max_length=320, blank=True, default=EVENT_PAGES_DEFAULTS["list_seo_description"])
    list_eyebrow = models.CharField("برچسب بالای عنوان رویدادها", max_length=120, default=EVENT_PAGES_DEFAULTS["list_eyebrow"])
    list_title = models.CharField("عنوان صفحه لیست رویدادها", max_length=180, default=EVENT_PAGES_DEFAULTS["list_title"])
    list_description = models.TextField("توضیح صفحه لیست رویدادها", default=EVENT_PAGES_DEFAULTS["list_description"])
    default_badge = models.CharField("نشان پیش‌فرض کارت رویداد", max_length=80, default=EVENT_PAGES_DEFAULTS["default_badge"])
    default_dept_label = models.CharField("برچسب پیش‌فرض بدون معاونت", max_length=80, default=EVENT_PAGES_DEFAULTS["default_dept_label"])
    presenter_prefix = models.CharField("پیشوند برگزارکننده", max_length=60, default=EVENT_PAGES_DEFAULTS["presenter_prefix"])
    card_cta_label = models.CharField("دکمه کارت رویداد", max_length=80, default=EVENT_PAGES_DEFAULTS["card_cta_label"])
    empty_text = models.CharField("پیام خالی بودن لیست رویدادها", max_length=200, default=EVENT_PAGES_DEFAULTS["empty_text"])

    detail_seo_middle = models.CharField("بخش میانی عنوان سئو جزئیات", max_length=80, default=EVENT_PAGES_DEFAULTS["detail_seo_middle"])
    detail_seo_suffix = models.CharField("پسوند عنوان سئو جزئیات", max_length=140, default=EVENT_PAGES_DEFAULTS["detail_seo_suffix"])
    detail_back_label = models.CharField("متن بازگشت به همه رویدادها", max_length=100, default=EVENT_PAGES_DEFAULTS["detail_back_label"])
    detail_badge_label = models.CharField("برچسب نوع رویداد", max_length=80, default=EVENT_PAGES_DEFAULTS["detail_badge_label"])
    detail_register_cta_label = models.CharField("متن دکمه ثبت‌نام در رویداد", max_length=100, default=EVENT_PAGES_DEFAULTS["detail_register_cta_label"])
    detail_announcements_cta_label = models.CharField("متن دکمه مشاهده اطلاعیه‌ها", max_length=100, default=EVENT_PAGES_DEFAULTS["detail_announcements_cta_label"])
    tab_about_label = models.CharField("عنوان تب معرفی", max_length=100, default=EVENT_PAGES_DEFAULTS["tab_about_label"])
    tab_announcements_label = models.CharField("عنوان تب اطلاعیه‌ها", max_length=100, default=EVENT_PAGES_DEFAULTS["tab_announcements_label"])
    tab_stories_label = models.CharField("عنوان تب روایت‌ها", max_length=100, default=EVENT_PAGES_DEFAULTS["tab_stories_label"])
    tab_gallery_label = models.CharField("عنوان تب گالری", max_length=100, default=EVENT_PAGES_DEFAULTS["tab_gallery_label"])
    about_heading = models.CharField("عنوان بخش درباره رویداد", max_length=120, default=EVENT_PAGES_DEFAULTS["about_heading"])
    goals_heading = models.CharField("عنوان بخش اهداف", max_length=120, default=EVENT_PAGES_DEFAULTS["goals_heading"])
    forms_heading = models.CharField("عنوان بخش فرم‌های مرتبط", max_length=120, default=EVENT_PAGES_DEFAULTS["forms_heading"])
    modules_heading = models.CharField("عنوان بخش سرفصل‌ها", max_length=120, default=EVENT_PAGES_DEFAULTS["modules_heading"])
    module_prefix = models.CharField("پیشوند شماره ماژول", max_length=50, default=EVENT_PAGES_DEFAULTS["module_prefix"])
    modules_empty_text = models.CharField("پیام نبود سرفصل", max_length=200, default=EVENT_PAGES_DEFAULTS["modules_empty_text"])
    important_badge = models.CharField("نشان اطلاعیه مهم", max_length=40, default=EVENT_PAGES_DEFAULTS["important_badge"])
    notifications_empty_text = models.CharField("پیام نبود اطلاعیه", max_length=220, default=EVENT_PAGES_DEFAULTS["notifications_empty_text"])
    stories_empty_text = models.CharField("پیام نبود روایت", max_length=220, default=EVENT_PAGES_DEFAULTS["stories_empty_text"])
    gallery_empty_text = models.CharField("پیام نبود تصویر در گالری", max_length=220, default=EVENT_PAGES_DEFAULTS["gallery_empty_text"])

    def __str__(self):
        return "تنظیمات صفحات رویدادها"

    class Meta:
        verbose_name = "تنظیمات صفحات رویدادها"
        verbose_name_plural = "تنظیمات صفحات رویدادها"
        constraints = [
            models.UniqueConstraint(
                fields=["singleton_key"],
                condition=Q(singleton_key=1),
                name="uniq_settings_event_pages_singleton",
            )
        ]
