import uuid

from django.utils import timezone
from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser

from .parsers import PlainTextParser

from .models import AccountActivationRequest, CustomerServiceAgent, SupportTicket
from .serializers import (
    AccountActivationRequestSerializer,
    CustomerServiceAgentSerializer,
    SupportTicketSerializer,
)


class CustomerServiceAgentViewSet(viewsets.ModelViewSet):
    queryset = CustomerServiceAgent.objects.select_related("user").all()
    serializer_class = CustomerServiceAgentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role in [self.request.user.Roles.SUPER_ADMIN, self.request.user.Roles.HOSPITAL_ADMIN]:
            return super().get_queryset()
        return CustomerServiceAgent.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save()


class AccountActivationRequestViewSet(viewsets.ModelViewSet):
    queryset = AccountActivationRequest.objects.select_related("processed_by__user").all()
    serializer_class = AccountActivationRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser, PlainTextParser]

    def get_queryset(self):
        user = self.request.user
        if user.role in [user.Roles.SUPER_ADMIN, user.Roles.HOSPITAL_ADMIN]:
            return super().get_queryset()
        if user.role == user.Roles.CUSTOMER_SERVICE:
            return (
                AccountActivationRequest.objects.filter(processed_by__user=user)
                | AccountActivationRequest.objects.filter(status="PENDING")
            ).distinct()
        return AccountActivationRequest.objects.none()

    def perform_create(self, serializer):
        serializer.save(request_id=str(uuid.uuid4()))

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def approve(self, request, pk=None):
        activation_request = self.get_object()
        try:
            agent = CustomerServiceAgent.objects.get(user=request.user)
        except CustomerServiceAgent.DoesNotExist:
            return response.Response(
                {"detail": "Hanya petugas customer service yang dapat memproses permintaan ini."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if activation_request.status != "PENDING":
            return response.Response({"detail": "Permintaan sudah diproses."}, status=status.HTTP_400_BAD_REQUEST)

        activation_request.status = "APPROVED"
        activation_request.processed_at = timezone.now()
        activation_request.processed_by = agent
        activation_request.notes = request.data.get("notes", activation_request.notes)
        activation_request.save(update_fields=["status", "processed_at", "processed_by", "notes"])

        return response.Response(
            {"detail": "Permintaan disetujui. Silakan bantu pasien membuat akun melalui portal."},
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def reject(self, request, pk=None):
        activation_request = self.get_object()
        try:
            agent = CustomerServiceAgent.objects.get(user=request.user)
        except CustomerServiceAgent.DoesNotExist:
            return response.Response(status=status.HTTP_403_FORBIDDEN)

        if activation_request.status != "PENDING":
            return response.Response({"detail": "Permintaan sudah diproses."}, status=status.HTTP_400_BAD_REQUEST)

        activation_request.status = "REJECTED"
        activation_request.processed_by = agent
        activation_request.processed_at = timezone.now()
        activation_request.notes = request.data.get("notes", activation_request.notes)
        activation_request.save(update_fields=["status", "processed_by", "processed_at", "notes"])
        return response.Response({"detail": "Permintaan telah ditolak."}, status=status.HTTP_200_OK)


class SupportTicketViewSet(viewsets.ModelViewSet):
    queryset = SupportTicket.objects.select_related("raised_by", "assigned_to__user").prefetch_related("communications")
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser, PlainTextParser]

    def get_queryset(self):
        user = self.request.user
        if user.role in [
            user.Roles.SUPER_ADMIN,
            user.Roles.HOSPITAL_ADMIN,
            user.Roles.CUSTOMER_SERVICE,
        ]:
            return super().get_queryset()
        return SupportTicket.objects.filter(raised_by=user)

    def perform_create(self, serializer):
        serializer.save(raised_by=self.request.user, actor_role=self.request.user.role)
