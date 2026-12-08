from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = "super_admin", "مدير"
        DRIVER = "driver", "سائق"
        PASSENGER = "passenger", "راكب"

    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.PASSENGER
    )
    phone = models.CharField(max_length=20, blank=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.SUPER_ADMIN
        super().save(*args, **kwargs)