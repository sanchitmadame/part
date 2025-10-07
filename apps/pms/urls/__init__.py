from django.urls import path, include

urlpatterns = [
    path("system/", include(("apps.pms.urls.pms_system", "pms_system"))),
    path("webhook/", include(("apps.pms.urls.webhook", "webhook"))),
]
