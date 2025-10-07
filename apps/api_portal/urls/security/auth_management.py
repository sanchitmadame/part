from django.urls import path

from apps.api_portal.views.security.status import SecurityStatusView

urlpatterns = [
    # Authentication Management Status API (back-compat)
    path('status/', SecurityStatusView.as_view(), name='auth-management-status'),
] 