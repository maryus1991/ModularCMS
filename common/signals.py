
from django.contrib.auth.models import Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


PERMISSION_TRANSLATIONS = {
    "add": "افزودن",
    "change": "ویرایش",
    "delete": "حذف",
    "view": "مشاهده",
}


@receiver(post_migrate)
def translate_permissions(sender, **kwargs):
    permissions = Permission.objects.filter(
        content_type__app_label=sender.label
    ).select_related("content_type")

    permissions_to_update = []

    for permission in permissions:
        action = next(
            (
                action
                for action in PERMISSION_TRANSLATIONS
                if permission.codename.startswith(f"{action}_")
            ),
            None,
        )

        if not action:
            continue

        model = permission.content_type.model_class()

        if model is None:
            continue

        translated_name = (
            f"{PERMISSION_TRANSLATIONS[action]} "
            f"{model._meta.verbose_name}"
        )

        if permission.name != translated_name:
            permission.name = translated_name
            permissions_to_update.append(permission)

    if permissions_to_update:
        Permission.objects.bulk_update(
            permissions_to_update,
            ["name"],
        )
