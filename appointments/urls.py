from rest_framework import routers

from .views import AppointmentViewSet, WaitlistEntryViewSet

router = routers.DefaultRouter()
router.register("appointments", AppointmentViewSet, basename="appointments")
router.register("waitlist", WaitlistEntryViewSet, basename="waitlist")

urlpatterns = router.urls

