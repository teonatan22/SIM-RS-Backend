from rest_framework import serializers

from .models import CarePlan, EmergencyContact, InsurancePolicy, InsuranceProvider, PatientProfile


class EmergencyContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyContact
        fields = (
            "id",
            "name",
            "relationship",
            "phone_number",
            "alternate_phone",
            "email",
            "address",
            "preferred_language",
            "is_primary",
        )


class InsuranceProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = InsuranceProvider
        fields = ("id", "name", "code", "support_contact", "email_support")


class InsurancePolicySerializer(serializers.ModelSerializer):
    provider = InsuranceProviderSerializer()

    class Meta:
        model = InsurancePolicy
        fields = (
            "id",
            "provider",
            "policy_number",
            "coverage_notes",
            "effective_date",
            "expiry_date",
            "is_primary",
        )


class CarePlanSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField()

    class Meta:
        model = CarePlan
        fields = (
            "id",
            "title",
            "objectives",
            "interventions",
            "start_date",
            "end_date",
            "is_active",
            "created_by",
        )


class PatientProfileSerializer(serializers.ModelSerializer):
    emergency_contacts = EmergencyContactSerializer(many=True, read_only=True)
    insurance_policies = InsurancePolicySerializer(many=True, read_only=True)
    care_plans = CarePlanSerializer(many=True, read_only=True)
    user_full_name = serializers.CharField(source="user.get_full_name", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = PatientProfile
        fields = (
            "id",
            "user",
            "user_full_name",
            "user_email",
            "medical_record_number",
            "blood_type",
            "allergies",
            "chronic_conditions",
            "current_medications",
            "primary_physician",
            "preferred_language",
            "address",
            "emergency_preference_notes",
            "emergency_contacts",
            "insurance_policies",
            "care_plans",
        )
        read_only_fields = ("medical_record_number", "user")

