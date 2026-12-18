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
    def validate_fare(self, value):
        if value <= 0:
            raise serializers.ValidationError("التعرفة لازم تكون أكبر من 0")
        return value

    def validate(self, attrs):
        if self.instance is None or "stops" in attrs:
            stops = attrs.get("stops", [])
            if self.instance is None and len(stops) < 2:
                raise serializers.ValidationError(
                    {"stops": "لازم محطتين على الأقل لنشر الخط"}
                )
            if "stops" in attrs and len(stops) < 2 and attrs.get("status", getattr(self.instance, "status", None)) == Line.Status.PUBLISHED:
                raise serializers.ValidationError(
                    {"stops": "لازم محطتين على الأقل لنشر الخط"}
                )
        return attrs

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
    def validate_seats(self, value):
        if value < 10:
            raise serializers.ValidationError("سعة الحافلة لازم تكون 10 مقاعد أو أكثر")
        return value