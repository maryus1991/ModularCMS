"""Track failed logins using User.increase_login_temp() without enabling superuser DoS lockout."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver


@receiver(user_login_failed)
def handle_user_login_failed(sender, credentials, request, **kwargs):
    username = (credentials or {}).get("username")
    if not username or not isinstance(username, str):
        return
    User = get_user_model()
    user = User.objects.filter(username=username, is_active=True).first()
    if user is None or user.is_superuser:
        # Never auto-lock superuser accounts via failed guesses to prevent admin DoS lockout.
        return
    user.increase_login_temp()


@receiver(user_logged_in)
def handle_user_logged_in(sender, request, user, **kwargs):
    if getattr(user, "login_temp", 0):
        type(user).objects.filter(pk=user.pk).update(login_temp=0)
