from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class AppointmentType(models.TextChoices):
    POLYCLINIC = "POLYCLINIC", _("Polyclinic Visit")
    CONTROL = "CONTROL", _("Follow-up Control")
    TELEMEDICINE = "TELEMEDICINE", _("Telemedicine")
    EMERGENCY = "EMERGENCY", _("Emergency IGD Intake")
    HOME_VISIT = "HOME_VISIT", _("Home Visit")


class AppointmentStatus(models.TextChoices):
    PENDING = "PENDING", _("Pending Confirmation")
    CONFIRMED = "CONFIRMED", _("Confirmed")
    CHECKED_IN = "CHECKED_IN", _("Checked In")
    IN_PROGRESS = "IN_PROGRESS", _("In Progress")
    COMPLETED = "COMPLETED", _("Completed")
    CANCELLED = "CANCELLED", _("Cancelled")
    NO_SHOW = "NO_SHOW", _("No Show")


class Appointment(models.Model):
    patient = models.ForeignKey(
        'patients.PatientProfile', related_name='appointments', on_delete=models.CASCADE
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='appointments_created',
        on_delete=models.SET_NULL,
        null=True,
    )
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='appointments_as_doctor',
        limit_choices_to={'role': 'DOCTOR'},
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    appointment_type = models.CharField(max_length=32, choices=AppointmentType.choices)
    scheduled_start = models.DateTimeField()
    scheduled_end = models.DateTimeField()
    status = models.CharField(max_length=32, choices=AppointmentStatus.choices, default=AppointmentStatus.PENDING)
    purpose = models.TextField(blank=True)
    queue_number = models.CharField(max_length=10, blank=True)
    location = models.CharField(max_length=255, blank=True)
    notes_for_patient = models.TextField(blank=True)
    notes_for_staff = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=('scheduled_start', 'status')),
            models.Index(fields=('patient', 'status')),
        ]
        ordering = ('scheduled_start',)

    def __str__(self):
        return f"{self.patient} - {self.scheduled_start.strftime('%Y-%m-%d %H:%M')}"


class RegistrationTicket(models.Model):
    appointment = models.OneToOneField(Appointment, related_name='registration_ticket', on_delete=models.CASCADE)
    registration_number = models.CharField(max_length=20, unique=True)
    issued_at = models.DateTimeField(default=timezone.now)
    arrived_at = models.DateTimeField(null=True, blank=True)
    counter = models.CharField(max_length=30, blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name='registration_tickets_handled',
        on_delete=models.SET_NULL,
    )

    def __str__(self):
        return self.registration_number


class WaitlistEntry(models.Model):
    patient = models.ForeignKey('patients.PatientProfile', related_name='waitlist_entries', on_delete=models.CASCADE)
    requested_department = models.CharField(max_length=120)
    preferred_doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name='preferred_waitlist',
        on_delete=models.SET_NULL,
    )
    requested_date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_assigned = models.BooleanField(default=False)

    class Meta:
        unique_together = ('patient', 'requested_department', 'requested_date')
        ordering = ('requested_date', 'created_at')

    def __str__(self):
        return f"{self.patient} -> {self.requested_department} ({self.requested_date})"
