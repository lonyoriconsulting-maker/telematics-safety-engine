from rest_framework import generics
from .models import TelemetryReading
from .serializers import TelemetryReadingSerializer


class TelemetryIngestView(generics.ListCreateAPIView):
    queryset = TelemetryReading.objects.all()
    serializer_class = TelemetryReadingSerializer
