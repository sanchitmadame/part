"""
Profile URL patterns for user profiles, roles, and personas.
"""
from django.urls import path

from apps.accounts.views.profile_views import (
    PersonaSwitchView,
    UserPermissionsView,
    ImpersonationStatusView,
    MeView,
    UserPersonasView,
    AssignPersonaView,
)

urlpatterns = [
    path('me/', MeView.as_view(), name='user_me'),
    path('permissions/', UserPermissionsView.as_view(), name='user_permissions'),
    path('impersonation-status/', ImpersonationStatusView.as_view(), name='impersonation_status'),
    path('personas/assigned/', UserPersonasView.as_view(), name='user_personas'),
    path('persona/switch/', PersonaSwitchView.as_view(), name='persona_switch'),
    path('personas/assign/', AssignPersonaView.as_view(), name='assign_persona'),
] 