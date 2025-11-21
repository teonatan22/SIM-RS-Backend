from django.urls import path
from rest_framework import routers

from .views import MidtransWebhookView, PaymentTransactionViewSet

router = routers.DefaultRouter()
router.register("payments/midtrans", PaymentTransactionViewSet, basename="payments")

urlpatterns = router.urls + [
    path("payments/midtrans/webhook/", MidtransWebhookView.as_view(), name="midtrans-webhook"),
]

