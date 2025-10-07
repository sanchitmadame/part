from django.urls import path

from apps.accounts.views.two_factor_views import (
    BackupCodeGenerateView,
    BackupCodeVerifyView,
    TwoFAStatusView,
)
from apps.accounts.views.session_views import TrustDeviceView

urlpatterns = [
    # 2FA Status
    path("auth/2fa/status/", TwoFAStatusView.as_view(), name="2fa-status"),
    
    # Backup Codes
    path(
        "auth/2fa/backup-codes/generate/",
        BackupCodeGenerateView.as_view(),
        name="backup-codes-generate",
    ),
    path(
        "auth/2fa/backup-codes/verify/",
        BackupCodeVerifyView.as_view(),
        name="backup-codes-verify",
    ),
    
    # Device Trust
    path(
        "auth/2fa/device/trust/",
        TrustDeviceView.as_view(),
        name="trust-device",
    ),
]