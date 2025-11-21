from rest_framework import serializers

from patients.models import PatientProfile

from .models import Bed, BedAllocation, Room, Ward


class WardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ward
        fields = ("id", "name", "code", "floor", "department", "has_elderly_support")


class RoomSerializer(serializers.ModelSerializer):
    ward = WardSerializer()

    class Meta:
        model = Room
        fields = ("id", "ward", "room_number", "room_type", "capacity", "accessibility_notes")


class BedSerializer(serializers.ModelSerializer):
    room = RoomSerializer()

    class Meta:
        model = Bed
        fields = ("id", "room", "bed_number", "status", "supports_elderly", "equipment")


class BedAllocationSerializer(serializers.ModelSerializer):
    bed = BedSerializer()

    class Meta:
        model = BedAllocation
        fields = ("id", "bed", "patient", "admitted_at", "discharged_at", "attending_staff", "notes")


class BedAllocationCreateSerializer(serializers.ModelSerializer):
    bed = serializers.PrimaryKeyRelatedField(queryset=Bed.objects.all())
    patient = serializers.PrimaryKeyRelatedField(queryset=PatientProfile.objects.all())

    class Meta:
        model = BedAllocation
        fields = ("bed", "patient", "admitted_at", "discharged_at", "notes")

    def validate(self, attrs):
        bed = attrs.get("bed")
        patient = attrs.get("patient")
        if bed is None or patient is None:
            raise serializers.ValidationError("Tempat tidur dan pasien wajib diisi.")
        if bed.status not in [Bed.BedStatus.AVAILABLE, Bed.BedStatus.RESERVED]:
            raise serializers.ValidationError({"bed": "Tempat tidur tidak tersedia untuk booking."})
        if not isinstance(patient, PatientProfile):
            raise serializers.ValidationError({"patient": "Pasien tidak ditemukan."})
        return attrs

    def create(self, validated_data):
        allocation = BedAllocation.objects.create(
            **validated_data,
        )
        return allocation

