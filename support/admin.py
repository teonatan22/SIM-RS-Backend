from django.contrib import admin

from .models import AccountActivationRequest, CustomerServiceAgent, SupportCommunication, SupportTicket


@admin.register(CustomerServiceAgent)
class CustomerServiceAgentAdmin(admin.ModelAdmin):
    list_display = ("user", "employee_id", "shift_start", "shift_end")
    search_fields = ("user__username", "employee_id")
    autocomplete_fields = ("user",)


@admin.register(AccountActivationRequest)
class AccountActivationRequestAdmin(admin.ModelAdmin):
    list_display = ("email", "status", "created_at", "processed_at")
    list_filter = ("status",)
    search_fields = ("email", "full_name", "national_id")
    autocomplete_fields = ("processed_by",)


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_number", "subject", "priority", "status", "assigned_to")
    list_filter = ("priority", "status")
    search_fields = ("ticket_number", "subject", "actor_role")
    autocomplete_fields = ("raised_by", "assigned_to")


@admin.register(SupportCommunication)
class SupportCommunicationAdmin(admin.ModelAdmin):
    list_display = ("ticket", "channel", "sender", "sent_at")
    list_filter = ("channel",)
    search_fields = ("ticket__ticket_number", "sender")
    autocomplete_fields = ("ticket",)
