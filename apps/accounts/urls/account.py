from django.urls import path

from apps.accounts.views.profile_views import (
    PersonaSwitchView,
    MeView,
    ImpersonationStatusView,
    UserPermissionsView,
)

urlpatterns = [
   
    
    # Account management
    path("accounts/me/", MeView.as_view(), name="me"),
    path("user/personas/switch/", PersonaSwitchView.as_view(), name="persona-switch"),
    path(
        "accounts/me/impersonation-status/",
        ImpersonationStatusView.as_view(),
        name="impersonation-status",
    ),
    path(
        "accounts/me/permissions/",
        UserPermissionsView.as_view(),
        name="user-permissions",
    ),
]