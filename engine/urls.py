from django.urls import path
from .views import (
    TelemetryIngestView,
    ViolationListView,
    DriverRiskScoreView,
    VehicleRiskScoreView,
)

urlpatterns = [
    path('telemetry/', TelemetryIngestView.as_view(), name='telemetry-ingest'),
    path('violations/', ViolationListView.as_view(), name='violation-list'),
    path('drivers/<int:driver_id>/risk-score/', DriverRiskScoreView.as_view(), name='driver-risk-score'),
    path('vehicles/<int:vehicle_id>/risk-score/', VehicleRiskScoreView.as_view(), name='vehicle-risk-score'),
]