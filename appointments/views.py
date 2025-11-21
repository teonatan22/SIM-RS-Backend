from decimal import Decimal

from django.utils import timezone
from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action
from rest_framework.views import APIView

from accounts.permissions import role_permission_factory
from payments.models import PaymentTransaction
from payments.services import create_midtrans_transaction, generate_order_id
from payments.views import MidtransError

from .models import Appointment, AppointmentStatus, RegistrationTicket, WaitlistEntry
from .serializers import (
    AppointmentRequestSerializer,
    AppointmentSerializer,
    AppointmentStatusUpdateSerializer,
    AssignDoctorSerializer,
    RegistrationTicketSerializer,
    WaitlistEntrySerializer,
)


class AppointmentViewSet(viewsets.ModelViewSet):
    queryset = Appointment.objects.select_related("patient__user", "doctor").all()
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AppointmentSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role in [
            user.Roles.SUPER_ADMIN,
            user.Roles.HOSPITAL_ADMIN,
            user.Roles.MEDICAL_DIRECTOR,
            user.Roles.DOCTOR,
            user.Roles.NURSE,
            user.Roles.CUSTOMER_SERVICE,
        ]:
            return super().get_queryset()
        if user.role == user.Roles.PATIENT:
            return Appointment.objects.filter(patient__user=user)
        return Appointment.objects.none()

    def perform_create(self, serializer):
        if self.request.user.role == self.request.user.Roles.PATIENT:
            appointment = serializer.save(
                created_by=self.request.user,
                patient=self.request.user.patient_profile,
            )
        else:
            appointment = serializer.save(created_by=self.request.user)
        if appointment.appointment_type == appointment.AppointmentType.EMERGENCY:
            appointment.status = AppointmentStatus.CONFIRMED
            appointment.location = appointment.location or "Instalasi Gawat Darurat"
            appointment.save(update_fields=["status", "location"])

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def assign_doctor(self, request, pk=None):
        """Medical Director assigns a doctor to an appointment"""
        appointment = self.get_object()
        user = request.user
        
        if user.role not in [user.Roles.MEDICAL_DIRECTOR, user.Roles.SUPER_ADMIN, user.Roles.HOSPITAL_ADMIN]:
            return response.Response(
                {"detail": "Hanya Medical Director yang dapat menetapkan dokter."},
                status=status.HTTP_403_FORBIDDEN,
            )
        
        # Check if administration fee is paid
        admin_payment = PaymentTransaction.objects.filter(
            appointment=appointment,
            payment_category=PaymentTransaction.PaymentCategory.ADMINISTRATION,
        ).first()
        
        if admin_payment and admin_payment.status != PaymentTransaction.Status.PAID:
            return response.Response(
                {"detail": "Biaya administrasi harus dibayar terlebih dahulu sebelum appointment dapat dikonfirmasi."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        serializer = AssignDoctorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        appointment.doctor = serializer.validated_data["doctor"]
        appointment.status = AppointmentStatus.CONFIRMED
        if serializer.validated_data.get("location"):
            appointment.location = serializer.validated_data["location"]
        if serializer.validated_data.get("notes_for_patient"):
            appointment.notes_for_patient = serializer.validated_data["notes_for_patient"]
        appointment.save(update_fields=["doctor", "status", "location", "notes_for_patient"])
        
        return response.Response(AppointmentSerializer(appointment).data)

    @action(detail=False, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def request_appointment(self, request):
        """Patient requests an appointment with administration fee payment"""
        if request.user.role != request.user.Roles.PATIENT:
            return response.Response(
                {"detail": "Hanya pasien yang dapat membuat permintaan appointment."},
                status=status.HTTP_403_FORBIDDEN,
            )
        
        serializer = AppointmentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        patient = request.user.patient_profile
        administration_fee = serializer.validated_data["administration_fee"]
        
        # Create appointment with PENDING status (waiting for doctor assignment)
        appointment = Appointment.objects.create(
            patient=patient,
            created_by=request.user,
            appointment_type=serializer.validated_data["appointment_type"],
            scheduled_start=serializer.validated_data["scheduled_start"],
            scheduled_end=serializer.validated_data["scheduled_end"],
            purpose=serializer.validated_data.get("purpose", ""),
            location=serializer.validated_data.get("location", ""),
            status=AppointmentStatus.PENDING,
        )
        
        # Create administration fee payment
        if administration_fee > 0:
            order_id = generate_order_id()
            customer_payload = {
                "first_name": patient.user.first_name or patient.user.username,
                "last_name": patient.user.last_name or "",
                "email": patient.user.email,
                "phone": patient.user.phone_number or "",
            }
            items = [
                {
                    "id": "administration-fee",
                    "price": int(administration_fee),
                    "quantity": 1,
                    "name": f"Biaya Administrasi - {appointment.get_appointment_type_display()}",
                }
            ]
            try:
                midtrans_result = create_midtrans_transaction(order_id, administration_fee, customer_payload, items)
            except MidtransError as exc:
                appointment.delete()  # Rollback appointment if payment creation fails
                return response.Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
            
            PaymentTransaction.objects.create(
                order_id=order_id,
                patient=patient,
                appointment=appointment,
                created_by=request.user,
                amount=administration_fee,
                status=PaymentTransaction.Status.WAITING,
                payment_category=PaymentTransaction.PaymentCategory.ADMINISTRATION,
                snap_token=midtrans_result.get("token", ""),
                redirect_url=midtrans_result.get("redirect_url", ""),
                description=f"Biaya Administrasi - {appointment.get_appointment_type_display()}",
                midtrans_response=midtrans_result,
            )
        
        return response.Response(AppointmentSerializer(appointment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def update_status(self, request, pk=None):
        appointment = self.get_object()
        serializer = AppointmentStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        appointment.status = new_status
        appointment.notes_for_staff = serializer.validated_data.get("notes_for_staff", appointment.notes_for_staff)
        appointment.save(update_fields=["status", "notes_for_staff"])
        
        # Auto-create medical service payment (bypass) when appointment is completed
        if new_status == AppointmentStatus.COMPLETED:
            # Check if medical service payment already exists
            existing_payment = PaymentTransaction.objects.filter(
                appointment=appointment,
                payment_category=PaymentTransaction.PaymentCategory.MEDICAL_SERVICE,
            ).first()
            
            if not existing_payment:
                # Create auto-paid medical service payment (bypass)
                medical_fee = Decimal("0.00")  # Default, can be set by admin later
                order_id = generate_order_id()
                PaymentTransaction.objects.create(
                    order_id=order_id,
                    patient=appointment.patient,
                    appointment=appointment,
                    created_by=request.user,
                    amount=medical_fee,
                    status=PaymentTransaction.Status.PAID,  # Auto-paid (bypass)
                    payment_category=PaymentTransaction.PaymentCategory.MEDICAL_SERVICE,
                    description=f"Biaya Layanan Medis - {appointment.get_appointment_type_display()}",
                    metadata={"auto_paid": True, "bypass": True},
                )
        
        return response.Response(AppointmentSerializer(appointment).data)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def check_in(self, request, pk=None):
        appointment = self.get_object()
        ticket, _ = RegistrationTicket.objects.get_or_create(
            appointment=appointment,
            defaults={
                "registration_number": f"REG-{timezone.now().strftime('%Y%m%d')}-{appointment.id:04d}",
                "counter": request.data.get("counter", "A1"),
                "handled_by": request.user,
            },
        )
        ticket.arrived_at = timezone.now()
        ticket.handled_by = request.user
        ticket.save(update_fields=["arrived_at", "handled_by"])
        appointment.status = AppointmentStatus.CHECKED_IN
        appointment.save(update_fields=["status"])
        return response.Response(RegistrationTicketSerializer(ticket).data, status=status.HTTP_200_OK)


class WaitlistEntryViewSet(viewsets.ModelViewSet):
    queryset = WaitlistEntry.objects.select_related("patient__user", "preferred_doctor").all()
    serializer_class = WaitlistEntrySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in [
            user.Roles.SUPER_ADMIN,
            user.Roles.HOSPITAL_ADMIN,
            user.Roles.CUSTOMER_SERVICE,
        ]:
            return super().get_queryset()
        if user.role == user.Roles.PATIENT:
            return WaitlistEntry.objects.filter(patient__user=user)
        return WaitlistEntry.objects.none()

    def perform_create(self, serializer):
        if self.request.user.role == self.request.user.Roles.PATIENT:
            serializer.save(patient=self.request.user.patient_profile)
        else:
            serializer.save()
