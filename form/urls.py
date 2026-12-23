from django.urls import path

from .views import FormDetailView, FormFileUploadView, FormListView

app_name = "form"

urlpatterns = [
    path("category/<int:pk>", FormListView.as_view(), name="list-by-category"),
    path("", FormListView.as_view(), name="list"),
    path("<int:pk>/detail", FormDetailView.as_view(), name="detail"),
    path("<int:pk>/upload", FormFileUploadView.as_view(), name="upload"),
]
