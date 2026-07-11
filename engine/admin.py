from django.contrib import admin
from .models import Vehicle, Driver, TripLog, TelemetryReading, Violation

admin.site.register(Vehicle)
admin.site.register(Driver)
admin.site.register(TripLog)
admin.site.register(TelemetryReading)
admin.site.register(Violation)