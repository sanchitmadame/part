from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, viewsets

from apps.audit.models import AuditLogPII
from apps.audit.serializers.audit_log_pii import AuditLogPIISerializer
from apps.common.permissions import IsAdminOrStaff


class AuditLogPIIViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLogPII.objects.all()
    serializer_class = AuditLogPIISerializer
    permission_classes = [IsAdminOrStaff]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = [
        "actor_user_id",
        "target_user_id",
        "impersonator_user_id",
        "event_type",
        "target_entity_type",
        "target_entity_id",
        "timestamp",
        "actor_service_name",
        "is_impersonated_action",
        "success",
    ]
    search_fields = [
        "actor_user_id__email",
        "target_user_id__email",
        "event_type",
        "target_entity_type",
    ]
    ordering_fields = ["timestamp", "event_type", "actor_user_id", "target_user_id"]
    ordering = ["-timestamp"]
