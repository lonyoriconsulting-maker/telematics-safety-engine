import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from engine.models import Vehicle, Driver, TripLog


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def vehicle(db):
    return Vehicle.objects.create(
        plate_number="T123ABC",
        make_model="Toyota Hilux",
        fuel_tank_capacity_liters=80,
    )


@pytest.fixture
def driver(db):
    return Driver.objects.create(
        full_name="Juma Mwangi",
        license_number="DL-0001",
        phone_number="+255700000000",
    )


@pytest.fixture
def trip(db, vehicle, driver):
    return TripLog.objects.create(
        vehicle=vehicle,
        driver=driver,
        start_time=timezone.now(),
        start_odometer_km=1000,
    )
