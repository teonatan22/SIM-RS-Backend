from rest_framework import serializers

from .models import AccountActivationRequest, CustomerServiceAgent, SupportCommunication, SupportTicket


class CustomerServiceAgentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerServiceAgent
        fields = ("id", "user", "employee_id", "shift_start", "shift_end", "service_channels")


class AccountActivationRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountActivationRequest
        fields = (
            "id",
            "request_id",
            "email",
            "full_name",
            "national_id",
            "date_of_birth",
            "created_at",
            "processed_at",
            "processed_by",
            "status",
            "notes",
            "metadata",
        )
        read_only_fields = ("created_at", "processed_at", "processed_by", "status")


class SupportCommunicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportCommunication
        fields = ("id", "ticket", "sender", "message", "sent_at", "channel")
        read_only_fields = ("sent_at",)


class SupportTicketSerializer(serializers.ModelSerializer):
    communications = SupportCommunicationSerializer(many=True, read_only=True)

    class Meta:
        model = SupportTicket
        fields = (
            "id",
            "ticket_number",
            "raised_by",
            "actor_role",
            "subject",
            "description",
            "priority",
            "status",
            "assigned_to",
            "created_at",
            "resolved_at",
            "resolution_notes",
            "communications",
        )
        read_only_fields = ("created_at", "resolved_at")

