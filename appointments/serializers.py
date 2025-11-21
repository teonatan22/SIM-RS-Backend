from decimal import Decimal

from rest_framework import serializers

from accounts.models import User

from .models import Appointment, AppointmentStatus, AppointmentType, RegistrationTicket, WaitlistEntry


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.user.get_full_name", read_only=True)
    doctor_name = serializers.CharField(source="doctor.get_full_name", read_only=True)

    class Meta:
        model = Appointment
        fields = (
            "id",
            "patient",
            "patient_name",
            "created_by",
            "doctor",
            "doctor_name",
            "appointment_type",
            "scheduled_start",
            "scheduled_end",
            "status",
            "purpose",
            "queue_number",
            "location",
            "notes_for_patient",
            "notes_for_staff",
        )
        read_only_fields = ("created_by", "queue_number", "doctor")


class AppointmentRequestSerializer(serializers.Serializer):
    appointment_type = serializers.ChoiceField(choices=AppointmentType.choices)
    scheduled_start = serializers.DateTimeField()
    scheduled_end = serializers.DateTimeField()
    purpose = serializers.CharField(allow_blank=True, required=False)
    location = serializers.CharField(allow_blank=True, required=False)
    administration_fee = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))


class AssignDoctorSerializer(serializers.Serializer):
    doctor = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Roles.DOCTOR),
        required=True,
    )
    location = serializers.CharField(allow_blank=True, required=False)
    notes_for_patient = serializers.CharField(allow_blank=True, required=False)


class RegistrationTicketSerializer(serializers.ModelSerializer):
    appointment = AppointmentSerializer(read_only=True)

    class Meta:
        model = RegistrationTicket
        fields = ("id", "appointment", "registration_number", "issued_at", "arrived_at", "counter", "handled_by")


class WaitlistEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = WaitlistEntry
        fields = (
            "id",
            "patient",
            "requested_department",
            "preferred_doctor",
            "requested_date",
            "notes",
            "created_at",
            "is_assigned",
        )
        read_only_fields = ("created_at", "is_assigned")


class AppointmentStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=AppointmentStatus.choices)
    notes_for_staff = serializers.CharField(allow_blank=True, required=False)


class AppointmentTypeSerializer(serializers.Serializer):
    value = serializers.ChoiceField(choices=AppointmentType.choices)

