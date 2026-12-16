from pathlib import Path
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .models import TelemetryReading, Violation, Driver, Vehicle
from .serializers import TelemetryReadingSerializer, ViolationSerializer
from .anomalies import run_all_checks
from .scoring import calculate_risk_score


class TelemetryIngestView(generics.ListCreateAPIView):
    queryset = TelemetryReading.objects.all()
    serializer_class = TelemetryReadingSerializer

    def perform_create(self, serializer):
        reading = serializer.save()
        run_all_checks(reading)


class ViolationListView(generics.ListAPIView):
    serializer_class = ViolationSerializer

    def get_queryset(self):
        qs = Violation.objects.select_related(
            'trip', 'trip__vehicle', 'trip__driver'
        ).order_by('-detected_at')
        trip_id = self.request.query_params.get('trip')
        vehicle_id = self.request.query_params.get('vehicle')
        v_type = self.request.query_params.get('type')
        if trip_id:
            qs = qs.filter(trip_id=trip_id)
        if vehicle_id:
            qs = qs.filter(trip__vehicle_id=vehicle_id)
        if v_type:
            qs = qs.filter(violation_type__iexact=v_type)
        return qs


class DriverRiskScoreView(APIView):
    def get(self, request, driver_id):
        driver = get_object_or_404(Driver, id=driver_id)
        violations = Violation.objects.filter(trip__driver=driver)
        result = calculate_risk_score(violations)
        result['driver_id'] = driver.id
        result['driver_name'] = driver.full_name
        return Response(result)


class VehicleRiskScoreView(APIView):
    def get(self, request, vehicle_id):
        vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        violations = Violation.objects.filter(trip__vehicle=vehicle)
        result = calculate_risk_score(violations)
        result['vehicle_id'] = vehicle.id
        result['plate_number'] = vehicle.plate_number
        return Response(result)

import csv
import io
from decimal import Decimal
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.http import HttpResponse
from rest_framework import status
from .models import TripLog
from .anomalies import check_trip_fuel_efficiency
from .brief import build_whatsapp_brief

class BulkCSVUploadView(APIView):
    def post(self, request):
        raw_csv = ""
        if "file" in request.FILES:
            raw_csv = request.FILES["file"].read().decode("utf-8-sig")
        elif isinstance(request.data, dict) and request.data.get("csv_text"):
            raw_csv = str(request.data["csv_text"])
        else:
            return Response({"error": "Provide a CSV 'file' upload or 'csv_text' field."}, status=status.HTTP_400_BAD_REQUEST)

        rows = list(csv.DictReader(io.StringIO(raw_csv.strip())))
        if not rows:
            return Response({"error": "CSV contains no data rows."}, status=status.HTTP_400_BAD_REQUEST)

        trips_touched = {}
        readings_created = 0
        violations_created = 0

        for idx, row in enumerate(rows, start=2):
            plate = (row.get("plate_number") or "").strip().upper()
            driver_name = (row.get("driver_name") or "Assigned Driver").strip()
            license_no = (row.get("license_number") or f"TZ-LIC-{plate}").strip()
            ts = parse_datetime((row.get("timestamp") or "").strip())
            if not plate or ts is None:
                return Response({"error": f"Row {idx}: valid plate_number and ISO timestamp required."}, status=status.HTTP_400_BAD_REQUEST)
            if timezone.is_naive(ts):
                ts = timezone.make_aware(ts, timezone.get_current_timezone())

            speed = Decimal(str(row.get("speed_kmh") or "0").strip())
            fuel = Decimal(str(row.get("fuel_level_liters") or "0").strip())
            odo_raw = (row.get("odometer_km") or "").strip()
            odo = Decimal(odo_raw) if odo_raw else None

            vehicle, _ = Vehicle.objects.get_or_create(
                plate_number=plate,
                defaults={"make_model": "Toyota Land Cruiser 70-Series", "fuel_tank_capacity_liters": Decimal("180.00")},
            )
            driver, _ = Driver.objects.get_or_create(
                license_number=license_no,
                defaults={"full_name": driver_name},
            )

            trip_key = (vehicle.id, ts.date().isoformat())
            if trip_key not in trips_touched:
                trip, _ = TripLog.objects.get_or_create(
                    vehicle=vehicle,
                    driver=driver,
                    start_time__date=ts.date(),
                    defaults={
                        "start_time": ts,
                        "start_odometer_km": odo if odo is not None else Decimal("0.00"),
                        "end_odometer_km": odo,
                        "end_time": ts,
                    },
                )
                trips_touched[trip_key] = trip
            else:
                trip = trips_touched[trip_key]

            if odo is not None:
                if trip.start_odometer_km == Decimal("0.00") or odo < trip.start_odometer_km:
                    trip.start_odometer_km = odo
                if trip.end_odometer_km is None or odo > trip.end_odometer_km:
                    trip.end_odometer_km = odo
            if trip.end_time is None or ts > trip.end_time:
                trip.end_time = ts
            trip.save()

            reading, created = TelemetryReading.objects.get_or_create(
                trip=trip, timestamp=ts,
                defaults={"speed_kmh": speed, "fuel_level_liters": fuel},
            )
            if created:
                readings_created += 1
                violations_created += len(run_all_checks(reading))

        for trip in trips_touched.values():
            if check_trip_fuel_efficiency(trip) is not None:
                violations_created += 1

        return Response({
            "readings_ingested": readings_created,
            "trips_processed": len(trips_touched),
            "violations_detected": violations_created,
            "brief": build_whatsapp_brief(),
        }, status=status.HTTP_201_CREATED)

class FleetWhatsAppBriefView(APIView):
    def get(self, request):
        return Response(build_whatsapp_brief())

def operator_dashboard(request):
    html = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    return HttpResponse(html)


import os
import hmac

class GpsTrackerWebhookView(APIView):
    def post(self, request):
        expected_token = os.getenv("TELEMATICS_WEBHOOK_TOKEN", "")
        if expected_token:
            provided = request.headers.get("X-Webhook-Token", "")
            if not hmac.compare_digest(provided, expected_token):
                return Response({"error": "Invalid webhook token"}, status=status.HTTP_403_FORBIDDEN)

        data = request.data if isinstance(request.data, dict) else {}
        plate = str(data.get("plate_number") or "").strip().upper()
        ts = parse_datetime(str(data.get("timestamp") or "").strip())
        if not plate or ts is None:
            return Response({"error": "plate_number and ISO timestamp required"}, status=status.HTTP_400_BAD_REQUEST)
        if timezone.is_naive(ts):
            ts = timezone.make_aware(ts, timezone.get_current_timezone())

        driver_name = str(data.get("driver_name") or "Assigned Driver").strip()
        license_no = str(data.get("license_number") or f"TZ-LIC-{plate}").strip()
        speed = Decimal(str(data.get("speed_kmh") or "0"))
        fuel = Decimal(str(data.get("fuel_level_liters") or "0"))
        lat = Decimal(str(data["latitude"])) if data.get("latitude") is not None else None
        lon = Decimal(str(data["longitude"])) if data.get("longitude") is not None else None

        vehicle, _ = Vehicle.objects.get_or_create(
            plate_number=plate,
            defaults={"make_model": "Toyota Land Cruiser 70-Series", "fuel_tank_capacity_liters": Decimal("180.00")},
        )
        driver, _ = Driver.objects.get_or_create(
            license_number=license_no,
            defaults={"full_name": driver_name},
        )
        trip, _ = TripLog.objects.get_or_create(
            vehicle=vehicle,
            driver=driver,
            start_time__date=ts.date(),
            defaults={"start_time": ts, "start_odometer_km": Decimal("0.00")},
        )

        reading, created = TelemetryReading.objects.get_or_create(
            trip=trip,
            timestamp=ts,
            defaults={"speed_kmh": speed, "fuel_level_liters": fuel, "latitude": lat, "longitude": lon},
        )
        if not created:
            return Response({"status": "duplicate_ignored", "reading_id": reading.id}, status=status.HTTP_200_OK)

        violations = run_all_checks(reading)
        return Response({
            "status": "ingested",
            "reading_id": reading.id,
            "violations_triggered": len(violations),
        }, status=status.HTTP_201_CREATED)
