from django.urls import path

from apps.accounts.views.email import (
    UserEmailViewSet,
    EmailVerificationRequestView,
    EmailVerificationConfirmView,
    PhoneVerificationRequestView,
    PhoneVerificationConfirmView,
)

urlpatterns = [
    path(
        "verify-email/",
        UserEmailViewSet.as_view({"get": "user_email_verify"}),
        name="verify-email",
    ),
    path(
        "resend-verify-email/",
        UserEmailViewSet.as_view({"post": "resend_email_verification"}),
        name="resend-email",
    ),
    path(
        "auth/verify/email/request/",
        EmailVerificationRequestView.as_view(),
        name="email-verify-request",
    ),
    path(
        "auth/verify/email/confirm/",
        EmailVerificationConfirmView.as_view(),
        name="email-verify-confirm",
    ),
    path(
        "auth/verify/phone/request/",
        PhoneVerificationRequestView.as_view(),
        name="phone-verify-request",
    ),
    path(
        "auth/verify/phone/confirm/",
        PhoneVerificationConfirmView.as_view(),
        name="phone-verify-confirm",
    ),
]