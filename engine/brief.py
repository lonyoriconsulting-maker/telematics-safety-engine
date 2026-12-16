import re
from django.utils import timezone
from .models import Vehicle, Violation
from .scoring import calculate_risk_score
from .anomalies import DIESEL_PRICE_TZS_PER_LITER


def build_whatsapp_brief() -> dict:
    vehicles = list(Vehicle.objects.all().order_by("plate_number"))
    all_violations = Violation.objects.select_related("trip__vehicle", "trip__driver").all()
    fuel_v = [v for v in all_violations if v.violation_type == Violation.ViolationType.FUEL_ANOMALY]
    speed_v = [v for v in all_violations if v.violation_type == Violation.ViolationType.SPEEDING]

    est_liters = 0.0
    for fv in fuel_v:
        m_ex = re.search(r"est\.\s*([\d.]+)L", fv.detail)
        m_dr = re.search(r"Fuel dropped\s*([\d.]+)L", fv.detail)
        if m_ex:
            est_liters += float(m_ex.group(1))
        elif m_dr:
            est_liters += float(m_dr.group(1))

    est_loss_tzs = int(round(est_liters * DIESEL_PRICE_TZS_PER_LITER))
    scored = []
    for veh in vehicles:
        sc = calculate_risk_score(Violation.objects.filter(trip__vehicle=veh))
        scored.append({
            "vehicle_id": veh.id,
            "plate_number": veh.plate_number,
            "make_model": veh.make_model,
            "score": sc["score"],
            "risk_level": sc["risk_level"],
            "total_violations": sc["total_violations"],
        })
    scored.sort(key=lambda x: (-x["score"], x["plate_number"]))

    today_str = timezone.now().strftime("%Y-%m-%d")
    lines = [
        f"*LERO CRUISER WATCH — FLEET RISK & FUEL BRIEF ({today_str})*",
        f"Vehicles Monitored: {len(scored)} | Total Alerts: {all_violations.count()}",
        f"Fuel Anomalies: {len(fuel_v)} | Speeding Alerts: {len(speed_v)}",
        f"Est. Preventable Diesel Loss: *{est_liters:.1f} L (TZS {est_loss_tzs:,})*",
        "",
        "*VEHICLE RISK SCORECARD:*",
    ]
    if not scored:
        lines.append("• No vehicles logged yet. Upload a trip CSV to begin.")
    else:
        for sv in scored:
            lines.append(
                f"• `{sv['plate_number']}` ({sv['make_model']}): *{sv['risk_level']} RISK* ({sv['score']}/100, {sv['total_violations']} alerts)"
            )
    if fuel_v:
        lines.extend(["", "*LATEST FUEL ALERTS:*"])
        for fv in fuel_v[:5]:
            lines.append(f"• `{fv.trip.vehicle.plate_number}` ({fv.trip.driver.full_name}): {fv.detail}")

    return {
        "date": today_str,
        "vehicles_count": len(scored),
        "fuel_anomalies_count": len(fuel_v),
        "speeding_count": len(speed_v),
        "estimated_fuel_loss_liters": round(est_liters, 1),
        "estimated_fuel_loss_tzs": est_loss_tzs,
        "vehicles": scored,
        "whatsapp_text": "\n".join(lines),
    }
