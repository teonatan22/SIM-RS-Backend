from rest_framework import routers

from .views import BedAllocationViewSet, BedViewSet, RoomViewSet, WardViewSet

router = routers.DefaultRouter()
router.register("wards", WardViewSet, basename="wards")
router.register("rooms", RoomViewSet, basename="rooms")
router.register("beds", BedViewSet, basename="beds")
router.register("bed-allocations", BedAllocationViewSet, basename="bed-allocations")

urlpatterns = router.urls

