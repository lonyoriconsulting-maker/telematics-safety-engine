import pytest
from django.utils import timezone
from django.urls import reverse

from engine.models import Violation

pytestmark = pytest.mark.django_db


def test_telemetry_ingest_creates_reading_and_runs_checks(api_client, trip):
    url = reverse("telemetry-ingest")
    payload = {
        "trip": trip.id,
        "timestamp": timezone.now().isoformat(),
        "speed_kmh": "120.00",
        "fuel_level_liters": "50.00",
    }
    response = api_client.post(url, payload, format="json")
    assert response.status_code == 201
    assert Violation.objects.filter(trip=trip, violation_type="SPEEDING").exists()


def test_violation_list_filters_by_vehicle(api_client, trip):
    Violation.objects.create(
        trip=trip, violation_type=Violation.ViolationType.SPEEDING, detail="x"
    )
    url = reverse("violation-list")
    response = api_client.get(url, {"vehicle": trip.vehicle.id})
    assert response.status_code == 200
    assert len(response.data) == 1


def test_violation_list_filters_by_type(api_client, trip):
    Violation.objects.create(
        trip=trip, violation_type=Violation.ViolationType.FUEL_ANOMALY, detail="x"
    )
    url = reverse("violation-list")
    response = api_client.get(url, {"type": "speeding"})
    assert response.status_code == 200
    assert len(response.data) == 0
