"""Targeted post-commit cache invalidation signals for settings and homepage output."""

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from department.models import Department
from event.models import Event
from form.models import Form, FormCategory
from post.models import Post, PostCategory

from .cache import (
    invalidate_footer_cache,
    invalidate_header_cache,
    invalidate_home_output_cache,
    invalidate_page_cache,
    invalidate_site_cache,
    invalidate_social_cache,
)
from .models import (
    Site,
    SiteDepartmentPages,
    SiteEventPages,
    SiteFooter,
    SiteFormsPages,
    SiteHeader,
    SiteMainPage,
    SitePostPages,
    SiteSocialMedia,
)


def _on_commit(func, *args, **kwargs):
    transaction.on_commit(lambda: func(*args, **kwargs))


@receiver([post_save, post_delete], sender=Site)
def _clear_site_cache(sender, **kwargs):
    _on_commit(invalidate_site_cache)


@receiver([post_save, post_delete], sender=SiteSocialMedia)
def _clear_social_cache(sender, **kwargs):
    _on_commit(invalidate_social_cache)


@receiver([post_save, post_delete], sender=SiteHeader)
def _clear_header_cache(sender, **kwargs):
    _on_commit(invalidate_header_cache)


@receiver([post_save, post_delete], sender=SiteFooter)
def _clear_footer_cache(sender, **kwargs):
    _on_commit(invalidate_footer_cache)


@receiver([post_save, post_delete], sender=SiteMainPage)
def _clear_main_page_cache(sender, **kwargs):
    _on_commit(invalidate_page_cache, "main")


@receiver([post_save, post_delete], sender=SitePostPages)
def _clear_post_pages_cache(sender, **kwargs):
    _on_commit(invalidate_page_cache, "post")


@receiver([post_save, post_delete], sender=SiteDepartmentPages)
def _clear_department_pages_cache(sender, **kwargs):
    _on_commit(invalidate_page_cache, "department")


@receiver([post_save, post_delete], sender=SiteFormsPages)
def _clear_forms_pages_cache(sender, **kwargs):
    _on_commit(invalidate_page_cache, "forms")


@receiver([post_save, post_delete], sender=SiteEventPages)
def _clear_event_pages_cache(sender, **kwargs):
    _on_commit(invalidate_page_cache, "event")


# Keep the 24-hour homepage output cache fresh when core content models change
# without modifying any code in post, event, form, or department models.
@receiver([post_save, post_delete], sender=Department)
def _clear_home_on_department_change(sender, **kwargs):
    _on_commit(invalidate_home_output_cache, include_nav_departments=True)


@receiver([post_save, post_delete], sender=Post)
@receiver([post_save, post_delete], sender=Event)
@receiver([post_save, post_delete], sender=Form)
@receiver([post_save, post_delete], sender=PostCategory)
@receiver([post_save, post_delete], sender=FormCategory)
def _clear_home_on_content_change(sender, **kwargs):
    _on_commit(invalidate_home_output_cache, include_nav_departments=False)
