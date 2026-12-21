from django.urls import path


from .views import EventListView, EventDetailView

app_name = 'event'

urlpatterns = [
    path('', EventListView.as_view(), name='list'),
    path('<pk:int>', EventDetailView.as_view(), name='detail'),
]