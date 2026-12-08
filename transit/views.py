from django.db import transaction
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Bus, DriverProfile, Line
from .serializers import LineListSerializer, LineSerializer, BusSerializer


def fresh_bus(pk):
    return BusSerializer(Bus.objects.select_related("line").get(pk=pk)).data


class LineViewSet(viewsets.ModelViewSet):
    queryset = Line.objects.all().order_by("id")
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["name"]
    filterset_fields = ["status"]

    def get_serializer_class(self):
        if self.action == "list":
            return LineListSerializer
        return LineSerializer


class BusViewSet(viewsets.ModelViewSet):
    serializer_class = BusSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["plate"]
    filterset_fields = ["status"]

    def get_queryset(self):
        qs = Bus.objects.select_related("line").order_by("id")
        line_id = self.request.query_params.get("line_id")
        if line_id:
            qs = qs.filter(line_id=line_id)
        return qs

    @action(detail=True, methods=["post"])
    def reassign(self, request, pk=None):
        broken = self.get_object()
        spare = get_object_or_404(Bus, pk=request.data.get("spare_bus_id"))
        transfer_driver = bool(request.data.get("transfer_driver", False))

        if spare.pk == broken.pk:
            return Response({"ok": False, "message": "اختاري حافلة بديلة مختلفة"}, status=400)
        if spare.status != Bus.Status.SPARE:
            return Response({"ok": False, "message": "الحافلة البديلة لازم تكون احتياطي"}, status=400)

        driver = DriverProfile.objects.filter(bus=broken).first()
        if transfer_driver and driver and DriverProfile.objects.filter(bus=spare).exists():
            return Response({"ok": False, "message": "الحافلة البديلة إلها سائق"}, status=400)

        with transaction.atomic():
            spare.line = broken.line
            spare.status = Bus.Status.ONLINE
            spare.save()

            broken.line = None
            broken.status = Bus.Status.BROKEN
            broken.save()

            if transfer_driver and driver:
                driver.bus = spare
                driver.save()

        return Response({"ok": True, "broken": fresh_bus(broken.pk), "spare": fresh_bus(spare.pk)})

    @action(detail=False, methods=["post"], url_path="dispatch-extra")
    def dispatch_extra(self, request):
        line = get_object_or_404(Line, pk=request.data.get("line_id"))
        bus = get_object_or_404(Bus, pk=request.data.get("bus_id"))
        driver = None
        if request.data.get("driver_id") is not None:
            driver = get_object_or_404(DriverProfile, pk=request.data.get("driver_id"))

        if bus.status == Bus.Status.BROKEN:
            return Response({"ok": False, "message": "الحافلة معطلة"}, status=400)

        current = DriverProfile.objects.filter(bus=bus).first()
        if driver and current and current.pk != driver.pk:
            return Response({"ok": False, "message": "هذه الحافلة مرتبطة بسائق آخر"}, status=400)

        with transaction.atomic():
            bus.line = line
            bus.status = Bus.Status.ONLINE
            bus.save()
            if driver:
                driver.bus = bus
                driver.save()

        return Response({"ok": True, "bus": fresh_bus(bus.pk)})