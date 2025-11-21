from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action

from .models import EmergencyContact, PatientProfile
from .serializers import EmergencyContactSerializer, PatientProfileSerializer


class PatientProfileViewSet(viewsets.ModelViewSet):
    queryset = PatientProfile.objects.select_related("user", "primary_physician").all()
    serializer_class = PatientProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in [
            user.Roles.SUPER_ADMIN,
            user.Roles.HOSPITAL_ADMIN,
            user.Roles.MEDICAL_DIRECTOR,
            user.Roles.DOCTOR,
            user.Roles.NURSE,
            user.Roles.CUSTOMER_SERVICE,
            user.Roles.FINANCE,
        ]:
            return super().get_queryset()
        if user.role == user.Roles.PATIENT:
            return PatientProfile.objects.filter(user=user)
        return PatientProfile.objects.none()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="emergency-contacts", permission_classes=[permissions.IsAuthenticated])
    def add_emergency_contact(self, request, pk=None):
        profile = self.get_object()
        serializer = EmergencyContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(patient=profile)
        return response.Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=["delete"],
        url_path="emergency-contacts/(?P<contact_id>[^/.]+)",
        permission_classes=[permissions.IsAuthenticated],
    )
    def delete_emergency_contact(self, request, pk=None, contact_id=None):
        profile = self.get_object()
        try:
            contact = profile.emergency_contacts.get(id=contact_id)
        except EmergencyContact.DoesNotExist:
            return response.Response(status=status.HTTP_404_NOT_FOUND)
        contact.delete()
        return response.Response(status=status.HTTP_204_NO_CONTENT)
