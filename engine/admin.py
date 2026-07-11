from django.contrib import admin
from .models import Vehicle, Driver, TripLog, TelemetryReading, Violation


class ViolationInline(admin.TabularInline):
    model = Violation
    fk_name = "trip"
    extra = 0
    fields = ("violation_type", "detected_at", "detail", "reading")
    readonly_fields = ("violation_type", "detected_at", "detail", "reading")
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


class TelemetryReadingInline(admin.TabularInline):
    model = TelemetryReading
    extra = 0
    fields = ("timestamp", "speed_kmh", "fuel_level_liters", "latitude", "longitude", "violation_display")
    readonly_fields = ("timestamp", "speed_kmh", "fuel_level_liters", "latitude", "longitude", "violation_display")
    can_delete = False
    show_change_link = True

    def violation_display(self, obj):
        v = getattr(obj, "violation", None)
        return v.violation_type if v else "-"
    violation_display.short_description = "Violation"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("plate_number", "make_model", "fuel_tank_capacity_liters", "created_at")
    search_fields = ("plate_number", "make_model")


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ("full_name", "license_number", "phone_number", "created_at")
    search_fields = ("full_name", "license_number")


@admin.register(TripLog)
class TripLogAdmin(admin.ModelAdmin):
    list_display = ("id", "vehicle", "driver", "start_time", "end_time", "violation_count")
    list_filter = ("vehicle", "driver")
    inlines = [TelemetryReadingInline, ViolationInline]

    def violation_count(self, obj):
        return obj.violation_set.count()
    violation_count.short_description = "Violations"


@admin.register(TelemetryReading)
class TelemetryReadingAdmin(admin.ModelAdmin):
    list_display = ("id", "trip", "timestamp", "speed_kmh", "fuel_level_liters", "violation_display")
    list_filter = ("trip__vehicle",)

    def violation_display(self, obj):
        v = getattr(obj, "violation", None)
        return v.violation_type if v else "-"
    violation_display.short_description = "Violation"


@admin.register(Violation)
class ViolationAdmin(admin.ModelAdmin):
    list_display = ("id", "trip", "violation_type", "detected_at")
    list_filter = ("violation_type",)