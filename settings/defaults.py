"""Exact default values extracted verbatim from ModularCMS templates.

All internal dynamic route links are kept empty by default and resolved at runtime
via django.urls.reverse() in settings.services so no {% url %} syntax is stored in DB.
Static assets are referenced by their real static/ paths and never faked as Media files.
"""

DEFAULT_INSTAGRAM_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'aria-hidden="true" class="h-4 w-4 transition-colors duration-200 group-hover:text-[#E1211C]">'
    '<rect x="3" y="3" width="18" height="18" rx="5"></rect>'
    '<circle cx="12" cy="12" r="4"></circle>'
    '<circle cx="17.5" cy="6.5" r="0.9" fill="currentColor" stroke="none"></circle>'
    "</svg>"
)

SITE_DEFAULTS = {
    "name": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "brand_title": "بسیج دانشجویی",
    "brand_subtitle": "دانشگاه فرهنگیان استان اصفهان",
    "tag": "default",
    "short_description": (
        "پایگاه اطلاع‌رسانی، معرفی معاونت‌ها، آرشیو اخبار و سامانه ثبت‌نام و "
        "پرسشنامه‌های بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان"
    ),
    "description": (
        "<p>پایگاه اطلاع‌رسانی، روایت فعالیت‌های فرهنگی و جهادی و سامانه یکپارچه ثبت‌نام "
        "دوره‌ها و پرسشنامه‌های دانشجومعلمان تراز انقلاب در سراسر استان اصفهان.</p>"
    ),
    "seo_title": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "seo_description": (
        "پایگاه اطلاع‌رسانی، معرفی معاونت‌ها، آرشیو اخبار و سامانه ثبت‌نام و "
        "پرسشنامه‌های بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان"
    ),
    "logo_static_path": "images/basij-logo.webp",
    "favicon_static_path": "images/basij-logo.webp",
    "logo_alt": "لوگوی رسمی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "footer_logo_alt": "لوگوی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "storage_warning_text": "ذخیره‌سازی در این مرورگر در دسترس نیست.",
    "is_active": True,
    "is_deleted": False,
}

SOCIAL_MEDIA_DEFAULTS = {
    "social_media_links_head_name": "درگاه‌های رسمی ارتباطی",
    "mobile_links_label": "شبکه‌های رسمی:",
    "social_media_title_1": "ایتا",
    "social_media_url_1": "http://eitaa.com/bsofisf",
    "social_media_svg_1": "",
    "social_media_icon_static_path_1": "icons/eitaa-logo.webp",
    "social_media_aria_label_1": "کانال رسمی بسیج دانشجویی در ایتا",
    "social_media_tooltip_1": "ایتا (@bsofisf)",
    "social_media_title_2": "بله",
    "social_media_url_2": "http://ble.ir/bsofisf",
    "social_media_svg_2": "",
    "social_media_icon_static_path_2": "icons/bale-logo.webp",
    "social_media_aria_label_2": "کانال رسمی بسیج دانشجویی در بله",
    "social_media_tooltip_2": "بله (@bsofisf)",
    "social_media_title_3": "اینستاگرام",
    "social_media_url_3": "https://www.instagram.com/jarian.media.ir/",
    "social_media_svg_3": DEFAULT_INSTAGRAM_SVG,
    "social_media_icon_static_path_3": "",
    "social_media_aria_label_3": "صفحه جریان مدیا در اینستاگرام",
    "social_media_tooltip_3": "اینستاگرام (@jarian.media.ir)",
    "is_active": True,
    "is_deleted": False,
}

HEADER_DEFAULTS = {
    "nav_aria_label": "منوی اصلی",
    "mobile_nav_aria_label": "منوی موبایل",
    "mobile_menu_toggle_aria_label": "باز کردن منو",
    "link_1_name": "خانه",
    "link_1_url": "",
    "link_2_name": "اخبار و اطلاعیه‌ها",
    "link_2_url": "",
    "link_3_name": "معاونت‌ها",
    "link_3_url": "",
    "link_4_name": "دوره‌ها و رویدادها",
    "link_4_url": "",
    "link_5_name": "ثبت‌نام و پرسشنامه‌ها",
    "link_5_url": "",
    "link_login_name": "ورود به سایت",
    "link_login_url": "",
    "mobile_forms_label": "ثبت‌نام‌ها و فرم‌ها",
    "mobile_admin_label": "پنل مدیریت",
    "mega_title": "معاونت‌ها و برنامه‌ها",
    "mega_subtitle": "دسترسی سریع",
    "mega_all_title": "همه معاونت‌ها",
    "mega_all_description": "معرفی ساختار، اهداف و کارگروه‌های تخصصی",
    "mega_active_heading": "معاونت‌های فعال",
    "dock_home_label": "خانه",
    "dock_posts_label": "اخبار",
    "dock_departments_label": "معاونت‌ها",
    "dock_forms_label": "ثبت‌نام",
    "dock_events_label": "رویدادها",
    "dock_admin_label": "مدیریت",
    "is_active": True,
    "is_deleted": False,
}

FOOTER_DEFAULTS = {
    "description_text": (
        "پایگاه اطلاع‌رسانی، روایت فعالیت‌های فرهنگی و جهادی و سامانه یکپارچه ثبت‌نام "
        "دوره‌ها و پرسشنامه‌های دانشجومعلمان تراز انقلاب در سراسر استان اصفهان."
    ),
    "right_links_head_name": "دسترسی سریع",
    "right_link_1_name": "صفحه اصلی",
    "right_link_1_url": "",
    "right_link_2_name": "آرشیو اخبار و اطلاعیه‌ها",
    "right_link_2_url": "",
    "right_link_3_name": "دوره‌ها و رویدادها",
    "right_link_3_url": "",
    "right_link_4_name": "پنل مدیریت",
    "right_link_4_url": "",
    "right_link_5_name": "",
    "right_link_5_url": "",
    "right_link_6_name": "",
    "right_link_6_url": "",
    "middle_links_head_name": "معاونت‌های شش‌گانه",
    "middle_link_1_name": "معاونت رسانه و فضای مجازی",
    "middle_link_1_url": "",
    "middle_link_2_name": "معاونت فرهنگی و هنری",
    "middle_link_2_url": "",
    "middle_link_3_name": "معاونت علمی و پژوهشی",
    "middle_link_3_url": "",
    "middle_link_4_name": "معاونت رشد و کادرسازی",
    "middle_link_4_url": "",
    "middle_link_5_name": "معاونت سیاست‌ورزی و مطالبه‌گری",
    "middle_link_5_url": "",
    "middle_link_6_name": "معاونت جهادی و سازندگی",
    "middle_link_6_url": "",
    "left_links_head_name": "سامانه فرم‌ها و ثبت‌نام",
    "left_link_1_name": "ثبت‌نام دوره‌ها و اردوهای فعال",
    "left_link_1_url": "",
    "left_link_2_name": "پرسشنامه‌ها و نظرسنجی‌های بی‌نام",
    "left_link_2_url": "",
    "left_link_3_name": "",
    "left_link_3_url": "",
    "left_link_4_name": "",
    "left_link_4_url": "",
    "left_note_text": (
        "بدون نیاز به ایجاد حساب کاربری؛ تمامی ثبت‌نام‌ها و نظرسنجی‌ها "
        "به‌صورت مستقیم در قالب نمایشی ارائه می‌شوند."
    ),
    "back_to_top_label": "بازگشت به بالا",
    "bottom_right_message": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان — قالب رابط کاربری اختصاصی",
    "bottom_middle_developer_message": "طراحی و توسعه وب‌سایت توسط مصطفی ابراهیم‌زاده ",
    "bottom_middle_developer_message_link": "http://mebram.ir",
    "bottom_left_message": "۱۴۰۵ • جریان اندیشه و خدمت جهادی",
    "bridge_aria_label": "طرح خطی تعاملی سی‌وسه‌پل اصفهان",
    "bridge_svg": "",
    "is_active": True,
    "is_deleted": False,
}

MAIN_PAGE_DEFAULTS = {
    "seo_title": "صفحه اصلی | بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "seo_description": (
        "پایگاه اطلاع‌رسانی، معرفی معاونت‌ها، آرشیو اخبار و سامانه ثبت‌نام و "
        "پرسشنامه‌های بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان"
    ),
    "intro_title": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "intro_subtitle": "جریان اندیشه، تربیت تشکیلاتی و خدمت جهادی",
    "intro_cta_label": "ورود به پایگاه",
    "intro_scroll_label": "اسکرول کنید",
    "hero_aria_label": "صفحه اصلی",
    "hero_axis_label": "محور فعالیت:",
    "hero_axis_text": "جهاد تبیین و رسانه",
    "hero_location_label": "استان اصفهان",
    "hero_title_line_1": "معلم تراز انقلاب؛",
    "hero_title_line_2": "پیشگام اندیشه، فرهنگ و خدمت",
    "hero_description": (
        "روایت رسمی فعالیت‌های تشکیلاتی، بیانیه‌ها، دوره‌های توانمندسازی و "
        "رویدادهای بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان در یک درگاه منسجم."
    ),
    "hero_primary_cta_label": "ثبت‌نام رویدادها و پرسشنامه‌ها",
    "hero_primary_cta_url": "",
    "hero_secondary_cta_label": "معاونت‌ها",
    "hero_secondary_cta_url": "",
    "stat_departments_label": "معاونت شاخص",
    "stat_forms_label": "فرم باز",
    "stat_posts_label": "خبر و گزارش",
    "hero_latest_badge": "تازه‌ترین خبر",
    "hero_slide_cta_label": "مطالعه کامل",
    "hero_empty_badge": "بخش اخبار",
    "hero_empty_text": "هنوز خبری در پایگاه ثبت نشده است.",
    "hero_empty_cta_label": "مشاهده آرشیو اخبار",
    "ticker_label": "تازه‌ترین",
    "ticker_all_label": "همه اخبار",
    "news_eyebrow": "آرشیو روزآمد",
    "news_title": "اخبار، بیانیه‌ها و اطلاعیه‌ها",
    "news_filter_all_label": "همه",
    "news_headline_cta_label": "مطالعه گزارش",
    "news_card_cta_label": "ادامه مطلب",
    "news_all_cta_label": "مشاهده همه اخبار",
    "news_empty_text": "هنوز خبر یا اطلاعیه‌ای منتشر نشده است.",
    "departments_eyebrow": "ساختار تشکیلاتی",
    "departments_title": "معاونت‌های تخصصی",
    "departments_description": (
        "معاونت‌های فعال معرفی‌شده در صفحه اصلی که هر کدام دارای صفحه اختصاصی، "
        "اهداف و برنامه‌های مستقل هستند."
    ),
    "departments_latest_post_label": "آخرین عنوان مرتبط",
    "departments_card_cta_label": "ورود به صفحه معاونت",
    "departments_mobile_cta_label": "ورود به معاونت",
    "departments_all_cta_label": "مشاهده همه معاونت‌ها",
    "departments_empty_text": "هنوز معاونتی برای نمایش در صفحه اصلی فعال نشده است.",
    "events_eyebrow": "برنامه‌ها و کارگاه‌ها",
    "events_title": "دوره‌ها و رویدادها",
    "events_description": (
        "آشنایی با رویدادها، کارگاه‌ها و برنامه‌های جاری بسیج دانشجویی "
        "دانشگاه فرهنگیان استان اصفهان."
    ),
    "events_all_cta_label": "همه رویدادها",
    "events_default_badge": "رویداد و دوره",
    "events_default_dept_label": "رویداد استانی",
    "events_presenter_prefix": "برگزارکننده:",
    "events_card_cta_label": "مشاهده جزئیات",
    "events_empty_text": "در حال حاضر رویدادی ثبت نشده است.",
    "forms_eyebrow": "سامانه تعاملی بدون نیاز به حساب کاربری",
    "forms_title": "ثبت‌نام‌ها و پرسشنامه‌های فعال",
    "forms_description": (
        "با انتخاب هر کارت وارد سامانه فرم‌ها می‌شوید و می‌توانید در چند مرحله ساده "
        "ثبت‌نام یا نظرسنجی را تکمیل کنید."
    ),
    "forms_all_cta_label": "ورود به همه فرم‌ها",
    "forms_time_prefix": "زمان تکمیل: حدود",
    "forms_card_cta_label": "ورود به ثبت‌نام",
    "forms_empty_text": "در حال حاضر فرم فعالی برای ثبت‌نام باز نیست.",
    "is_active": True,
    "is_deleted": False,
}

POST_PAGES_DEFAULTS = {
    "list_seo_title": "آرشیو اخبار و اطلاعیه‌ها | بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "list_seo_description": (
        "مرور تازه‌ترین گزارش‌ها، اطلاعیه‌ها، بیانیه‌ها و یادداشت‌های "
        "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان بر اساس دسته‌بندی."
    ),
    "list_eyebrow": "مرجع رسمی اخبار",
    "list_title": "آرشیو جامع اخبار، بیانیه‌ها و اطلاعیه‌ها",
    "list_description": (
        "مرور تازه‌ترین گزارش‌ها، اطلاعیه‌ها، بیانیه‌ها و یادداشت‌های "
        "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان بر اساس دسته‌بندی."
    ),
    "filter_tablist_aria_label": "نوع مطلب",
    "filter_all_label": "همه",
    "reading_time_unit": "دقیقه",
    "card_cta_label": "مطالعه کامل",
    "empty_text": "هنوز مطلبی در این دسته‌بندی ثبت نشده است.",
    "detail_seo_suffix": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "detail_back_label": "همه مطالب",
    "detail_reading_time_prefix": "زمان مطالعه:",
    "detail_related_link_badge": "پیوند مرتبط",
    "detail_related_link_default_title": "مشاهده لینک مرتبط",
    "detail_related_link_default_cta": "ورود به پیوند",
    "detail_attachment_badge": "فایل ضمیمه",
    "detail_attachment_title": "دریافت مستندات همراه مطلب",
    "detail_attachment_cta_label": "دانلود فایل ضمیمه",
    "is_active": True,
    "is_deleted": False,
}

DEPARTMENT_PAGES_DEFAULTS = {
    "list_seo_title": "معاونت‌ها | بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "list_seo_description": (
        "آشنایی با معاونت‌ها، کارگروه‌های تخصصی، اهداف محوری و برنامه‌های "
        "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان."
    ),
    "list_eyebrow": "ساختار تشکیلاتی",
    "list_title": "معاونت‌های تخصصی",
    "list_description": (
        "آشنایی با معاونت‌ها، کارگروه‌های تخصصی، اهداف محوری و برنامه‌های "
        "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان."
    ),
    "card_badge_prefix": "معاونت شماره",
    "card_label_prefix": "معاونت",
    "card_cta_label": "مشاهده معرفی و کارگروه‌ها",
    "empty_text": "هنوز معاونتی ثبت نشده است.",
    "detail_seo_middle": "معاونت‌ها",
    "detail_seo_suffix": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "detail_back_label": "بازگشت به فهرست معاونت‌ها",
    "detail_parent_prefix": "زیرمجموعه",
    "detail_badge_label": "معاونت تخصصی",
    "stat_events_label": "دوره و رویداد",
    "stat_posts_label": "خبر و اطلاعیه",
    "stat_groups_label": "کارگروه تخصصی",
    "stat_objectives_label": "هدف محوری",
    "tab_about_label": "معرفی و ساختار معاونت",
    "tab_courses_label": "دوره‌ها و رویدادها",
    "tab_news_label": "اخبار و اطلاعیه‌های معاونت",
    "about_heading": "درباره مأموریت معاونت",
    "objectives_heading": "اهداف و اولویت‌های محوری",
    "groups_heading": "کارگروه‌های تخصصی",
    "groups_empty_text": "هنوز کارگروه تخصصی فعالی برای این معاونت ثبت نشده است.",
    "children_heading": "زیرمجموعه‌ها",
    "event_location_prefix": "محل برگزاری:",
    "event_start_prefix": "زمان شروع:",
    "event_cta_label": "مشاهده جزئیات",
    "events_empty_text": "هنوز دوره یا رویدادی برای این معاونت ثبت نشده است.",
    "post_cta_label": "مطالعه کامل",
    "posts_empty_text": "هنوز خبر یا اطلاعیه‌ای برای این معاونت ثبت نشده است.",
    "other_departments_label": "سایر معاونت‌ها",
    "all_departments_cta_label": "همه معاونت‌ها",
    "is_active": True,
    "is_deleted": False,
}

FORMS_PAGES_DEFAULTS = {
    "list_seo_title": "ثبت‌نام‌ها و پرسشنامه‌ها | بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "list_seo_description": (
        "ثبت‌نام دوره‌ها، اردوهای جهادی و پاسخ‌گویی به نظرسنجی‌های استانی "
        "در فضایی آرام، سریع و چندمرحله‌ای."
    ),
    "list_eyebrow": "بدون نیاز به ایجاد حساب کاربری یا ورود",
    "list_title": "درگاه متمرکز ثبت‌نام‌ها و پرسشنامه‌ها",
    "list_description": (
        "ثبت‌نام دوره‌ها، اردوهای جهادی و پاسخ‌گویی به نظرسنجی‌های استانی "
        "در فضایی آرام، سریع و چندمرحله‌ای."
    ),
    "filter_nav_aria_label": "دسته‌بندی فرم‌ها",
    "filter_all_label": "همه",
    "time_prefix": "حدود",
    "time_unit": "دقیقه",
    "card_cta_label": "مشاهده و تکمیل فرم",
    "deadline_prefix": "مهلت تکمیل:",
    "empty_text": "در حال حاضر فرم فعالی در این دسته‌بندی وجود ندارد.",
    "detail_seo_suffix": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "detail_back_label": "همه فرم‌ها",
    "detail_event_prefix": "رویداد:",
    "detail_time_prefix": "زمان تقریبی تکمیل:",
    "detail_tag_prefix": "برچسب:",
    "detail_fields_heading": "سوالات و فیلدهای فرم",
    "detail_required_label": "* اجباری",
    "detail_text_placeholder": "پاسخ خود را وارد کنید...",
    "detail_number_placeholder": "عدد را وارد کنید...",
    "detail_email_placeholder": "name@example.com",
    "detail_date_placeholder": "۱۴۰۵/۰۱/۰۱",
    "detail_textarea_placeholder": "پاسخ خود را بنویسید...",
    "detail_attachment_cta_label": "دریافت ضمیمه این سوال",
    "detail_notice_text": (
        "پیش‌نمایش فیلدهای فرم نمایش داده می‌شود. ثبت نهایی پاسخ‌ها پس از "
        "فعال‌سازی ویوی ارسال فرم در سمت سرور در دسترس خواهد بود."
    ),
    "is_active": True,
    "is_deleted": False,
}

EVENT_PAGES_DEFAULTS = {
    "list_seo_title": "دوره‌ها و رویدادها | بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "list_seo_description": (
        "آرشیو دوره‌های توانمندسازی، نشست‌ها، اردوهای جهادی و رویدادهای "
        "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان."
    ),
    "list_eyebrow": "برنامه‌های آموزشی و فرهنگی",
    "list_title": "دوره‌ها، کارگاه‌ها و رویدادها",
    "list_description": (
        "آرشیو دوره‌های توانمندسازی، نشست‌ها، اردوهای جهادی و رویدادهای "
        "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان."
    ),
    "default_badge": "رویداد و دوره",
    "default_dept_label": "رویداد استانی",
    "presenter_prefix": "برگزارکننده:",
    "card_cta_label": "مشاهده جزئیات",
    "empty_text": "هنوز رویدادی ثبت نشده است.",
    "detail_seo_middle": "رویدادها",
    "detail_seo_suffix": "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    "detail_back_label": "بازگشت به همه رویدادها",
    "detail_badge_label": "دوره و رویداد",
    "detail_register_cta_label": "ثبت‌نام در این رویداد",
    "detail_announcements_cta_label": "مشاهده اطلاعیه‌ها",
    "tab_about_label": "معرفی و سرفصل‌ها",
    "tab_announcements_label": "اطلاعیه‌های دوره",
    "tab_stories_label": "داستان‌ها و روایت‌ها",
    "tab_gallery_label": "گزارش و گالری",
    "about_heading": "درباره رویداد و چشم‌انداز",
    "goals_heading": "اهداف و دستاوردها",
    "forms_heading": "فرم‌های ثبت‌نام مرتبط",
    "modules_heading": "سرفصل‌ها و کارگاه‌ها",
    "module_prefix": "ماژول",
    "modules_empty_text": "سرفصلی ثبت نشده است.",
    "important_badge": "مهم",
    "notifications_empty_text": "اطلاعیه‌ای برای این رویداد ثبت نشده است.",
    "stories_empty_text": "هنوز روایتی برای این رویداد ثبت نشده است.",
    "gallery_empty_text": "تصویری در گالری این رویداد ثبت نشده است.",
    "is_active": True,
    "is_deleted": False,
}
