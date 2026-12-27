from django.urls import path


from .views import PostDetailView, PostListView

app_name = 'post'

urlpatterns = [
    path('category/<int:pk>', PostListView.as_view(), name='list-by-category'),
    path('', PostListView.as_view(), name='list'),
    path('<slug:slug>/detail', PostDetailView.as_view(), name='detail'),
 ]