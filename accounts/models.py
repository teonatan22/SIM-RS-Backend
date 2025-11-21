import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class SIMRSUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        user = super().create_superuser(username, email, password, **extra_fields)

        if getattr(user, "role", None) != user.Roles.SUPER_ADMIN:
            user.role = user.Roles.SUPER_ADMIN
        user.is_verified = True
        user.requires_support_activation = False
        user.save(update_fields=["role", "is_verified", "requires_support_activation"])
        return user


class User(AbstractUser):
    email = models.EmailField(_("email address"), unique=True)

    class Roles(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", _("Super Admin")
        HOSPITAL_ADMIN = "HOSPITAL_ADMIN", _("Hospital Administrator")
        MEDICAL_DIRECTOR = "MEDICAL_DIRECTOR", _("Medical Director")
        DOCTOR = "DOCTOR", _("Doctor")
        NURSE = "NURSE", _("Nurse")
        MIDWIFE = "MIDWIFE", _("Midwife")
        PHARMACIST = "PHARMACIST", _("Pharmacist")
        LAB_TECH = "LAB_TECH", _("Laboratory Technician")
        RADIOLOGY = "RADIOLOGY", _("Radiology Staff")
        FINANCE = "FINANCE", _("Finance & Billing")
        RECEPTIONIST = "RECEPTIONIST", _("Front Desk")
        CUSTOMER_SERVICE = "CUSTOMER_SERVICE", _("Customer Service")
        TRIAGE = "TRIAGE", _("Triage Officer")
        AMBULANCE = "AMBULANCE", _("Ambulance Crew")
        CLEANING = "CLEANING", _("Cleaning & Sanitation")
        SECURITY = "SECURITY", _("Security")
        IT_SUPPORT = "IT_SUPPORT", _("IT Support")
        PATIENT = "PATIENT", _("Patient")
        CAREGIVER = "CAREGIVER", _("Caregiver / Family")

    class Gender(models.TextChoices):
        MALE = "MALE", _("Male")
        FEMALE = "FEMALE", _("Female")
        OTHER = "OTHER", _("Other")
        UNDISCLOSED = "UNDISCLOSED", _("Prefer not to say")

    role = models.CharField(max_length=32, choices=Roles.choices, default=Roles.PATIENT)
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        validators=[RegexValidator(regex=r"^[0-9+\-() ]+$", message=_("Invalid phone number"))],
    )
    national_id = models.CharField(max_length=32, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=Gender.choices, default=Gender.UNDISCLOSED)
    is_verified = models.BooleanField(default=False)
    requires_support_activation = models.BooleanField(
        default=True,
        help_text=_("Set to False by customer service once onboarding is complete."),
    )
    otp_verified_at = models.DateTimeField(null=True, blank=True)

    REQUIRED_FIELDS = ["email"]

    objects = SIMRSUserManager()

    def __str__(self) -> str:
        return f"{self.get_full_name() or self.username} ({self.role})"


class OTPPurpose(models.TextChoices):
    ACCOUNT_ACTIVATION = "ACCOUNT_ACTIVATION", _("Account Activation")
    PASSWORD_RESET = "PASSWORD_RESET", _("Password Reset")
    EMERGENCY_ACCESS = "EMERGENCY_ACCESS", _("Emergency Access")


class OTPToken(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField()
    token = models.CharField(max_length=6)
    purpose = models.CharField(max_length=50, choices=OTPPurpose.choices)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="created_otps",
        on_delete=models.SET_NULL,
        help_text=_("Customer service agent who issued the OTP."),
    )
    created_for = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="otp_requests",
        on_delete=models.CASCADE,
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["email", "purpose", "is_used"]),
            models.Index(fields=["expires_at"]),
        ]
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"OTP for {self.email} ({self.purpose})"

    @classmethod
    def create_token(cls, email: str, purpose: str, created_by=None, created_for=None, metadata=None):
        token = cls.generate_numeric_token()
        expires_at = timezone.now() + timedelta(minutes=15)
        return cls.objects.create(
            email=email,
            token=token,
            purpose=purpose,
            expires_at=expires_at,
            created_by=created_by,
            created_for=created_for,
            metadata=metadata or {},
        )

    @staticmethod
    def generate_numeric_token() -> str:
        return f"{uuid.uuid4().int % 1000000:06d}"

    def mark_used(self):
        self.is_used = True
        self.save(update_fields=["is_used"])
