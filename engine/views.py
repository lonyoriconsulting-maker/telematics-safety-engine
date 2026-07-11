from rest_framework import generics
from .models import TelemetryReading
from .serializers import TelemetryReadingSerializer


from .anomalies import run_all_checks


class TelemetryIngestView(generics.ListCreateAPIView):
    queryset = TelemetryReading.objects.all()
    serializer_class = TelemetryReadingSerializer

    def perform_create(self, serializer):
        reading = serializer.save()
        run_all_checks(reading)

from .models import Violation
from .serializers import ViolationSerializer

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
