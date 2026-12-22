from django.urls import path

from settings.views import MainView

app_name = 'settings'

urlpatterns = [
    path('', MainView.as_view(), name='main'),
]