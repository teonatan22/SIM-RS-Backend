from rest_framework import routers

from .views import AmbulanceDispatchViewSet, EmergencyCaseViewSet

router = routers.DefaultRouter()
router.register("emergency/cases", EmergencyCaseViewSet, basename="emergency-cases")
router.register("emergency/ambulance-dispatch", AmbulanceDispatchViewSet, basename="ambulance-dispatch")

urlpatterns = router.urls

