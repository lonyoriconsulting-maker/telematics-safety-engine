import pytest
from django.utils import timezone

from engine.models import TelemetryReading, Violation

pytestmark = pytest.mark.django_db


def test_vehicle_str(vehicle):
    assert str(vehicle) == "T123ABC"


def test_driver_str(driver):
    assert str(driver) == "Juma Mwangi"


def test_triplog_str(trip):
    assert str(trip).startswith(str(trip.vehicle))


def test_telemetryreading_ordering(trip):
    later = TelemetryReading.objects.create(
        trip=trip, timestamp=timezone.now(),
        speed_kmh=40, fuel_level_liters=50,
    )
    earlier = TelemetryReading.objects.create(
        trip=trip, timestamp=timezone.now() - timezone.timedelta(hours=1),
        speed_kmh=30, fuel_level_liters=55,
    )
    readings = list(trip.readings.all())
    assert readings == [earlier, later]


def test_violation_str(trip):
    v = Violation.objects.create(
        trip=trip,
        violation_type=Violation.ViolationType.SPEEDING,
        detail="test",
    )
    assert "SPEEDING" in str(v)
