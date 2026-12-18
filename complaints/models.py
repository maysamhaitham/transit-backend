from django.conf import settings
from django.db import models
from django.utils import timezone


class Complaint(models.Model):
    class Cat(models.TextChoices):
        FINANCIAL = "مالية", "مالية"
        GENERAL = "عامة", "عامة"

    class Status(models.TextChoices):
        PENDING = "قيد الانتظار", "قيد الانتظار"
        CLOSED = "مغلقة", "مغلقة"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="complaints",
        on_delete=models.CASCADE,
    )
    cat = models.CharField(max_length=20, choices=Cat.choices)
    type = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    line = models.ForeignKey("transit.Line", null=True, blank=True, on_delete=models.SET_NULL)
    bus = models.ForeignKey("transit.Bus", null=True, blank=True, on_delete=models.SET_NULL)
    driver = models.ForeignKey("transit.DriverProfile", null=True, blank=True, on_delete=models.SET_NULL)
    tx = models.ForeignKey(
        "finance.Transaction", null=True, blank=True,
        related_name="complaints", on_delete=models.SET_NULL,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    decision = models.CharField(max_length=20, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)

    @property
    def code(self):
        return f"CMP-{self.id}"

    def __str__(self):
        return f"{self.code} ({self.status})"