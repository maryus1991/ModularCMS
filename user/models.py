from django.db import models
from django.contrib.auth.models import AbstractUser
from .manager import CustomUserManager

class User(AbstractUser):


    class TypeOfUser(models.TextChoices):


        MANAGER = "M", "مدیر"
        WRITER = "D", 'دپارتمان'
        INSPECTOR = "I", "بازرس"


    type_of_user = models.CharField(max_length=255, choices=TypeOfUser, default=TypeOfUser.WRITER , verbose_name="نوع  حساب")
    login_temp = models.PositiveSmallIntegerField(default=0, verbose_name="دفعات  ورود")

    department = models.ForeignKey(
        "department.Department",
        on_delete=models.CASCADE,
        related_name="users", null=True, blank=True,
        verbose_name="معاونت"
    )

    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربران'
        ordering = ('-pk',)

    def __str__(self):
        return f'{self.pk} - {self.get_full_name()} - {self.department} - {self.type_of_user} '

    objects = CustomUserManager()

    def lock_account(self):
        self.is_active = False
        self.save(update_fields=["is_active"])

    def unlock_account(self):
        self.is_active = True
        self.login_temp = 0
        self.save(update_fields=["is_active", "login_temp"])

    def increase_login_temp(self):
        type(self).objects.filter(pk=self.pk).update(login_temp=models.F("login_temp") + 1)
        self.refresh_from_db(fields=["login_temp"])

        if self.login_temp >= 3:
            self.lock_account()
