from rest_framework import serializers

from .models import AmbulanceDispatch, EmergencyCase, TriageAssessment


class TriageAssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TriageAssessment
        fields = (
            "id",
            "performed_by",
            "performed_at",
            "airway",
            "breathing",
            "circulation",
            "disability",
            "exposure",
            "vital_signs",
            "pain_score",
            "fall_risk",
            "elderly_friendly_notes",
        )
        read_only_fields = ("performed_at", "performed_by")


class EmergencyCaseSerializer(serializers.ModelSerializer):
    triage = TriageAssessmentSerializer(read_only=True)

    class Meta:
        model = EmergencyCase
        fields = (
            "id",
            "patient",
            "arrival_mode",
            "chief_complaint",
            "severity",
            "is_mass_casualty",
            "arrival_time",
            "triage_completed_at",
            "attending_physician",
            "assigned_nurse",
            "notes",
            "resolved_at",
            "outcome",
            "triage",
        )
        read_only_fields = ("arrival_time",)


class AmbulanceDispatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = AmbulanceDispatch
        fields = (
            "id",
            "case",
            "dispatched_at",
            "crew_lead",
            "ambulance_identifier",
            "origin_location",
            "destination_location",
            "notes",
            "arrival_time",
        )
        read_only_fields = ("dispatched_at",)

