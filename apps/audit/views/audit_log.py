from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, viewsets

from apps.audit.models import AuditLog
from apps.audit.serializers.audit_log import AuditLogSerializer
from apps.common.permissions import IsAdminOrStaff


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminOrStaff]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = [
        "user_id",
        "target_user_id",
        "impersonator_user_id",
        "event_type",
        "target_entity_type",
        "target_entity_id",
        "timestamp",
    ]
    search_fields = [
        "user_id__email",
        "target_user_id__email",
        "event_type",
        "target_entity_type",
    ]
    ordering_fields = ["timestamp", "event_type", "user_id", "target_user_id"]
    ordering = ["-timestamp"]
