from django.contrib import admin

from .models import AmbulanceDispatch, EmergencyCase, TriageAssessment


@admin.register(EmergencyCase)
class EmergencyCaseAdmin(admin.ModelAdmin):
    list_display = ("chief_complaint", "severity", "arrival_time", "patient", "attending_physician")
    list_filter = ("severity", "arrival_mode", "outcome")
    search_fields = ("chief_complaint", "patient__user__username")
    autocomplete_fields = ("patient", "attending_physician", "assigned_nurse")


@admin.register(TriageAssessment)
class TriageAssessmentAdmin(admin.ModelAdmin):
    list_display = ("emergency_case", "performed_by", "performed_at")
    autocomplete_fields = ("emergency_case", "performed_by")


@admin.register(AmbulanceDispatch)
class AmbulanceDispatchAdmin(admin.ModelAdmin):
    list_display = ("ambulance_identifier", "case", "dispatched_at", "arrival_time")
    search_fields = ("ambulance_identifier", "case__chief_complaint")
    autocomplete_fields = ("case", "crew_lead")
