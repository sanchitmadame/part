from django.urls import include, path

urlpatterns = [
    path("", include("apps.audit.urls.audit_log")),
    path("", include("apps.audit.urls.audit_log_pii")),
    path("", include("apps.audit.urls.audit_log_business")),
]
