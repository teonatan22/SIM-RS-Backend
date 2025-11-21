from decimal import Decimal

from django.utils import timezone
from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action
from rest_framework.views import APIView

from accounts.permissions import role_permission_factory
from patients.models import PatientProfile

from .models import PaymentTransaction
from .serializers import PaymentRequestSerializer, PaymentTransactionSerializer
from .services import (
    MidtransError,
    create_midtrans_transaction,
    generate_order_id,
    verify_midtrans_signature,
)


AllowedFinanceRoles = role_permission_factory(
    "CUSTOMER_SERVICE",
    "FINANCE",
    "SUPER_ADMIN",
)


class PaymentTransactionViewSet(viewsets.ModelViewSet):
    queryset = PaymentTransaction.objects.select_related("patient__user", "created_by").all()
    serializer_class = PaymentTransactionSerializer
    permission_classes = [permissions.IsAuthenticated, AllowedFinanceRoles]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == user.Roles.CUSTOMER_SERVICE:
            return qs
        if user.role == user.Roles.FINANCE:
            return qs
        if user.role == user.Roles.SUPER_ADMIN:
            return qs
        return qs.none()

    def create(self, request, *args, **kwargs):
        request_serializer = PaymentRequestSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        patient: PatientProfile = request_serializer.patient
        amount: Decimal = request_serializer.validated_data["amount"]
        description = request_serializer.validated_data.get("description", "")

        order_id = generate_order_id()
        customer_payload = {
            "first_name": patient.user.first_name or patient.user.username,
            "last_name": patient.user.last_name or "",
            "email": patient.user.email,
            "phone": patient.user.phone_number or "",
        }
        items = [
            {
                "id": "medical-service",
                "price": int(amount),
                "quantity": 1,
                "name": description or "Pembayaran Layanan Rumah Sakit",
            }
        ]
        try:
            midtrans_result = create_midtrans_transaction(order_id, amount, customer_payload, items)
        except MidtransError as exc:
            return response.Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        payment = PaymentTransaction.objects.create(
            order_id=order_id,
            patient=patient,
            created_by=request.user,
            amount=amount,
            status=PaymentTransaction.Status.WAITING,
            snap_token=midtrans_result.get("token", ""),
            redirect_url=midtrans_result.get("redirect_url", ""),
            description=description,
            midtrans_response=midtrans_result,
        )
        serializer = self.get_serializer(payment)
        return response.Response(serializer.data, status=status.HTTP_201_CREATED)


class MidtransWebhookView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        payload = request.data
        order_id = payload.get("order_id")
        status_code = payload.get("status_code")
        gross_amount = payload.get("gross_amount")
        signature_key = payload.get("signature_key")
        transaction_status = payload.get("transaction_status")
        payment_type = payload.get("payment_type", "")

        if not all([order_id, status_code, gross_amount, signature_key]):
            return response.Response({"detail": "Payload Midtrans tidak lengkap."}, status=status.HTTP_400_BAD_REQUEST)

        is_valid = verify_midtrans_signature(order_id, status_code, gross_amount, signature_key)
        if not is_valid:
            return response.Response({"detail": "Signature tidak valid."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payment = PaymentTransaction.objects.select_related("patient__user").get(order_id=order_id)
        except PaymentTransaction.DoesNotExist:
            return response.Response({"detail": "Transaksi tidak ditemukan."}, status=status.HTTP_404_NOT_FOUND)

        status_mapping = {
            "capture": PaymentTransaction.Status.PAID,
            "settlement": PaymentTransaction.Status.PAID,
            "pending": PaymentTransaction.Status.WAITING,
            "deny": PaymentTransaction.Status.FAILED,
            "cancel": PaymentTransaction.Status.CANCELLED,
            "expire": PaymentTransaction.Status.EXPIRED,
            "refund": PaymentTransaction.Status.REFUNDED,
        }
        new_status = status_mapping.get(transaction_status, PaymentTransaction.Status.PENDING)
        payment.payment_type = payment_type
        payment.mark_status(new_status, payload)
        return response.Response({"detail": "OK"})

