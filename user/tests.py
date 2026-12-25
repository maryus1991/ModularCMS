from django.contrib.admin import site as admin_site
from django.contrib.auth.models import Permission
from django.test import RequestFactory, TestCase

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
