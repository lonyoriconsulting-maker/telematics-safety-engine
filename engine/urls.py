from django.urls import path
from .views import (
    TelemetryIngestView,
    ViolationListView,
    DriverRiskScoreView,
    VehicleRiskScoreView,
    BulkCSVUploadView,
    FleetWhatsAppBriefView,
    GpsTrackerWebhookView,
)

urlpatterns = [
    path('telemetry/', TelemetryIngestView.as_view(), name='telemetry-ingest'),
    path('violations/', ViolationListView.as_view(), name='violation-list'),
    path('drivers/<int:driver_id>/risk-score/', DriverRiskScoreView.as_view(), name='driver-risk-score'),
    path('vehicles/<int:vehicle_id>/risk-score/', VehicleRiskScoreView.as_view(), name='vehicle-risk-score'),
    path('telemetry/bulk-csv/', BulkCSVUploadView.as_view(), name='telemetry-bulk-csv'),
    path('fleet/whatsapp-brief/', FleetWhatsAppBriefView.as_view(), name='fleet-whatsapp-brief'),
    path('telemetry/webhook/', GpsTrackerWebhookView.as_view(), name='telemetry-webhook'),
]