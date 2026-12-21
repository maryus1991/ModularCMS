from django.urls import path


from .views import PostDetailView, PostListView

app_name = 'post'

urlpatterns = [
    path('category/<pk:int>', PostListView.as_view(), name='list-by-category'),
    path('', PostListView.as_view(), name='list'),
    path('<pk:int>/detail', PostDetailView.as_view(), name='detail'),
]