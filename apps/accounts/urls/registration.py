"""
Registration URL patterns for user signup and email verification.
"""
from django.urls import path

from apps.accounts.views.registration_views import SignUpView, EmailVerificationView

urlpatterns = [
    path('register/', SignUpView.as_view(), name='signup'),
    path('verify-email/', EmailVerificationView.as_view(), name='email_verification'),
] 