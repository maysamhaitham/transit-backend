import secrets
import string
import re
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from .models import Bus, DriverProfile

User = get_user_model()


def driver_to_dict(d):
    bus = d.bus
    return {
        "id": d.id,
        "name": d.user.get_full_name() or d.user.username,
        "phone": d.user.phone,
        "licenseNumber": d.license_number,
        "licenseExpiry": d.license_expiry.isoformat(),
        "user": d.user.username,
        "line": bus.line.name if bus and bus.line else None,
        "bus": bus.plate if bus else None,
        "status": "أونلاين" if d.is_online else "أوفلاين",
    }


class DriverCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20)
    def validate_phone(self, value):
        if not re.fullmatch(r"09\d{8}", value):
            raise serializers.ValidationError("رقم الهاتف لازم يكون سوري بالشكل 09xxxxxxxx")
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("رقم الهاتف مستخدم مسبقاً")
        return value
    def validate_licenseExpiry(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("شهادة السواقة منتهية")
        return value
    licenseNumber = serializers.CharField(max_length=50)
    licenseExpiry = serializers.DateField()
    busId = serializers.PrimaryKeyRelatedField(
        queryset=Bus.objects.all(), required=False, allow_null=True
    )
    line = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate_busId(self, bus):
        if bus is None:
            return bus
        if bus.status in (Bus.Status.BROKEN, Bus.Status.MAINTENANCE):
            raise serializers.ValidationError("هذه الحافلة معطلة أو قيد الصيانة")
        if DriverProfile.objects.filter(bus=bus).exists():
            raise serializers.ValidationError("هذه الحافلة مرتبطة بسائق آخر")
        return bus

    @transaction.atomic
    def create(self, data):
        alphabet = string.ascii_uppercase + string.digits
        temp_password = "Ms-" + "".join(secrets.choice(alphabet) for _ in range(5))

        user = User(
            username="tmp-" + secrets.token_hex(6),
            first_name=data["name"],
            phone=data["phone"],
            role=User.Role.DRIVER,
        )
        user.set_password(temp_password)  # بتتخزن مشفّرة
        user.save()

        profile = DriverProfile.objects.create(
            user=user,
            license_number=data["licenseNumber"],
            license_expiry=data["licenseExpiry"],
            bus=data.get("busId"),
        )
        user.username = f"driver.{profile.id}.{secrets.randbelow(900) + 100}"
        user.save()
        return profile, temp_password