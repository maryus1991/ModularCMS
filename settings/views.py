from django.views.generic import TemplateView
from common.views import BaseTemplateView



class MainView(BaseTemplateView, TemplateView):
    template_name = 'index.html'