from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action

from .models import AmbulanceDispatch, EmergencyCase, TriageAssessment
from .serializers import (
    AmbulanceDispatchSerializer,
    EmergencyCaseSerializer,
    TriageAssessmentSerializer,
)


class EmergencyCaseViewSet(viewsets.ModelViewSet):
    queryset = EmergencyCase.objects.select_related("patient__user", "attending_physician").all()
    serializer_class = EmergencyCaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in [
            user.Roles.SUPER_ADMIN,
            user.Roles.HOSPITAL_ADMIN,
            user.Roles.MEDICAL_DIRECTOR,
            user.Roles.DOCTOR,
            user.Roles.NURSE,
            user.Roles.TRIAGE,
            user.Roles.AMBULANCE,
        ]:
            return super().get_queryset()
        if user.role == user.Roles.PATIENT:
            return EmergencyCase.objects.filter(patient__user=user)
        return EmergencyCase.objects.none()

    def perform_create(self, serializer):
        if self.request.user.role == self.request.user.Roles.PATIENT:
            serializer.save(patient=self.request.user.patient_profile)
        else:
            serializer.save()

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def triage(self, request, pk=None):
        emergency_case = self.get_object()
        serializer = TriageAssessmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        triage = serializer.save(performed_by=request.user, emergency_case=emergency_case)
        emergency_case.triage_completed_at = triage.performed_at
        emergency_case.save(update_fields=["triage_completed_at"])
        return response.Response(TriageAssessmentSerializer(triage).data, status=status.HTTP_201_CREATED)


class AmbulanceDispatchViewSet(viewsets.ModelViewSet):
    queryset = AmbulanceDispatch.objects.select_related("case__patient__user", "crew_lead").all()
    serializer_class = AmbulanceDispatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in [
            user.Roles.SUPER_ADMIN,
            user.Roles.HOSPITAL_ADMIN,
            user.Roles.MEDICAL_DIRECTOR,
            user.Roles.AMBULANCE,
            user.Roles.TRIAGE,
        ]:
            return super().get_queryset()
        return AmbulanceDispatch.objects.none()
