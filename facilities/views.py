from django.utils.dateparse import parse_datetime
from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action

from accounts.permissions import role_permission_factory
from .models import Bed, BedAllocation, Room, Ward
from .serializers import (
    BedAllocationCreateSerializer,
    BedAllocationSerializer,
    BedSerializer,
    RoomSerializer,
    WardSerializer,
)


class WardViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Ward.objects.prefetch_related("rooms__beds").all()
    serializer_class = WardSerializer
    permission_classes = [permissions.IsAuthenticated]


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related("ward").prefetch_related("beds").all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [
                permissions.IsAuthenticated(),
                role_permission_factory(
                    "SUPER_ADMIN",
                    "HOSPITAL_ADMIN",
                    "IT_SUPPORT",
                )(),
            ]
        return super().get_permissions()

    @action(detail=True, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def beds(self, request, pk=None):
        room = self.get_object()
        serializer = BedSerializer(room.beds.all(), many=True)
        return response.Response(serializer.data)


class BedViewSet(viewsets.ModelViewSet):
    queryset = Bed.objects.select_related("room__ward").all()
    serializer_class = BedSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [
                permissions.IsAuthenticated(),
                role_permission_factory(
                    "SUPER_ADMIN",
                    "HOSPITAL_ADMIN",
                    "IT_SUPPORT",
                )(),
            ]
        return super().get_permissions()

    @action(detail=False, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def availability(self, request):
        available = self.get_queryset().filter(status=Bed.BedStatus.AVAILABLE)
        serializer = BedSerializer(available, many=True)
        return response.Response(serializer.data)


class BedAllocationViewSet(viewsets.ModelViewSet):
    queryset = BedAllocation.objects.select_related("bed__room__ward", "patient__user").all()
    serializer_class = BedAllocationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ["create", "partial_update", "update", "destroy"]:
            return [
                permissions.IsAuthenticated(),
                role_permission_factory(
                    "DOCTOR",
                    "NURSE",
                    "MIDWIFE",
                    "SUPER_ADMIN",
                    "HOSPITAL_ADMIN",
                )(),
            ]
        return super().get_permissions()

    def create(self, request, *args, **kwargs):
        serializer = BedAllocationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attending_staff = request.user if request.user.role != request.user.Roles.SUPER_ADMIN else None
        allocation = serializer.save(attending_staff=attending_staff)

        # Update bed status
        allocation.bed.status = Bed.BedStatus.RESERVED
        allocation.bed.save(update_fields=["status"])

        read_serializer = BedAllocationSerializer(allocation, context={"request": request})
        return response.Response(read_serializer.data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        allocation = self.get_object()
        discharged_at_value = request.data.get("discharged_at")
        discharged_at = parse_datetime(discharged_at_value) if discharged_at_value else None
        notes = request.data.get("notes", allocation.notes)

        update_fields = ["notes", "updated_at"]
        if discharged_at:
            allocation.discharged_at = discharged_at
            allocation.bed.status = Bed.BedStatus.CLEANING
            allocation.bed.save(update_fields=["status"])
            update_fields.append("discharged_at")
        else:
            # if patient admitted but not discharged, mark bed occupied
            allocation.bed.status = Bed.BedStatus.OCCUPIED
            allocation.bed.save(update_fields=["status"])
        allocation.notes = notes
        allocation.save(update_fields=update_fields)
        read_serializer = BedAllocationSerializer(allocation, context={"request": request})
        return response.Response(read_serializer.data)
