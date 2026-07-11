"""
Module 3: Anomaly detection logic.

Plain functions that take a TelemetryReading and return a Violation
(unsaved or saved) if an anomaly is detected, else None.
"""
from decimal import Decimal
from .models import TelemetryReading, Violation

# --- Thresholds (tune later based on real data) ---
SPEED_LIMIT_KMH = Decimal("80")

# Fuel siphoning: a fast, large fuel drop while the vehicle is
# stationary (or near-stationary) is treated as suspicious.
# Legit refueling is an INCREASE, so drops are the only concern here.
FUEL_DROP_THRESHOLD_LITERS = Decimal("10")   # min drop to flag
FUEL_DROP_WINDOW_MINUTES = 10                # within this time gap
STATIONARY_SPEED_THRESHOLD_KMH = Decimal("5")  # "parked" cutoff


def check_speed_violation(reading: TelemetryReading) -> Violation | None:
    """Flag a reading if speed exceeds the legal threshold."""
    if reading.speed_kmh > SPEED_LIMIT_KMH:
        return Violation(
            trip=reading.trip,
            reading=reading,
            violation_type=Violation.ViolationType.SPEEDING,
            detail=(
                f"Speed {reading.speed_kmh} km/h exceeds "
                f"{SPEED_LIMIT_KMH} km/h limit."
            ),
        )
    return None


def check_fuel_siphoning(reading: TelemetryReading) -> Violation | None:
    """
    Flag a reading if fuel level dropped sharply since the previous
    reading on the same trip, within a short time window, while the
    vehicle was stationary or near-stationary.
    """
    previous = (
        TelemetryReading.objects
        .filter(trip=reading.trip, timestamp__lt=reading.timestamp)
        .order_by("-timestamp")
        .first()
    )
    if previous is None:
        return None

    fuel_drop = previous.fuel_level_liters - reading.fuel_level_liters
    if fuel_drop <= 0:
        return None  # fuel level rose or stayed same (refuel or normal)

    time_gap = reading.timestamp - previous.timestamp
    time_gap_minutes = time_gap.total_seconds() / 60

    is_stationary = reading.speed_kmh <= STATIONARY_SPEED_THRESHOLD_KMH

    if (
        fuel_drop >= FUEL_DROP_THRESHOLD_LITERS
        and time_gap_minutes <= FUEL_DROP_WINDOW_MINUTES
        and is_stationary
    ):
        return Violation(
            trip=reading.trip,
            reading=reading,
            violation_type=Violation.ViolationType.FUEL_ANOMALY,
            detail=(
                f"Fuel dropped {fuel_drop}L in {time_gap_minutes:.1f} min "
                f"while stationary (speed {reading.speed_kmh} km/h)."
            ),
        )
    return None


def run_all_checks(reading: TelemetryReading) -> list[Violation]:
    """Run every anomaly check against a reading; return saved Violations."""
    violations = []
    for check_fn in (check_speed_violation, check_fuel_siphoning):
        v = check_fn(reading)
        if v is not None:
            v.save()
            violations.append(v)
    return violations
