from rest_framework import serializers
from .models import TelemetryReading


class TelemetryReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryReading
        fields = [
            'id', 'trip', 'timestamp', 'speed_kmh',
            'fuel_level_liters', 'latitude', 'longitude',
        ]
