from rest_framework import routers

from .views import PatientProfileViewSet

router = routers.DefaultRouter()
router.register("patients", PatientProfileViewSet, basename="patients")

urlpatterns = router.urls

