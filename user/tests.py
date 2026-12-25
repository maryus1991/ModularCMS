from django.conf import settings
from django.contrib.admin import site as admin_site
from django.contrib.auth.models import Permission
from django.contrib.sessions.models import Session
from django.test import RequestFactory, TestCase
from django.utils import timezone

from .admin import UserAdmin
from .models import User


class UserSecurityTests(TestCase):
    def setUp(self):
        self.rf = RequestFactory()
        self.superuser = User.objects.create_superuser(
            username="root_admin", email="root@example.com", password="StrongPassword123!"
        )
        self.staff_editor = User.objects.create_user(
            username="staff_editor",
            email="staff@example.com",
            password="StrongPassword123!",
            is_staff=True,
        )
        change_perm = Permission.objects.get(codename="change_user")
        self.staff_editor.user_permissions.add(change_perm)

        self.viewer_staff = User.objects.create_user(
            username="viewer_staff",
            email="viewer@example.com",
            password="StrongPassword123!",
            is_staff=True,
        )
        view_perm = Permission.objects.get(codename="view_user")
        self.viewer_staff.user_permissions.add(view_perm)

        self.writer = User.objects.create_user(
            username="writer_user", email="writer@example.com", password="StrongPassword123!"
        )

    def test_failed_login_locks_regular_user_but_not_superuser(self):
        for _ in range(3):
            self.client.login(username="writer_user", password="wrong")
        self.writer.refresh_from_db()
        self.assertFalse(self.writer.is_active)
        self.assertGreaterEqual(self.writer.login_temp, 3)

        for _ in range(4):
            self.client.login(username="root_admin", password="wrong")
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active)

    def test_successful_login_resets_login_temp(self):
        self.client.login(username="writer_user", password="wrong")
        self.writer.refresh_from_db()
        self.assertEqual(self.writer.login_temp, 1)

        self.assertTrue(self.client.login(username="writer_user", password="StrongPassword123!"))
        self.writer.refresh_from_db()
        self.assertEqual(self.writer.login_temp, 0)

    def test_view_only_staff_cannot_access_lock_unlock_actions(self):
        ma = UserAdmin(User, admin_site)
        req = self.rf.get("/admin/user/user/")
        req.user = self.viewer_staff
        actions = ma.get_actions(req)
        self.assertNotIn("lock_selected_accounts", actions)
        self.assertNotIn("unlock_selected_accounts", actions)

    def test_staff_editor_cannot_lock_superuser(self):
        ma = UserAdmin(User, admin_site)
        req = self.rf.post("/admin/user/user/")
        req.user = self.staff_editor
        from django.contrib.messages.storage.fallback import FallbackStorage

        setattr(req, "session", "session")
        setattr(req, "_messages", FallbackStorage(req))
        ma.lock_selected_accounts(req, User.objects.filter(pk=self.superuser.pk))
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active)

    def test_session_expires_at_24_hours_and_persists_across_requests(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 60 * 60 * 24)
        self.assertFalse(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)
        self.assertFalse(settings.SESSION_SAVE_EVERY_REQUEST)

        self.assertTrue(
            self.client.login(username="root_admin", password="StrongPassword123!")
        )
        session_key = self.client.cookies[settings.SESSION_COOKIE_NAME].value
        stored = Session.objects.get(session_key=session_key)
        remaining = (stored.expire_date - timezone.now()).total_seconds()
        self.assertGreater(remaining, 23 * 3600)
        self.assertLessEqual(remaining, 24 * 3600 + 60)

        # Repeated refreshes stay authenticated without re-login.
        for _ in range(2):
            resp = self.client.get("/admin/")
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.wsgi_request.user, self.superuser)

    def test_dev_secret_key_helper_persists_across_calls(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from config.settings import _load_or_create_dev_secret_key

        with TemporaryDirectory() as tmp:
            key_path = Path(tmp) / ".dev_secret_key"
            first = _load_or_create_dev_secret_key(key_path)
            second = _load_or_create_dev_secret_key(key_path)
            self.assertEqual(first, second)
            self.assertTrue(first.startswith("dev-"))
            self.assertEqual(key_path.stat().st_mode & 0o777, 0o600)
