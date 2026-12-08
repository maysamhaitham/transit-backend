from django.db import transaction
from rest_framework import serializers
from .models import Line, Stop, Bus


class StopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stop
        fields = ["id", "name", "lat", "lng", "order"]


class LineListSerializer(serializers.ModelSerializer):
    stopsCount = serializers.SerializerMethodField()
    busesCount = serializers.SerializerMethodField()

    class Meta:
        model = Line
        fields = ["id", "name", "fare", "stopsCount", "busesCount", "status"]

    def get_stopsCount(self, obj):
        return obj.stops.count()

    def get_busesCount(self, obj):
        return obj.buses.count()


class LineSerializer(serializers.ModelSerializer):
    stops = StopSerializer(many=True, required=False)

    class Meta:
        model = Line
        fields = ["id", "name", "fare", "status", "path", "stops"]

    @transaction.atomic
    def create(self, validated_data):
        stops = validated_data.pop("stops", [])
        line = Line.objects.create(**validated_data)
        for s in stops:
            Stop.objects.create(line=line, **s)
        return line

    @transaction.atomic
    def update(self, instance, validated_data):
        stops = validated_data.pop("stops", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if stops is not None:
            instance.stops.all().delete()
            for s in stops:
                Stop.objects.create(line=instance, **s)
        return instance


class BusSerializer(serializers.ModelSerializer):
    line = serializers.SerializerMethodField()
    line_id = serializers.PrimaryKeyRelatedField(
        source="line", queryset=Line.objects.all(),
        write_only=True, required=False, allow_null=True,
    )
    driver = serializers.SerializerMethodField()

    class Meta:
        model = Bus
        fields = ["id", "plate", "seats", "line", "line_id", "driver", "status"]

    def get_line(self, obj):
        return obj.line.name if obj.line else None

    def get_driver(self, obj):
        d = getattr(obj, "driver", None)
        if d is None:
            return None
        return d.user.get_full_name() or d.user.username