from django.apps import AppConfig


class SettingsConfig(AppConfig):
    name = "settings"
    verbose_name = "تنظیمات"

    def ready(self):
        from . import signals  # noqa: F401
