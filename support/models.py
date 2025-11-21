from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class CustomerServiceAgent(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name='customer_service_profile',
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'CUSTOMER_SERVICE'},
    )
    employee_id = models.CharField(max_length=30, unique=True)
    shift_start = models.TimeField(null=True, blank=True)
    shift_end = models.TimeField(null=True, blank=True)
    service_channels = models.JSONField(
        default=dict,
        help_text=_("Channels handled: phone, email, whatsapp, kiosk assistance, etc."),
    )

    def __str__(self):
        return f"CS {self.user.get_full_name()}"


class AccountActivationRequest(models.Model):
    request_id = models.CharField(max_length=36, unique=True)
    email = models.EmailField()
    full_name = models.CharField(max_length=255)
    national_id = models.CharField(max_length=32)
    date_of_birth = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(
        CustomerServiceAgent,
        null=True,
        blank=True,
        related_name='activation_requests_processed',
        on_delete=models.SET_NULL,
    )
    status = models.CharField(
        max_length=20,
        choices=(
            ("PENDING", _("Pending Verification")),
            ("APPROVED", _("Approved")),
            ("REJECTED", _("Rejected")),
        ),
        default="PENDING",
    )
    notes = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f"{self.email} - {self.status}"


class SupportTicket(models.Model):
    ticket_number = models.CharField(max_length=20, unique=True)
    raised_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='support_tickets',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    actor_role = models.CharField(max_length=40)
    subject = models.CharField(max_length=255)
    description = models.TextField()
    priority = models.CharField(
        max_length=12,
        choices=(
            ("LOW", _("Low")),
            ("MEDIUM", _("Medium")),
            ("HIGH", _("High")),
            ("CRITICAL", _("Critical")),
        ),
        default="MEDIUM",
    )
    status = models.CharField(
        max_length=20,
        choices=(
            ("OPEN", _("Open")),
            ("IN_PROGRESS", _("In Progress")),
            ("RESOLVED", _("Resolved")),
            ("CLOSED", _("Closed")),
        ),
        default="OPEN",
    )
    assigned_to = models.ForeignKey(
        CustomerServiceAgent,
        related_name='tickets_assigned',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.ticket_number


class SupportCommunication(models.Model):
    ticket = models.ForeignKey(SupportTicket, related_name='communications', on_delete=models.CASCADE)
    sender = models.CharField(max_length=50)
    message = models.TextField()
    sent_at = models.DateTimeField(default=timezone.now)
    channel = models.CharField(
        max_length=30,
        choices=(
            ("PHONE", _("Phone")),
            ("EMAIL", _("Email")),
            ("WHATSAPP", _("WhatsApp")),
            ("PORTAL", _("Portal Message")),
        ),
    )

    class Meta:
        ordering = ('sent_at',)

    def __str__(self):
        return f"{self.ticket} - {self.channel}"
