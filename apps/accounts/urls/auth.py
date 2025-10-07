from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views.auth_views import (
    CustomTokenObtainPairView,
    LogoutView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RevokeTokenView,
    APIKeyDetailView,
    APIKeyListCreateView,
    UserPasswordView,
)
from apps.accounts.views.registration_views import SignUpView
from apps.accounts.views.profile_views import (
    PersonaSwitchView,
    UserPermissionsView,
    ImpersonationStatusView,
)

urlpatterns = [
    # Core authentication
    path("auth/register/", SignUpView.as_view(), name="auth-register"),
    path("auth/login/", CustomTokenObtainPairView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/token/revoke/", RevokeTokenView.as_view(), name="token-revoke"),
    
    # Password management - Using the working UserPasswordView instead of PasswordChangeView
    path("auth/password/change/", UserPasswordView.as_view({"post":"change_password"}), name="password-change"),
    path(
        "auth/password/reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset",
    ),
    path(
        "auth/password/reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    
    
    # Profile management
    path("user/personas/switch/", PersonaSwitchView.as_view(), name="persona-switch"),
    path(
        "accounts/me/permissions/",
        UserPermissionsView.as_view(),
        name="user-permissions",
    ),
    path(
        "accounts/me/impersonation-status/",
        ImpersonationStatusView.as_view(),
        name="impersonation-status",
    ),
    
    # API Keys
    path(
        "accounts/me/apikeys/",
        APIKeyListCreateView.as_view(),
        name="apikey-list-create",
    ),
    path(
        "accounts/me/apikeys/<uuid:key_id>/",
        APIKeyDetailView.as_view(),
        name="apikey-detail",
    ),
]