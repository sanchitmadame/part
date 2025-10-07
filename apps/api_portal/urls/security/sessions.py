from django.urls import path

from apps.api_portal.views.security.sessions import (
    SecuritySessionDeleteView,
    SecuritySessionListView,
    SecuritySessionLogoutAllView,
    SecurityTrustDeviceView,
    SecurityUntrustDeviceView,
)

urlpatterns = [
    path(
        "sessions/",
        SecuritySessionListView.as_view(),
        name="portal-security-sessions-list",
    ),
    path(
        "sessions/logout-all/",
        SecuritySessionLogoutAllView.as_view(),
        name="portal-security-sessions-logout-all",
    ),
    path(
        "sessions/<int:device_id>/",
        SecuritySessionDeleteView.as_view(),
        name="portal-security-sessions-delete",
    ),
    path(
        "sessions/<int:device_id>/trust/",
        SecurityTrustDeviceView.as_view(),
        name="portal-security-sessions-trust",
    ),
    path(
        "sessions/<int:device_id>/untrust/",
        SecurityUntrustDeviceView.as_view(),
        name="portal-security-sessions-untrust",
    ),
]
