from django.conf import settings
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_GET

from common.seo import build_canonical_url, resolve_canonical_origin
from settings.services import get_header_settings


class BaseTemplateView:
    template_engine = "rust"


@require_GET
def robots_txt_view(request):
    """Serve dynamic robots.txt aligned with configured admin URLs and canonical sitemap origin."""
    site_settings = get_header_settings()["site"]
    origin = resolve_canonical_origin(request, site_settings)
    sitemap_url = build_canonical_url(origin, "sitemap") if origin else ""
    admin_prefix = settings.ADMIN_URL.strip("/")
    disallow_paths = [
        f"/{admin_prefix}/",
        f"/panel-{admin_prefix}/",
        reverse("user:login"),
        "/_nested_admin/",
        "/ckeditor5/",
        "/forms/*/upload",
    ]
    body = render_to_string(
        "robots.txt",
        {
            "disallow_paths": disallow_paths,
            "sitemap_url": sitemap_url,
        },
        using="rust",
    )
    response = HttpResponse(body, content_type="text/plain; charset=utf-8")
    response["Cache-Control"] = "public, max-age=3600"
    return response
