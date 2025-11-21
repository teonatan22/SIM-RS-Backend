from rest_framework import routers

from .views import AccountActivationRequestViewSet, CustomerServiceAgentViewSet, SupportTicketViewSet

router = routers.DefaultRouter()
router.register("customer-service/agents", CustomerServiceAgentViewSet, basename="customer-service-agents")
router.register("customer-service/activation-requests", AccountActivationRequestViewSet, basename="activation-requests")
router.register("support/tickets", SupportTicketViewSet, basename="support-tickets")

urlpatterns = router.urls

