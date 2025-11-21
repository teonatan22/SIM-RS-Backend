from django.contrib import admin

from .models import Appointment, RegistrationTicket, WaitlistEntry


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "appointment_type", "scheduled_start", "status", "doctor")
    list_filter = ("appointment_type", "status")
    search_fields = ("patient__user__username", "doctor__username", "queue_number")
    autocomplete_fields = ("patient", "doctor", "created_by")


@admin.register(RegistrationTicket)
class RegistrationTicketAdmin(admin.ModelAdmin):
    list_display = ("registration_number", "appointment", "issued_at", "arrived_at")
    search_fields = ("registration_number", "appointment__patient__user__username")
    autocomplete_fields = ("appointment", "handled_by")


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = ("patient", "requested_department", "requested_date", "is_assigned")
    list_filter = ("requested_department", "is_assigned")
    search_fields = ("patient__user__username",)
    autocomplete_fields = ("patient", "preferred_doctor")
