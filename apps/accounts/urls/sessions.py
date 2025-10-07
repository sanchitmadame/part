from django.urls import path

from apps.accounts.views.session_views import (
    SessionDeleteView,
    SessionListView,
    SessionLogoutAllView,
    UntrustDeviceView,
    TrustDeviceView,
)

urlpatterns = [
    # Session management
    path("auth/sessions/", SessionListView.as_view(), name="session-list"),
    path(
        "auth/sessions/logout-all/",
        SessionLogoutAllView.as_view(),
        name="session-logout-all",
    ),
    path(
        "auth/sessions/<int:device_id>/",
        SessionDeleteView.as_view(),
        name="session-detail",
    ),
    path(
        "auth/sessions/<int:device_id>/untrust/",
        UntrustDeviceView.as_view(),
        name="untrust-device",
    ),
    path(
        "auth/sessions/<int:device_id>/trust/",
        TrustDeviceView.as_view(),
        name="trust-device",
    ),
]