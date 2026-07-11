from .models import Violation

VIOLATION_WEIGHTS = {
    Violation.ViolationType.SPEEDING: 10,
    Violation.ViolationType.FUEL_ANOMALY: 15,
}

DEFAULT_WEIGHT = 5


def calculate_risk_score(violations_qs):
    """
    Takes a Violation queryset and returns a risk score breakdown.
    Score is weighted-sum of violations, capped at 100.
    """
    counts = {}
    total = 0

    for v in violations_qs:
        counts[v.violation_type] = counts.get(v.violation_type, 0) + 1
        total += VIOLATION_WEIGHTS.get(v.violation_type, DEFAULT_WEIGHT)

    score = min(total, 100)

    if score >= 70:
        level = 'HIGH'
    elif score >= 30:
        level = 'MEDIUM'
    else:
        level = 'LOW'

    return {
        'score': score,
        'risk_level': level,
        'total_violations': sum(counts.values()),
        'violation_breakdown': counts,
    }