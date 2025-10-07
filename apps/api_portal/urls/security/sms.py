from django.urls import path

from apps.api_portal.views.security.sms import (
    SMSDisableView,
    SMSSetupView,
    SMSVerifyView,
)

urlpatterns = [
    path("sms/setup/", SMSSetupView.as_view(), name="portal-security-sms-setup"),
    path("sms/verify/", SMSVerifyView.as_view(), name="portal-security-sms-verify"),
    path("sms/disable/", SMSDisableView.as_view(), name="portal-security-sms-disable"),
]
