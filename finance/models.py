from django.conf import settings
from django.db import models
from django.utils import timezone


class Wallet(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name="wallet",
        on_delete=models.CASCADE,
    )
    balance = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user} - {self.balance}"


class Transaction(models.Model):
    class Kind(models.TextChoices):
        PAYMENT = "payment", "دفع"
        TOPUP = "topup", "شحن"
        REFUND = "refund", "استرداد"

    class Status(models.TextChoices):
        SUCCESS = "ناجحة", "ناجحة"
        PENDING = "معلقة", "معلقة"
        REJECTED = "مرفوضة", "مرفوضة"
        REFUNDED = "مسترجعة", "مسترجعة"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="transactions",
        on_delete=models.CASCADE,
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    amount = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SUCCESS
    )
    line = models.ForeignKey(
        "transit.Line", null=True, blank=True, on_delete=models.SET_NULL)
    line_name = models.CharField(max_length=100, blank=True )    
    
    bus = models.ForeignKey(
        "transit.Bus", null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(default=timezone.now)

    @property
    def code(self):
        return f"TX-{self.id}"

    def __str__(self):
        return f"{self.code} ({self.status})"
    def save(self, *args, **kwargs):
        if self.line and not self.line_name:
            self.line_name = self.line.name
        super().save(*args, **kwargs)