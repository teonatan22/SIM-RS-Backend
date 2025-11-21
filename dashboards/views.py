from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import permissions, response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsSuperAdmin, role_permission_factory
from appointments.models import Appointment
from emergency.models import EmergencyCase
from facilities.models import Bed, BedAllocation
from payments.models import PaymentTransaction
from patients.models import PatientProfile
from support.models import AccountActivationRequest


class SuperAdminDashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        user_counts = User.objects.values("role").annotate(total=Count("id")).order_by("role")
        payments_stats = PaymentTransaction.objects.aggregate(
            total=Count("id"),
            paid=Count("id", filter=Q(status=PaymentTransaction.Status.PAID)),
            waiting=Count("id", filter=Q(status=PaymentTransaction.Status.WAITING)),
        )
        pending_activation = AccountActivationRequest.objects.filter(status="PENDING").count()
        data = {
            "users_by_role": {entry["role"]: entry["total"] for entry in user_counts},
            "payments": payments_stats,
            "pending_activation_requests": pending_activation,
        }
        return response.Response(data)


class HospitalAdminDashboardView(APIView):
    permission_classes = [
        permissions.IsAuthenticated,
        role_permission_factory("HOSPITAL_ADMIN", "IT_SUPPORT"),
    ]

    def get(self, request):
        # Hospital admin can see similar stats but exclude SUPER_ADMIN users
        user_counts = (
            User.objects.exclude(role=User.Roles.SUPER_ADMIN)
            .values("role")
            .annotate(total=Count("id"))
            .order_by("role")
        )
        payments_stats = PaymentTransaction.objects.aggregate(
            total=Count("id"),
            paid=Count("id", filter=Q(status=PaymentTransaction.Status.PAID)),
            waiting=Count("id", filter=Q(status=PaymentTransaction.Status.WAITING)),
        )
        pending_activation = AccountActivationRequest.objects.filter(status="PENDING").count()
        data = {
            "users_by_role": {entry["role"]: entry["total"] for entry in user_counts},
            "payments": payments_stats,
            "pending_activation_requests": pending_activation,
        }
        return response.Response(data)


class DoctorDashboardView(APIView):
    permission_classes = [
        permissions.IsAuthenticated,
        role_permission_factory("DOCTOR", "MEDICAL_DIRECTOR"),
    ]

    def get(self, request):
        user = request.user
        now = timezone.now()
        upcoming_appointments = (
            Appointment.objects.filter(doctor=user, scheduled_start__gte=now)
            .order_by("scheduled_start")
            .select_related("patient__user")
        )[:5]
        active_allocations = (
            BedAllocation.objects.filter(attending_staff=user, discharged_at__isnull=True)
            .select_related("bed__room__ward", "patient__user")
            .order_by("-admitted_at")
        )
        data = {
            "upcoming_appointments": [
                {
                    "id": str(app.id),
                    "patient": app.patient.user.get_full_name(),
                    "start": app.scheduled_start,
                    "location": app.location,
                    "status": app.status,
                }
                for app in upcoming_appointments
            ],
            "active_bed_allocations": [
                {
                    "allocation_id": str(alloc.id),
                    "patient": alloc.patient.user.get_full_name(),
                    "bed": alloc.bed.bed_number,
                    "room": alloc.bed.room.room_number,
                    "ward": alloc.bed.room.ward.name,
                    "status": alloc.bed.status,
                    "admitted_at": alloc.admitted_at,
                }
                for alloc in active_allocations
            ],
        }
        return response.Response(data)


class ReceptionistDashboardView(APIView):
    permission_classes = [
        permissions.IsAuthenticated,
        role_permission_factory(
            "CUSTOMER_SERVICE",
            "RECEPTIONIST",
            "FINANCE",
            "PHARMACIST",
            "LAB_TECH",
            "RADIOLOGY",
            "CLEANING",
            "SECURITY",
        ),
    ]

    def get(self, request):
        pending_activation = AccountActivationRequest.objects.filter(status="PENDING").count()
        waiting_payments = PaymentTransaction.objects.filter(
            status__in=[PaymentTransaction.Status.PENDING, PaymentTransaction.Status.WAITING]
        ).select_related("patient__user")[:10]
        data = {
            "pending_activation_requests": pending_activation,
            "payments_waiting": [
                {
                    "order_id": payment.order_id,
                    "patient": payment.patient.user.get_full_name(),
                    "amount": payment.amount,
                    "status": payment.status,
                    "created_at": payment.created_at,
                }
                for payment in waiting_payments
            ],
        }
        return response.Response(data)


class NurseDashboardView(APIView):
    permission_classes = [
        permissions.IsAuthenticated,
        role_permission_factory("NURSE", "MIDWIFE"),
    ]

    def get(self, request):
        active_allocations = (
            BedAllocation.objects.filter(discharged_at__isnull=True)
            .select_related("bed__room__ward", "patient__user", "attending_staff")
            .order_by("bed__room__ward__name", "bed__room__room_number")
        )
        data = {
            "active_allocations": [
                {
                    "allocation_id": str(alloc.id),
                    "patient": alloc.patient.user.get_full_name(),
                    "bed": alloc.bed.bed_number,
                    "room": alloc.bed.room.room_number,
                    "ward": alloc.bed.room.ward.name,
                    "attending_staff": alloc.attending_staff.get_full_name() if alloc.attending_staff else None,
                    "status": alloc.bed.status,
                    "admitted_at": alloc.admitted_at,
                }
                for alloc in active_allocations
            ],
        }
        return response.Response(data)


class EmergencyDashboardView(APIView):
    permission_classes = [
        permissions.IsAuthenticated,
        role_permission_factory("TRIAGE", "AMBULANCE", "EMERGENCY", "DOCTOR"),
    ]

    def get(self, request):
        recent_cases = (
            EmergencyCase.objects.select_related("patient__user", "attending_physician")
            .order_by("-arrival_time")[:10]
        )
        awaiting_beds = Bed.objects.filter(status=Bed.BedStatus.RESERVED).select_related("room__ward")
        last_24h = timezone.now() - timedelta(hours=24)
        data = {
            "recent_cases": [
                {
                    "id": str(case.id),
                    "patient": case.patient.user.get_full_name() if case.patient else "Tidak terdaftar",
                    "severity": case.severity,
                    "arrival_time": case.arrival_time,
                    "attending_physician": case.attending_physician.get_full_name()
                    if case.attending_physician
                    else None,
                }
                for case in recent_cases
            ],
            "reserved_beds": [
                {
                    "bed": bed.bed_number,
                    "room": bed.room.room_number,
                    "ward": bed.room.ward.name,
                }
                for bed in awaiting_beds
            ],
            "cases_last_24h": EmergencyCase.objects.filter(arrival_time__gte=last_24h).count(),
        }
        return response.Response(data)


class PatientDashboardView(APIView):
    permission_classes = [
        permissions.IsAuthenticated,
        role_permission_factory("PATIENT", "CAREGIVER"),
    ]

    def get(self, request):
        user = request.user
        now = timezone.now()
        
        # Get patient profile
        # For CAREGIVER, they might not have a patient profile, so return empty dashboard
        try:
            patient_profile = PatientProfile.objects.get(user=user)
        except PatientProfile.DoesNotExist:
            if user.role == user.Roles.CAREGIVER:
                # Caregiver doesn't have their own profile, return empty dashboard
                return response.Response({
                    "upcoming_appointments": [],
                    "active_bed_allocation": None,
                    "recent_payments": [],
                })
            return response.Response(
                {"error": "Patient profile not found"}, 
                status=404
            )
        
        # Upcoming appointments
        upcoming_appointments = (
            Appointment.objects.filter(patient=patient_profile, scheduled_start__gte=now)
            .order_by("scheduled_start")
            .select_related("doctor")
        )[:5]
        
        # Active bed allocation
        active_allocation = (
            BedAllocation.objects.filter(patient=patient_profile, discharged_at__isnull=True)
            .select_related("bed__room__ward", "attending_staff")
            .first()
        )
        
        # Recent payments
        recent_payments = (
            PaymentTransaction.objects.filter(patient=patient_profile)
            .order_by("-created_at")[:5]
        )
        
        data = {
            "upcoming_appointments": [
                {
                    "id": str(app.id),
                    "doctor": app.doctor.get_full_name() if app.doctor else "Belum ditentukan",
                    "start": app.scheduled_start,
                    "end": app.scheduled_end,
                    "location": app.location,
                    "status": app.status,
                    "purpose": app.purpose,
                }
                for app in upcoming_appointments
            ],
            "active_bed_allocation": {
                "allocation_id": str(active_allocation.id),
                "bed": active_allocation.bed.bed_number,
                "room": active_allocation.bed.room.room_number,
                "ward": active_allocation.bed.room.ward.name,
                "admitted_at": active_allocation.admitted_at,
                "attending_staff": active_allocation.attending_staff.get_full_name() if active_allocation.attending_staff else None,
            } if active_allocation else None,
            "recent_payments": [
                {
                    "id": str(payment.id),
                    "order_id": payment.order_id,
                    "amount": payment.amount,
                    "status": payment.status,
                    "created_at": payment.created_at,
                    "description": payment.description or "",
                }
                for payment in recent_payments
            ],
        }
        return response.Response(data)

