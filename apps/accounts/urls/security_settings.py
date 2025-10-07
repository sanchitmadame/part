"""
User Security Settings URL Configuration

URL patterns for user-specific security settings management.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.accounts.views.security_settings_views import UserSecuritySettingsViewSet

# Create router for ViewSet
router = DefaultRouter()
router.register(r'user-security-settings', UserSecuritySettingsViewSet, basename='user-security-settings')

urlpatterns = [
    path('', include(router.urls)),
]
