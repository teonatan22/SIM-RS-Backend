from django.contrib import admin

from .models import PaymentTransaction


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ("order_id", "patient", "amount", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("order_id", "patient__user__username", "patient__medical_record_number")

