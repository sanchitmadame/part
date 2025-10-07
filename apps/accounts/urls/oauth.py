"""
URL patterns for OAuth authentication endpoints.
Updated for backend-controlled OAuth flow.
"""

from django.urls import path

from apps.accounts.views import oauth_views

urlpatterns = [
    # OAuth initiation endpoint (frontend calls this)
    path("initiate/", oauth_views.oauth_initiate, name="oauth_initiate"),
    # OAuth callback endpoints (providers redirect to these)
    path(
        "google/callback/",
        oauth_views.SocialLoginCallbackView.as_view(),
        name="google_oauth_callback",
    ),
    path(
        "facebook/callback/",
        oauth_views.SocialLoginCallbackView.as_view(),
        name="facebook_oauth_callback",
    ),
    # Disconnect social account
    path(
        "disconnect/",
        oauth_views.oauth_disconnect,
        name="oauth_disconnect",
    ),
    # OAuth provider status
    path(
        "providers/status/",
        oauth_views.oauth_providers_status,
        name="oauth_providers_status",
    ),
]
