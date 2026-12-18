from django.db import models
from django.conf import settings

class Line(models.Model):
    class Status(models.TextChoices):
        PUBLISHED = "منشور", "منشور"
        DRAFT = "مسودة", "مسودة"

    name = models.CharField(max_length=100)
    fare = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    path = models.JSONField(default=list, blank=True)  # [[lat, lng], ...]

    def __str__(self):
        return self.name


class Stop(models.Model):
    line = models.ForeignKey(Line, related_name="stops", on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    lat = models.FloatField()
    lng = models.FloatField()
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.name} ({self.line.name})"
class Bus(models.Model):
    class Status(models.TextChoices):
        ONLINE = "أونلاين", "أونلاين"
        BROKEN = "معطل", "معطل"
        SPARE = "احتياطي", "احتياطي"
        MAINTENANCE = "قيد الصيانة" , "قيد الصيانة"

    plate = models.CharField(max_length=20, unique=True)
    seats = models.PositiveIntegerField()
    line = models.ForeignKey(
        Line, null=True, blank=True,
        related_name="buses", on_delete=models.SET_NULL,
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SPARE
    )

    def __str__(self):
        return self.plate


class DriverProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    license_number = models.CharField(max_length=50)
    license_expiry = models.DateField()
    bus = models.OneToOneField(
        Bus, null=True, blank=True,
        related_name="driver", on_delete=models.SET_NULL,
    )
    is_online = models.BooleanField(default=False)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    speed = models.FloatField(default=0)
    heading = models.FloatField(default=0)
    last_update = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username  