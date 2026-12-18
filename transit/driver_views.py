from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .driver_serializers import DriverCreateSerializer, driver_to_dict
from .models import Bus, DriverProfile, Line


class DriverViewSet(viewsets.ViewSet):

    def list(self, request):
        qs = DriverProfile.objects.select_related("user", "bus__line").order_by("id")

        search = request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(user__first_name__icontains=search)
                | Q(user__phone__icontains=search)
                | Q(user__username__icontains=search)
            )

        status = request.query_params.get("status")
        if status == "أونلاين":
            qs = qs.filter(is_online=True)
        elif status == "أوفلاين":
            qs = qs.filter(is_online=False)

        return Response([driver_to_dict(d) for d in qs])

    def create(self, request):
        s = DriverCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        profile, temp_password = s.create(s.validated_data)
        return Response(
            {
                "ok": True,
                "driver": {
                    "id": profile.id,
                    "user": profile.user.username,
                    "temp_password": temp_password, 
                    "status": "أوفلاين",
                },
            },
            status=201,
        )

    @action(detail=True, methods=["patch"])
    def transfer(self, request, pk=None):
        profile = get_object_or_404(DriverProfile, pk=pk)
        bus_id = request.data.get("bus_id")
        line_id = request.data.get("line_id")

        with transaction.atomic():
            if bus_id is None:
                profile.bus = None  
            else:
                bus = get_object_or_404(Bus, pk=bus_id)
                if bus.status in (Bus.Status.BROKEN, Bus.Status.MAINTENANCE):
                    return Response(
                        {"ok": False, "message": "هذه الحافلة معطلة أو قيد الصيانة"},
                        status=400,
                    )
                other = (
                    DriverProfile.objects.filter(bus=bus)
                    .exclude(pk=profile.pk)
                    .first()
                )
                if other:
                    return Response(
                        {"ok": False, "message": "هذه الحافلة مرتبطة بسائق آخر"},
                        status=400,
                    )
                if line_id is not None:
                    bus.line = get_object_or_404(Line, pk=line_id)
                    bus.save()
                profile.bus = bus
            profile.save()

        return Response({"ok": True, "driver": driver_to_dict(profile)})

    def destroy(self, request, pk=None):
        profile = get_object_or_404(DriverProfile, pk=pk)
        profile.user.delete()  
        return Response({"ok": True})