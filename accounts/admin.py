from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import OTPToken, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (
        (
            "SIM-RS Profile",
            {
                "fields": (
                    "role",
                    "phone_number",
                    "national_id",
                    "date_of_birth",
                    "gender",
                    "is_verified",
                    "requires_support_activation",
                    "otp_verified_at",
                )
            },
        ),
    )
    list_display = ("username", "email", "role", "is_verified", "requires_support_activation")
    list_filter = ("role", "is_verified", "requires_support_activation")
    search_fields = ("username", "email", "phone_number", "national_id")


@admin.register(OTPToken)
class OTPTokenAdmin(admin.ModelAdmin):
    list_display = ("email", "purpose", "token", "expires_at", "is_used")
    list_filter = ("purpose", "is_used")
    search_fields = ("email", "token")
