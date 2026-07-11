from django.urls import path
from .views import TelemetryIngestView, ViolationListView

urlpatterns = [
    path('telemetry/', TelemetryIngestView.as_view(), name='telemetry-ingest'),
    path('violations/', ViolationListView.as_view(), name='violation-list'),
]
