from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class EmergencySeverity(models.TextChoices):
    RESUSCITATION = "RESUSCITATION", _("Resuscitation (Immediate)")
    EMERGENCY = "EMERGENCY", _("Emergency (Within 10 minutes)")
    URGENT = "URGENT", _("Urgent (Within 30 minutes)")
    SEMI_URGENT = "SEMI_URGENT", _("Semi-Urgent (Within 1 hour)")
    NON_URGENT = "NON_URGENT", _("Non-Urgent (Within 2 hours)")


class EmergencyCase(models.Model):
    patient = models.ForeignKey(
        'patients.PatientProfile',
        related_name='emergency_cases',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    arrival_mode = models.CharField(
        max_length=50,
        choices=(
            ("WALK_IN", _("Walk-in")),
            ("AMBULANCE", _("Ambulance")),
            ("TRANSFER", _("Transfer from other facility")),
            ("TELEMED", _("Telemedicine escalation")),
        ),
        default="WALK_IN",
    )
    chief_complaint = models.TextField()
    severity = models.CharField(max_length=32, choices=EmergencySeverity.choices)
    is_mass_casualty = models.BooleanField(default=False)
    arrival_time = models.DateTimeField(default=timezone.now)
    triage_completed_at = models.DateTimeField(null=True, blank=True)
    attending_physician = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'DOCTOR'},
        related_name='emergency_cases_attended',
        on_delete=models.SET_NULL,
    )
    assigned_nurse = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        limit_choices_to={'role__in': ['NURSE', 'TRIAGE']},
        related_name='emergency_cases_nurse',
        on_delete=models.SET_NULL,
    )
    notes = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    outcome = models.CharField(
        max_length=50,
        blank=True,
        choices=(
            ("ADMITTED", _("Admitted to ward")),
            ("TRANSFERRED", _("Transferred to ICU/OT/Other Facility")),
            ("DISCHARGED", _("Discharged Home")),
            ("DECEASED", _("Deceased")),
            ("AMA", _("Left against medical advice")),
        ),
    )

    class Meta:
        ordering = ('-arrival_time',)

    def __str__(self):
        return f"{self.chief_complaint} - {self.severity}"


class TriageAssessment(models.Model):
    emergency_case = models.OneToOneField(EmergencyCase, related_name='triage', on_delete=models.CASCADE)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='triage_assessments',
        limit_choices_to={'role__in': ['NURSE', 'TRIAGE']},
        on_delete=models.SET_NULL,
        null=True,
    )
    performed_at = models.DateTimeField(default=timezone.now)
    airway = models.CharField(max_length=255, blank=True)
    breathing = models.CharField(max_length=255, blank=True)
    circulation = models.CharField(max_length=255, blank=True)
    disability = models.CharField(max_length=255, blank=True)
    exposure = models.CharField(max_length=255, blank=True)
    vital_signs = models.JSONField(default=dict)
    pain_score = models.IntegerField(default=0)
    fall_risk = models.BooleanField(default=False)
    elderly_friendly_notes = models.TextField(
        blank=True,
        help_text=_("Special instructions for elderly patients (hearing aid, mobility, caregiver contact)."),
    )

    def __str__(self):
        return f"Triage {self.emergency_case_id}"


class AmbulanceDispatch(models.Model):
    case = models.ForeignKey(EmergencyCase, related_name='ambulance_dispatches', on_delete=models.CASCADE)
    dispatched_at = models.DateTimeField(default=timezone.now)
    crew_lead = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='ambulance_dispatches_led',
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'role': 'AMBULANCE'},
    )
    ambulance_identifier = models.CharField(max_length=50)
    origin_location = models.CharField(max_length=255)
    destination_location = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    arrival_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Dispatch {self.ambulance_identifier} -> {self.destination_location}"
