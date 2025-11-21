from django.db import models
from django.utils.translation import gettext_lazy as _


class Ward(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, unique=True)
    floor = models.PositiveIntegerField(default=1)
    department = models.CharField(max_length=120)
    has_elderly_support = models.BooleanField(
        default=True,
        help_text=_("Indicates presence of ramps, grab bars, and elderly-friendly features."),
    )

    class Meta:
        ordering = ('department', 'floor', 'name')

    def __str__(self):
        return f"{self.department} - {self.name}"


class Room(models.Model):
    class RoomType(models.TextChoices):
        ICU = "ICU", _("ICU")
        ISOLATION = "ISOLATION", _("Isolation")
        GENERAL = "GENERAL", _("General Ward")
        VIP = "VIP", _("VIP / Suite")
        NICU = "NICU", _("Neonatal ICU")
        MATERNITY = "MATERNITY", _("Maternity")
        ER_OBSERVATION = "ER_OBSERVATION", _("IGD Observation")

    ward = models.ForeignKey(Ward, related_name='rooms', on_delete=models.CASCADE)
    room_number = models.CharField(max_length=20)
    room_type = models.CharField(max_length=30, choices=RoomType.choices, default=RoomType.GENERAL)
    capacity = models.PositiveIntegerField(default=1)
    accessibility_notes = models.TextField(
        blank=True,
        help_text=_("Information on wheelchair access, senior-friendly bathrooms, etc."),
    )

    class Meta:
        unique_together = ('ward', 'room_number')
        ordering = ('ward', 'room_number')

    def __str__(self):
        return f"{self.ward.code}-{self.room_number}"


class Bed(models.Model):
    class BedStatus(models.TextChoices):
        AVAILABLE = "AVAILABLE", _("Available")
        OCCUPIED = "OCCUPIED", _("Occupied")
        CLEANING = "CLEANING", _("Cleaning & Preparation")
        MAINTENANCE = "MAINTENANCE", _("Under Maintenance")
        RESERVED = "RESERVED", _("Reserved")

    room = models.ForeignKey(Room, related_name='beds', on_delete=models.CASCADE)
    bed_number = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=BedStatus.choices, default=BedStatus.AVAILABLE)
    supports_elderly = models.BooleanField(default=True)
    equipment = models.JSONField(default=dict, blank=True)

    class Meta:
        unique_together = ('room', 'bed_number')

    def __str__(self):
        return f"{self.room} - Bed {self.bed_number}"


class BedAllocation(models.Model):
    bed = models.ForeignKey(Bed, related_name='allocations', on_delete=models.PROTECT)
    patient = models.ForeignKey('patients.PatientProfile', related_name='bed_allocations', on_delete=models.CASCADE)
    admitted_at = models.DateTimeField()
    discharged_at = models.DateTimeField(null=True, blank=True)
    attending_staff = models.ForeignKey(
        'accounts.User',
        null=True,
        blank=True,
        related_name='bed_allocations_supervised',
        on_delete=models.SET_NULL,
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ('-admitted_at',)

    def __str__(self):
        return f"{self.patient} -> {self.bed}"
