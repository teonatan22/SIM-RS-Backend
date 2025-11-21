from django.contrib import admin

from .models import Bed, BedAllocation, Room, Ward


@admin.register(Ward)
class WardAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "department", "floor", "has_elderly_support")
    list_filter = ("department", "has_elderly_support")
    search_fields = ("name", "code")


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("ward", "room_number", "room_type", "capacity")
    list_filter = ("room_type", "ward__department")
    search_fields = ("room_number",)
    autocomplete_fields = ("ward",)


@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    list_display = ("room", "bed_number", "status", "supports_elderly")
    list_filter = ("status", "supports_elderly")
    search_fields = ("bed_number", "room__room_number")
    autocomplete_fields = ("room",)


@admin.register(BedAllocation)
class BedAllocationAdmin(admin.ModelAdmin):
    list_display = ("bed", "patient", "admitted_at", "discharged_at")
    list_filter = ("admitted_at", "discharged_at")
    search_fields = ("patient__user__username", "bed__room__room_number")
    autocomplete_fields = ("bed", "patient", "attending_staff")
