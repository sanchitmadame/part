from django.urls import include, path

from apps.api_portal.views.security.status import SecurityStatusView

urlpatterns = [
    # Existing auth-management namespace
    path("auth-management/", include("apps.api_portal.urls.security.auth_management")),
    # New PIN routes
    path("", include("apps.api_portal.urls.security.pin")),
    # New Authenticator routes
    path("", include("apps.api_portal.urls.security.authenticator")),
    # New SMS routes
    path("", include("apps.api_portal.urls.security.sms")),
    # New Sessions routes
    path("", include("apps.api_portal.urls.security.sessions")),
    # Unified security status
    path("status/", SecurityStatusView.as_view(), name="portal-security-status"),
]
