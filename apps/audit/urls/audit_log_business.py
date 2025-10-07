from rest_framework.routers import DefaultRouter

from apps.audit.views.audit_log_business import AuditLogBusinessViewSet

router = DefaultRouter()
router.register(r"business", AuditLogBusinessViewSet, basename="auditlogbusiness")

urlpatterns = router.urls
