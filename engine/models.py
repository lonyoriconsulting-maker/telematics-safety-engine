from django.db import models


class Vehicle(models.Model):
    plate_number = models.CharField(max_length=20, unique=True)
    make_model = models.CharField(max_length=100)
    fuel_tank_capacity_liters = models.DecimalField(max_digits=6, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.plate_number


class Driver(models.Model):
    full_name = models.CharField(max_length=150)
    license_number = models.CharField(max_length=50, unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name


class TripLog(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='trips')
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='trips')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    start_odometer_km = models.DecimalField(max_digits=10, decimal_places=2)
    end_odometer_km = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.vehicle} - {self.start_time:%Y-%m-%d %H:%M}"


class TelemetryReading(models.Model):
    trip = models.ForeignKey(TripLog, on_delete=models.CASCADE, related_name='readings')
    timestamp = models.DateTimeField()
    speed_kmh = models.DecimalField(max_digits=5, decimal_places=2)
    fuel_level_liters = models.DecimalField(max_digits=6, decimal_places=2)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta:
        ordering = ['timestamp']
        constraints = [
            models.UniqueConstraint(fields=['trip', 'timestamp'], name='uniq_trip_timestamp')
        ]

    def __str__(self):
        return f"{self.trip.vehicle} @ {self.timestamp:%H:%M:%S}"


class Violation(models.Model):
    class ViolationType(models.TextChoices):
        SPEEDING = 'SPEEDING', 'Speeding'
        FUEL_ANOMALY = 'FUEL_ANOMALY', 'Fuel Anomaly'

    trip = models.ForeignKey(TripLog, on_delete=models.CASCADE, related_name='violations')
    reading = models.ForeignKey(TelemetryReading, on_delete=models.SET_NULL, null=True, blank=True)
    violation_type = models.CharField(max_length=20, choices=ViolationType.choices)
    detected_at = models.DateTimeField(auto_now_add=True)
    detail = models.TextField(blank=True)

    def __str__(self):
        return f"{self.violation_type} - {self.trip}"