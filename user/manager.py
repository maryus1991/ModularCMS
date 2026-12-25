from django.contrib.auth.models import UserManager


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):

        extra_fields.setdefault("type_of_user", self.model.TypeOfUser.MANAGER)

        return super().create_superuser(username, email, password, **extra_fields)

    def managers(self):
        return self.filter(type_of_user=self.model.TypeOfUser.MANAGER)

    def writers(self):
        return self.filter(type_of_user=self.model.TypeOfUser.WRITER)

    def inspectors(self):
        return self.filter(type_of_user=self.model.TypeOfUser.INSPECTOR)

    def active_users(self):
        return self.filter(is_active=True)

    def locked_accounts(self):
        return self.filter(is_active=False, login_temp__gte=3)





