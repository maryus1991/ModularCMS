from common.seo import build_non_indexable_seo
from settings.mixins import SitePageSettingsMixin
from django.contrib.auth.views import LoginView


class UserLoginView(SitePageSettingsMixin, LoginView):
    template_name = 'admin-panel/admin-login.html'
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["seo"] = build_non_indexable_seo(title="ورود به پنل مدیریت")
        return context