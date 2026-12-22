from django.core.management.base import BaseCommand
from django.db import transaction

from common.seed.seeders import (
    reset_content,
    reset_departments,
    reset_events,
    reset_forms,
    reset_users,
    seed_content,
    seed_departments,
    seed_events,
    seed_forms,
    seed_users,
)


class Command(BaseCommand):
    help = "ایجاد داده‌های آزمایشی فارسی و واقع‌گرایانه برای ModularCMS (بدون حذف داده‌های غیردمو)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="حذف فقط داده‌های دمو در بخش‌های انتخاب‌شده و ایجاد مجدد آن‌ها.",
        )
        parser.add_argument(
            "--users",
            action="store_true",
            help="فقط ایجاد گروه‌ها و کاربران دمو.",
        )
        parser.add_argument(
            "--content",
            action="store_true",
            help="فقط ایجاد معاونت‌ها، دسته‌بندی‌ها، مقالات و تنظیمات دمو.",
        )
        parser.add_argument(
            "--events",
            action="store_true",
            help="فقط ایجاد رویدادها، اطلاعیه‌ها، روایت‌ها، گالری و اهداف/ماژول‌ها.",
        )
        parser.add_argument(
            "--forms",
            action="store_true",
            help="فقط ایجاد فرم‌های پویا، فیلدها، گزینه‌ها و پاسخ‌های نمونه.",
        )
        parser.add_argument(
            "--all",
            action="store_true",
            help="ایجاد تمام داده‌های دمو (رفتار پیش‌فرض در صورت انتخاب نکردن گزینه خاص).",
        )

    def handle(self, *args, **options):
        run_all = options["all"] or not any(
            (options["users"], options["content"], options["events"], options["forms"])
        )
        do_users = run_all or options["users"]
        do_content = run_all or options["content"]
        do_events = run_all or options["events"]
        do_forms = run_all or options["forms"]

        try:
            with transaction.atomic():
                if options["reset"]:
                    self.stdout.write(self.style.WARNING("در حال پاک‌سازی فقط داده‌های دمو..."))
                    if do_forms:
                        r = reset_forms()
                        self.stdout.write(f"  پاک‌سازی فرم‌ها: {r}")
                    if do_events:
                        r = reset_events()
                        self.stdout.write(f"  پاک‌سازی رویدادها: {r}")
                    if do_content:
                        r = reset_content()
                        self.stdout.write(f"  پاک‌سازی محتوا و تنظیمات: {r}")
                    if do_users:
                        r = reset_users()
                        self.stdout.write(f"  پاک‌سازی کاربران دمو: {r}")
                    if run_all or do_content:
                        # Only remove demo departments if no dependent non-demo users/events/posts/forms remain
                        # (forms/events/content/users reset already ran when run_all is True)
                        if run_all:
                            r = reset_departments()
                            self.stdout.write(f"  پاک‌سازی معاونت‌های دمو: {r}")

                dept_map, dept_stats = seed_departments()
                self.stdout.write(self.style.SUCCESS(f"معاونت‌ها آماده شد: {dept_stats}"))

                generated_password = None
                if do_users:
                    user_stats, generated_password = seed_users(dept_map)
                    self.stdout.write(self.style.SUCCESS(f"کاربران دمو آماده شد: {user_stats}"))

                if do_content:
                    content_stats = seed_content(dept_map)
                    self.stdout.write(self.style.SUCCESS(f"محتوا و تنظیمات دمو آماده شد: {content_stats}"))

                event_map = {}
                if do_events:
                    event_map, event_stats = seed_events(dept_map)
                    self.stdout.write(self.style.SUCCESS(f"رویدادها آماده شد: {event_stats}"))

                if do_forms:
                    form_stats = seed_forms(dept_map, event_map)
                    self.stdout.write(self.style.SUCCESS(f"فرم‌های پویا و پاسخ‌ها آماده شد: {form_stats}"))

        except Exception as exc:
            self.stderr.write(self.style.ERROR(f"خطا در اجرای seed_demo: {exc}"))
            raise

        if generated_password:
            self.stdout.write(
                self.style.WARNING(
                    "توجه: متغیر محیطی DEMO_SEED_PASSWORD تنظیم نشده بود؛ "
                    f"رمز عبور موقت محیط توسعه برای کاربران دمو تازه‌ساخته‌شده: {generated_password}"
                )
            )
        self.stdout.write(self.style.SUCCESS("اجرای دستور seed_demo با موفقیت به پایان رسید."))
