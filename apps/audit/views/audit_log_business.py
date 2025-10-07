from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets

from apps.audit.models.audit_log_business import AuditLogBusiness
from apps.audit.serializers.audit_log_business import AuditLogBusinessSerializer
from apps.common.permissions import IsAdminOrStaff


class AuditLogBusinessViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLogBusiness.objects.all()
    serializer_class = AuditLogBusinessSerializer
    permission_classes = [IsAdminOrStaff]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = [
        "actor_user_id",
        "impersonator_user_id",
        "event_type",
        "target_entity_type",
        "target_entity_id",
        "timestamp",
        "is_impersonated_action",
    ]
    search_fields = [
        "actor_user_id__email",
        "event_type",
        "target_entity_type",
        "target_entity_id",
    ]
    ordering_fields = ["timestamp", "event_type", "actor_user_id", "target_entity_type"]
    ordering = ["-timestamp"]
