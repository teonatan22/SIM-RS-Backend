from django.contrib import admin

from .models import CarePlan, EmergencyContact, InsurancePolicy, InsuranceProvider, PatientProfile


@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "medical_record_number", "blood_type", "primary_physician")
    search_fields = ("user__username", "user__email", "medical_record_number")
    list_filter = ("blood_type",)
    autocomplete_fields = ("user", "primary_physician")


@admin.register(EmergencyContact)
class EmergencyContactAdmin(admin.ModelAdmin):
    list_display = ("patient", "name", "relationship", "phone_number", "is_primary")
    list_filter = ("is_primary",)
    search_fields = ("patient__user__username", "name", "phone_number")


@admin.register(InsuranceProvider)
class InsuranceProviderAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "support_contact")
    search_fields = ("name", "code")


@admin.register(InsurancePolicy)
class InsurancePolicyAdmin(admin.ModelAdmin):
    list_display = ("patient", "provider", "policy_number", "is_primary")
    list_filter = ("provider", "is_primary")
    search_fields = ("policy_number", "patient__user__username")
    autocomplete_fields = ("patient", "provider")


@admin.register(CarePlan)
class CarePlanAdmin(admin.ModelAdmin):
    list_display = ("patient", "title", "start_date", "end_date", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "patient__user__username")
    autocomplete_fields = ("patient", "created_by")
