from settings.mixins import SitePageSettingsMixin
from django.contrib.auth.views import LoginView


class UserLoginView(SitePageSettingsMixin, LoginView):
    template_name = 'admin-panel/admin-login.html'
    redirect_authenticated_user = True


