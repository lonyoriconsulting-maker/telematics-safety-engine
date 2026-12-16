import pytest
from decimal import Decimal
from django.utils import timezone
from engine.models import Vehicle, Driver, TripLog, TelemetryReading, Violation
from engine.anomalies import check_trip_fuel_efficiency

@pytest.mark.django_db
def test_trip_fuel_efficiency_flags_low_kml():
    v = Vehicle.objects.create(plate_number="TZ 701 AAA", make_model="Land Cruiser 70", fuel_tank_capacity_liters=Decimal("180"))
    d = Driver.objects.create(full_name="Musa K", license_number="LIC-701")
    now = timezone.now()
    trip = TripLog.objects.create(
        vehicle=v, driver=d, start_time=now,
        start_odometer_km=Decimal("1000.00"), end_odometer_km=Decimal("1200.00")
    )
    TelemetryReading.objects.create(trip=trip, timestamp=now, speed_kmh=Decimal("65"), fuel_level_liters=Decimal("160"))
    TelemetryReading.objects.create(trip=trip, timestamp=now + timezone.timedelta(hours=3), speed_kmh=Decimal("60"), fuel_level_liters=Decimal("95"))
    viol = check_trip_fuel_efficiency(trip)
    assert viol is not None
    assert viol.violation_type == Violation.ViolationType.FUEL_ANOMALY

@pytest.mark.django_db
def test_trip_fuel_efficiency_normal_bush_range_passes():
    v = Vehicle.objects.create(plate_number="TZ 702 BBB", make_model="Land Cruiser 70", fuel_tank_capacity_liters=Decimal("180"))
    d = Driver.objects.create(full_name="Peter M", license_number="LIC-702")
    now = timezone.now()
    trip = TripLog.objects.create(
        vehicle=v, driver=d, start_time=now,
        start_odometer_km=Decimal("2000.00"), end_odometer_km=Decimal("2335.00")
    )
    TelemetryReading.objects.create(trip=trip, timestamp=now, speed_kmh=Decimal("65"), fuel_level_liters=Decimal("160"))
    TelemetryReading.objects.create(trip=trip, timestamp=now + timezone.timedelta(hours=5), speed_kmh=Decimal("62"), fuel_level_liters=Decimal("106"))
    assert check_trip_fuel_efficiency(trip) is None

@pytest.mark.django_db
def test_bulk_csv_upload_and_whatsapp_brief(api_client):
    csv_payload = "\n".join([
        "plate_number,driver_name,license_number,timestamp,speed_kmh,fuel_level_liters,odometer_km",
        "TZ 819 EKP,Baraka Massawe,TZ-LIC-2088,2026-12-16T08:00:00Z,72,150,84100",
        "TZ 819 EKP,Baraka Massawe,TZ-LIC-2088,2026-12-16T08:06:00Z,0,126,84100",
        "TZ 819 EKP,Baraka Massawe,TZ-LIC-2088,2026-12-16T12:00:00Z,94,95,84260",
    ])
    resp = api_client.post("/api/telemetry/bulk-csv/", {"csv_text": csv_payload}, format="json")
    assert resp.status_code == 201
    assert resp.data["readings_ingested"] == 3
    assert resp.data["violations_detected"] >= 2
    assert "TZ 819 EKP" in resp.data["brief"]["whatsapp_text"]

    brief_resp = api_client.get("/api/fleet/whatsapp-brief/")
    assert brief_resp.status_code == 200
    assert "LERO CRUISER WATCH" in brief_resp.data["whatsapp_text"]

@pytest.mark.django_db
def test_operator_dashboard_renders(client):
    resp = client.get("/")
    assert resp.status_code == 200


@pytest.mark.django_db
def test_gps_webhook_idempotency_and_token(api_client, monkeypatch):
    monkeypatch.setenv("TELEMATICS_WEBHOOK_TOKEN", "lero-secret-2026")
    payload = {
        "plate_number": "TZ 999 ZZZ",
        "driver_name": "Hassan J",
        "timestamp": "2026-12-16T09:00:00Z",
        "speed_kmh": "95.0",
        "fuel_level_liters": "140.0",
    }
    bad = api_client.post("/api/telemetry/webhook/", payload, format="json", HTTP_X_WEBHOOK_TOKEN="wrong")
    assert bad.status_code == 403

    r1 = api_client.post("/api/telemetry/webhook/", payload, format="json", HTTP_X_WEBHOOK_TOKEN="lero-secret-2026")
    assert r1.status_code == 201
    assert r1.data["violations_triggered"] == 1

    r2 = api_client.post("/api/telemetry/webhook/", payload, format="json", HTTP_X_WEBHOOK_TOKEN="lero-secret-2026")
    assert r2.status_code == 200
    assert r2.data["status"] == "duplicate_ignored"
