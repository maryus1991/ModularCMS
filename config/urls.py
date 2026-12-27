from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("", include("user.urls")),
    path("_nested_admin/", include("nested_admin.urls")),
    path(settings.ADMIN_URL, admin.site.urls),
    path("ckeditor5/", include("django_ckeditor_5.urls")),

    path("departments/", include("department.urls")),
    path("posts/", include("post.urls")),
    path("forms/", include("form.urls")),
    path(f"{settings.ADMIN_URL}-panel/", include("common.admin_urls")),
    path("", include("settings.urls")),
    path("events/", include("event.urls")),

]

if settings.DEBUG:
    # import debug_toolbar

    # urlpatterns += [
    #     path("__debug__/", include(debug_toolbar.urls)),
    # ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)