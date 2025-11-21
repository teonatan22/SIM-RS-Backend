from django.contrib.auth import get_user_model
from rest_framework import permissions, response, status, views, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from .serializers import (
    AdminUserCreateSerializer,
    PatientRegistrationSerializer,
    UserSerializer,
)
from .permissions import IsSuperAdmin, role_permission_factory

User = get_user_model()


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in [User.Roles.SUPER_ADMIN, User.Roles.HOSPITAL_ADMIN]:
            return super().get_queryset()
        if user.role == User.Roles.CUSTOMER_SERVICE:
            return User.objects.filter(role=User.Roles.PATIENT)
        return User.objects.filter(id=user.id)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return response.Response(serializer.data)


class PatientRegistrationView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PatientRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return response.Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class SuperAdminUserViewSet(viewsets.ModelViewSet):
    """
    Manage non-patient user accounts from super admin panel.
    """

    queryset = User.objects.exclude(role=User.Roles.PATIENT).order_by("role", "username")
    serializer_class = AdminUserCreateSerializer
    permission_classes = [
        IsAuthenticated,
        role_permission_factory("SUPER_ADMIN", "HOSPITAL_ADMIN"),
    ]
