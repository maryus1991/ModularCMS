from django.urls import path


from .views import DepartmentListView, DepartmentDetailView

app_name = 'department'

urlpatterns = [
    path('', DepartmentListView.as_view(), name='list'),
    path('<pk:int>', DepartmentDetailView.as_view(), name='detail'),
]