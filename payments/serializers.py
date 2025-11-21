from decimal import Decimal

from rest_framework import serializers

from patients.models import PatientProfile

from .models import PaymentTransaction


class PaymentTransactionSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.user.get_full_name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.get_full_name", read_only=True)

    class Meta:
        model = PaymentTransaction
        fields = (
            "id",
            "order_id",
            "patient",
            "patient_name",
            "appointment",
            "created_by",
            "created_by_name",
            "amount",
            "status",
            "payment_category",
            "snap_token",
            "redirect_url",
            "payment_type",
            "description",
            "metadata",
            "midtrans_response",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "order_id",
            "snap_token",
            "redirect_url",
            "status",
            "payment_type",
            "created_at",
            "updated_at",
            "midtrans_response",
        )


class PaymentRequestSerializer(serializers.Serializer):
    patient_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    description = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate_amount(self, value: Decimal):
        if value <= 0:
            raise serializers.ValidationError("Nominal harus lebih besar dari 0.")
        return value

    def validate_patient_id(self, value):
        try:
            patient = PatientProfile.objects.select_related("user").get(id=value)
        except PatientProfile.DoesNotExist as exc:
            raise serializers.ValidationError("Pasien tidak ditemukan.") from exc
        self.patient = patient
        return value

