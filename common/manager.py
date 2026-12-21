# managers.py
from django.db import models


class ActiveManager(models.Manager):
    """Return all active objects"""
    def get_queryset(self):
        return super().get_queryset().filter(
            is_active=True,
            is_deleted=False
        )


class AllObjectsManager(models.Manager):
    """
    Return all objects
    """
    pass