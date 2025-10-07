from django.urls import path

from apps.accounts.views.account_setup import (
    AccountSetupPortalView,
    ProfilePictureUploadView,
    SetupCompleteProfileView,
    SetupPreferencesView,
    SetupProgressView,
    SetupVerificationConfirmView,
    SetupVerificationView,
)

urlpatterns = [
    path("portal/", AccountSetupPortalView.as_view(), name="account_setup_portal"),
    
    path(
        "verification/send/",
        SetupVerificationView.as_view(),
        name="setup_verification_send",
    ),
    path(
        "verification/confirm/",
        SetupVerificationConfirmView.as_view(),
        name="setup_verification_confirm",
    ),
    path("preferences/", SetupPreferencesView.as_view(), name="setup_preferences"),
    path("profile/", SetupCompleteProfileView.as_view(), name="setup_complete_profile"),
    path("progress/", SetupProgressView.as_view(), name="setup-progress"),
    path(
        "profile-picture/",
        ProfilePictureUploadView.as_view(),
        name="profile-picture-upload",
    ),
]
