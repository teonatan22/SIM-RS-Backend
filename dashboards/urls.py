from django.urls import path

from .views import (
    EmergencyDashboardView,
    DoctorDashboardView,
    HospitalAdminDashboardView,
    NurseDashboardView,
    PatientDashboardView,
    ReceptionistDashboardView,
    SuperAdminDashboardView,
)

urlpatterns = [
    path("dashboard/superadmin/", SuperAdminDashboardView.as_view(), name="dashboard-superadmin"),
    path("dashboard/hospitaladmin/", HospitalAdminDashboardView.as_view(), name="dashboard-hospitaladmin"),
    path("dashboard/doctor/", DoctorDashboardView.as_view(), name="dashboard-doctor"),
    path("dashboard/receptionist/", ReceptionistDashboardView.as_view(), name="dashboard-receptionist"),
    path("dashboard/nurse/", NurseDashboardView.as_view(), name="dashboard-nurse"),
    path("dashboard/emergency/", EmergencyDashboardView.as_view(), name="dashboard-emergency"),
    path("dashboard/patient/", PatientDashboardView.as_view(), name="dashboard-patient"),
]

