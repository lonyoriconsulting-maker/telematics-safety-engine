import pytest
from decimal import Decimal
from django.utils import timezone

from engine.models import TelemetryReading, Violation
from engine.anomalies import (
    check_speed_violation,
    check_fuel_siphoning,
    run_all_checks,
    SPEED_LIMIT_KMH,
    FUEL_DROP_THRESHOLD_LITERS,
    FUEL_DROP_WINDOW_MINUTES,
    STATIONARY_SPEED_THRESHOLD_KMH,
)

pytestmark = pytest.mark.django_db


def make_reading(trip, minutes_offset=0, **kwargs):
    defaults = dict(
        trip=trip,
        timestamp=timezone.now() + timezone.timedelta(minutes=minutes_offset),
        speed_kmh=Decimal("0"),
        fuel_level_liters=Decimal("50"),
    )
    defaults.update(kwargs)
    return TelemetryReading.objects.create(**defaults)


class TestSpeedViolation:
    def test_over_limit_flags(self, trip):
        reading = make_reading(trip, speed_kmh=SPEED_LIMIT_KMH + 1)
        v = check_speed_violation(reading)
        assert v is not None
        assert v.violation_type == Violation.ViolationType.SPEEDING

    def test_at_limit_does_not_flag(self, trip):
        reading = make_reading(trip, speed_kmh=SPEED_LIMIT_KMH)
        assert check_speed_violation(reading) is None

    def test_under_limit_does_not_flag(self, trip):
        reading = make_reading(trip, speed_kmh=Decimal("60"))
        assert check_speed_violation(reading) is None

    def test_violation_type_is_enum_value(self, trip):
        reading = make_reading(trip, speed_kmh=SPEED_LIMIT_KMH + 5)
        v = check_speed_violation(reading)
        assert v.violation_type == Violation.ViolationType.SPEEDING.value


class TestFuelSiphoning:
    def test_no_previous_reading_does_not_flag(self, trip):
        reading = make_reading(trip)
        assert check_fuel_siphoning(reading) is None

    def test_sharp_drop_while_stationary_flags(self, trip):
        make_reading(trip, minutes_offset=0, fuel_level_liters=Decimal("50"),
                      speed_kmh=Decimal("0"))
        reading = make_reading(
            trip, minutes_offset=5,
            fuel_level_liters=Decimal("50") - FUEL_DROP_THRESHOLD_LITERS,
            speed_kmh=STATIONARY_SPEED_THRESHOLD_KMH,
        )
        v = check_fuel_siphoning(reading)
        assert v is not None
        assert v.violation_type == Violation.ViolationType.FUEL_ANOMALY

    def test_drop_below_threshold_does_not_flag(self, trip):
        make_reading(trip, minutes_offset=0, fuel_level_liters=Decimal("50"))
        reading = make_reading(
            trip, minutes_offset=5,
            fuel_level_liters=Decimal("50") - (FUEL_DROP_THRESHOLD_LITERS - 1),
            speed_kmh=Decimal("0"),
        )
        assert check_fuel_siphoning(reading) is None

    def test_drop_outside_time_window_does_not_flag(self, trip):
        make_reading(trip, minutes_offset=0, fuel_level_liters=Decimal("50"))
        reading = make_reading(
            trip, minutes_offset=FUEL_DROP_WINDOW_MINUTES + 5,
            fuel_level_liters=Decimal("50") - FUEL_DROP_THRESHOLD_LITERS,
            speed_kmh=Decimal("0"),
        )
        assert check_fuel_siphoning(reading) is None

    def test_drop_while_moving_does_not_flag(self, trip):
        make_reading(trip, minutes_offset=0, fuel_level_liters=Decimal("50"))
        reading = make_reading(
            trip, minutes_offset=5,
            fuel_level_liters=Decimal("50") - FUEL_DROP_THRESHOLD_LITERS,
            speed_kmh=STATIONARY_SPEED_THRESHOLD_KMH + 20,
        )
        assert check_fuel_siphoning(reading) is None

    def test_fuel_increase_does_not_flag(self, trip):
        make_reading(trip, minutes_offset=0, fuel_level_liters=Decimal("50"))
        reading = make_reading(
            trip, minutes_offset=5,
            fuel_level_liters=Decimal("70"), speed_kmh=Decimal("0"),
        )
        assert check_fuel_siphoning(reading) is None


def test_run_all_checks_saves_multiple_violations(trip):
    make_reading(trip, minutes_offset=0, fuel_level_liters=Decimal("50"),
                  speed_kmh=Decimal("0"))
    reading = make_reading(
        trip, minutes_offset=5,
        fuel_level_liters=Decimal("50") - FUEL_DROP_THRESHOLD_LITERS,
        speed_kmh=SPEED_LIMIT_KMH + 10,
    )
    violations = run_all_checks(reading)
    types = {v.violation_type for v in violations}
    assert Violation.ViolationType.SPEEDING in types
    assert Violation.objects.filter(reading=reading).count() == len(violations)
