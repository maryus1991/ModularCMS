from django.urls import path


from .views import FormListView, FormDetailView

app_name = 'form'

urlpatterns = [
    path('category/<pk:int>', FormListView.as_view(), name='list-by-category'),
    path('', FormListView.as_view(), name='list'),
    path('<pk:int>/detail', FormDetailView.as_view(), name='detail'),
]