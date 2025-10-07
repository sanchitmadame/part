from rest_framework.routers import DefaultRouter

from apps.audit.views.audit_log_pii import AuditLogPIIViewSet

router = DefaultRouter()
router.register(r"pii-logs", AuditLogPIIViewSet, basename="auditlogpii")

urlpatterns = router.urls
