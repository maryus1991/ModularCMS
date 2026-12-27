from django.urls import path
from django.conf import settings
from .views import UserLoginView

app_name = "user"
urlpatterns = [
    path('login/', UserLoginView.as_view(), name='login'),
    path(f'{settings.ADMIN_URL}login/', UserLoginView.as_view(), name='login'),
]

