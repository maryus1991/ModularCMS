from django.contrib import admin
from django.contrib.sitemaps import views as sitemap_views
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from common.sitemaps import SITEMAPS
from common.views import robots_txt_view

urlpatterns = [
    path("", include("user.urls")),
    path("_nested_admin/", include("nested_admin.urls")),
    path(settings.ADMIN_URL, admin.site.urls),
    path("ckeditor5/", include("django_ckeditor_5.urls")),
    path("robots.txt", robots_txt_view, name="robots_txt"),
    path("sitemap.xml", sitemap_views.sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path(
        "sitemap-<section>.xml",
        sitemap_views.sitemap,
        {"sitemaps": SITEMAPS},
        name="django.contrib.sitemaps.views.sitemap",
    ),

    path("departments/", include("department.urls")),
    path("posts/", include("post.urls")),
    path("forms/", include("form.urls")),
    path(f"panel-{settings.ADMIN_URL}", include("common.admin_urls")),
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