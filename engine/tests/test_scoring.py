import pytest
from engine.models import Violation
from engine.scoring import calculate_risk_score, VIOLATION_WEIGHTS

pytestmark = pytest.mark.django_db


def make_violation(trip, v_type):
    return Violation.objects.create(trip=trip, violation_type=v_type, detail="test")


class TestCalculateRiskScore:
    def test_no_violations_returns_zero_low(self, trip):
        result = calculate_risk_score(Violation.objects.none())
        assert result['score'] == 0
        assert result['risk_level'] == 'LOW'
        assert result['total_violations'] == 0
        assert result['violation_breakdown'] == {}

    def test_single_speeding_violation_weight(self, trip):
        make_violation(trip, Violation.ViolationType.SPEEDING)
        qs = Violation.objects.filter(trip=trip)
        result = calculate_risk_score(qs)
        assert result['score'] == VIOLATION_WEIGHTS[Violation.ViolationType.SPEEDING]
        assert result['total_violations'] == 1

    def test_single_fuel_anomaly_weight(self, trip):
        make_violation(trip, Violation.ViolationType.FUEL_ANOMALY)
        qs = Violation.objects.filter(trip=trip)
        result = calculate_risk_score(qs)
        assert result['score'] == VIOLATION_WEIGHTS[Violation.ViolationType.FUEL_ANOMALY]

    def test_mixed_violations_sum_weights(self, trip):
        make_violation(trip, Violation.ViolationType.SPEEDING)
        make_violation(trip, Violation.ViolationType.FUEL_ANOMALY)
        make_violation(trip, Violation.ViolationType.SPEEDING)
        qs = Violation.objects.filter(trip=trip)
        result = calculate_risk_score(qs)
        expected = (
            2 * VIOLATION_WEIGHTS[Violation.ViolationType.SPEEDING]
            + VIOLATION_WEIGHTS[Violation.ViolationType.FUEL_ANOMALY]
        )
        assert result['score'] == expected
        assert result['total_violations'] == 3

    def test_score_caps_at_100(self, trip):
        for _ in range(10):
            make_violation(trip, Violation.ViolationType.FUEL_ANOMALY)
        qs = Violation.objects.filter(trip=trip)
        assert calculate_risk_score(qs)['score'] == 100

    def test_risk_level_low(self, trip):
        make_violation(trip, Violation.ViolationType.SPEEDING)
        make_violation(trip, Violation.ViolationType.SPEEDING)
        qs = Violation.objects.filter(trip=trip)
        assert calculate_risk_score(qs)['risk_level'] == 'LOW'

    def test_risk_level_medium(self, trip):
        for _ in range(3):
            make_violation(trip, Violation.ViolationType.SPEEDING)
        qs = Violation.objects.filter(trip=trip)
        assert calculate_risk_score(qs)['risk_level'] == 'MEDIUM'

    def test_risk_level_high(self, trip):
        for _ in range(5):
            make_violation(trip, Violation.ViolationType.FUEL_ANOMALY)
        qs = Violation.objects.filter(trip=trip)
        assert calculate_risk_score(qs)['risk_level'] == 'HIGH'
