import uuid

from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class PaymentTransaction(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        WAITING = "WAITING", _("Waiting Payment")
        PAID = "PAID", _("Paid")
        FAILED = "FAILED", _("Failed")
        EXPIRED = "EXPIRED", _("Expired")
        CANCELLED = "CANCELLED", _("Cancelled")
        REFUNDED = "REFUNDED", _("Refunded")

    class PaymentCategory(models.TextChoices):
        ADMINISTRATION = "ADMINISTRATION", _("Administration Fee")
        MEDICAL_SERVICE = "MEDICAL_SERVICE", _("Medical Service Fee")
        OTHER = "OTHER", _("Other")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_id = models.CharField(max_length=64, unique=True)
    patient = models.ForeignKey(
        "patients.PatientProfile",
        related_name="payment_transactions",
        on_delete=models.CASCADE,
    )
    appointment = models.ForeignKey(
        "appointments.Appointment",
        related_name="payments",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="payments_created",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_category = models.CharField(
        max_length=20, choices=PaymentCategory.choices, default=PaymentCategory.OTHER
    )
    snap_token = models.CharField(max_length=128, blank=True)
    redirect_url = models.URLField(blank=True)
    payment_type = models.CharField(max_length=30, blank=True)
    midtrans_response = models.JSONField(default=dict, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    description = models.CharField(max_length=255, blank=True)
    last_notified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("order_id",)),
            models.Index(fields=("status",)),
            models.Index(fields=("patient", "status")),
        ]

    def mark_status(self, status: str, midtrans_payload: dict[str, object]):
        self.status = status
        self.midtrans_response = midtrans_payload
        self.last_notified_at = timezone.now()
        self.save(update_fields=["status", "midtrans_response", "last_notified_at", "updated_at"])

