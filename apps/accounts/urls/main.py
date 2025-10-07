# Import Django-allauth URLs
from allauth.account import views as allauth_views
from allauth.socialaccount import views as social_views
from django.urls import include, path

from apps.accounts.urls.account import urlpatterns as account_urlpatterns
from apps.accounts.urls.account_setup import urlpatterns as account_setup_urlpatterns

from apps.accounts.urls.auth import urlpatterns as auth_urlpatterns
from apps.accounts.urls.email import urlpatterns as email_urlpatterns
from apps.accounts.urls.email_verification import (
    urlpatterns as email_verification_urlpatterns,
)
from apps.accounts.urls.oauth import urlpatterns as oauth_urlpatterns
from apps.accounts.urls.profile import urlpatterns as profile_urlpatterns
from apps.accounts.urls.registration import urlpatterns as registration_urlpatterns
from apps.accounts.urls.two_factor import urlpatterns as two_factor_urlpatterns
from apps.accounts.urls.security_settings import urlpatterns as security_settings_urlpatterns

urlpatterns = [
    # Authentication endpoints
    path("", include(auth_urlpatterns)),

    # Registration endpoints
    path("auth/", include(registration_urlpatterns)),

    # Email endpoints
    path("email/", include(email_urlpatterns)),

    # Email verification endpoints
    path("", include(email_verification_urlpatterns)),

    # Account management endpoints
    path("", include(account_urlpatterns)),

    # Profile management endpoints
    path("auth/", include(profile_urlpatterns)),

    # Two-factor authentication endpoints
    path("auth/2fa/", include(two_factor_urlpatterns)),

    # OAuth authentication endpoints
    path("auth/oauth/", include(oauth_urlpatterns)),

    path(
        "", include(oauth_urlpatterns)
    ),  # Include OAuth URLs at root level for callbacks
    
    # Unified account setup endpoints
    path("setup/", include(account_setup_urlpatterns)),
    
    # Security settings endpoints
    path("", include(security_settings_urlpatterns)),
]
