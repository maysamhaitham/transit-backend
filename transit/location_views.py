from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from accounts.permissions import IsDriver

from .models import DriverProfile


def get_driver(request):
    return DriverProfile.objects.filter(user=request.user).first()


def to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


@api_view(["POST"])
@permission_classes([IsDriver])
def update_location(request):
    driver = get_driver(request)
    if driver is None:
        return Response({"ok": False, "message": "هذا الحساب مو حساب سائق"}, status=403)

    lat = to_float(request.data.get("lat"), None)
    lng = to_float(request.data.get("lng"), None)
    if lat is None or lng is None or not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return Response({"ok": False, "message": "lat و lng لازم يكونوا أرقام صحيحة"}, status=400)

    driver.lat = lat
    driver.lng = lng
    driver.speed = to_float(request.data.get("speed"))
    driver.heading = to_float(request.data.get("heading"))
    driver.last_update = timezone.now()
    driver.is_online = True
    driver.save()
    return Response({"ok": True, "status": "أونلاين"})


@api_view(["POST"])
@permission_classes([IsDriver])
def go_offline(request):
    driver = get_driver(request)
    if driver is None:
        return Response({"ok": False, "message": "هذا الحساب مو حساب سائق"}, status=403)
    driver.is_online = False
    driver.save()
    return Response({"ok": True, "status": "أوفلاين"})