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