from django.urls import path

from apps.api_portal.views.security.pin import PinDisableView, PinSetupView

urlpatterns = [
    path("pin/", PinSetupView.as_view(), name="portal-security-pin-setup"),
    path("pin/disable/", PinDisableView.as_view(), name="portal-security-pin-disable"),
]
