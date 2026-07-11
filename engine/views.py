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
