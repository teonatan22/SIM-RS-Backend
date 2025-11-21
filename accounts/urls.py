from django.urls import include, path
from rest_framework import routers
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import PatientRegistrationView, UserViewSet, SuperAdminUserViewSet

router = routers.DefaultRouter()
router.register("users", UserViewSet, basename="users")
router.register("admin/users", SuperAdminUserViewSet, basename="admin-users")


urlpatterns = [
    path("auth/login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/register/", PatientRegistrationView.as_view(), name="patient_register"),
    path("", include(router.urls)),
]

