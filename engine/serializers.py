from rest_framework import serializers
from .models import TelemetryReading


class TelemetryReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryReading
        fields = [
            'id', 'trip', 'timestamp', 'speed_kmh',
            'fuel_level_liters', 'latitude', 'longitude',
        ]

from .models import Violation

class ViolationSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(source='trip.vehicle.plate_number', read_only=True)
    driver_name = serializers.CharField(source='trip.driver.full_name', read_only=True)

    class Meta:
        model = Violation
        fields = [
            'id', 'trip', 'reading', 'violation_type',
            'detected_at', 'detail', 'vehicle_plate', 'driver_name',
        ]
