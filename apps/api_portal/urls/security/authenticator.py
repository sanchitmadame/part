from django.urls import path

from apps.api_portal.views.security.authenticator import (
    AuthenticatorDisableView,
    AuthenticatorSetupView,
    AuthenticatorStatusView,
    AuthenticatorVerifyView,
)

urlpatterns = [
    path('authenticator/setup/', AuthenticatorSetupView.as_view(), name='portal-security-authenticator-setup'),
    path('authenticator/verify/', AuthenticatorVerifyView.as_view(), name='portal-security-authenticator-verify'),
    path('authenticator/disable/', AuthenticatorDisableView.as_view(), name='portal-security-authenticator-disable'),
    path('authenticator/status/', AuthenticatorStatusView.as_view(), name='portal-security-authenticator-status'),
] 