from .services import get_shared_layout_context


class SitePageSettingsMixin:
    """Attach cached site, header, footer, social, nav, and page-specific settings to CBVs.

    Subclasses set `page_settings_key` to one of:
    'main', 'post', 'department', 'forms', 'event'.
    """

    page_settings_key: str | None = None

    def get_page_settings_key(self) -> str | None:
        return self.page_settings_key

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_shared_layout_context(self.get_page_settings_key()))
        return context
