import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class PatientProfile(models.Model):
    class BloodType(models.TextChoices):
        A_POS = "A+", _("A+")
        A_NEG = "A-", _("A-")
        B_POS = "B+", _("B+")
        B_NEG = "B-", _("B-")
        AB_POS = "AB+", _("AB+")
        AB_NEG = "AB-", _("AB-")
        O_POS = "O+", _("O+")
        O_NEG = "O-", _("O-")
        UNKNOWN = "UNKNOWN", _("Unknown")

    user = models.OneToOneField(settings.AUTH_USER_MODEL, related_name="patient_profile", on_delete=models.CASCADE)
    medical_record_number = models.CharField(max_length=20, unique=True, default="", blank=True)
    blood_type = models.CharField(max_length=16, choices=BloodType.choices, default=BloodType.UNKNOWN)
    allergies = models.TextField(blank=True)
    chronic_conditions = models.TextField(blank=True)
    current_medications = models.TextField(blank=True)
    primary_physician = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="primary_patients",
        on_delete=models.SET_NULL,
        limit_choices_to={"role": "DOCTOR"},
    )
    preferred_language = models.CharField(max_length=50, blank=True, default="Bahasa Indonesia")
    address = models.TextField(blank=True)
    emergency_preference_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.medical_record_number:
            self.medical_record_number = self.generate_mrn()
        return super().save(*args, **kwargs)

    def generate_mrn(self) -> str:
        prefix = timezone.now().strftime("%Y%m%d")
        return f"MRN-{prefix}-{uuid.uuid4().hex[:6].upper()}"

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.medical_record_number}"


class EmergencyContact(models.Model):
    patient = models.ForeignKey(PatientProfile, related_name="emergency_contacts", on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    relationship = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20)
    alternate_phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    preferred_language = models.CharField(max_length=50, blank=True)
    is_primary = models.BooleanField(default=False)

    class Meta:
        ordering = ("-is_primary", "name")

    def __str__(self):
        return f"{self.name} ({self.relationship})"


class InsuranceProvider(models.Model):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True)
    support_contact = models.CharField(max_length=50, blank=True)
    email_support = models.EmailField(blank=True)

    def __str__(self):
        return self.name


class InsurancePolicy(models.Model):
    patient = models.ForeignKey(PatientProfile, related_name="insurance_policies", on_delete=models.CASCADE)
    provider = models.ForeignKey(InsuranceProvider, related_name="policies", on_delete=models.PROTECT)
    policy_number = models.CharField(max_length=50)
    coverage_notes = models.TextField(blank=True)
    effective_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    is_primary = models.BooleanField(default=True)

    class Meta:
        unique_together = ("patient", "policy_number")
        ordering = ("-is_primary", "provider__name")

    def __str__(self):
        return f"{self.policy_number} - {self.provider.name}"


class CarePlan(models.Model):
    patient = models.ForeignKey(PatientProfile, related_name="care_plans", on_delete=models.CASCADE)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="care_plans_created",
        on_delete=models.SET_NULL,
        null=True,
    )
    title = models.CharField(max_length=255)
    objectives = models.TextField()
    interventions = models.TextField()
    start_date = models.DateField(default=timezone.now)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("-start_date",)

    def __str__(self):
        return f"{self.patient} - {self.title}"
