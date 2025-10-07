from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from apps.profiles.models.user_document import UserDocument
from apps.profiles.serializers.user_document import UserDocumentSerializer
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent
from django.utils import timezone


class UserDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = UserDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserDocument.objects.filter(
            user=self.request.user, deleted_at__isnull=True
        )

    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_METADATA_READ,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_returned": list(response.data.keys())
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_METADATA_READ,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "count": len(response.data) if isinstance(response.data, list) else 1
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_METADATA_READ,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_updated": list(request.data.keys())
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_METADATA_READ,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_created": list(request.data.keys())
        },
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_METADATA_READ,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "document_id": kwargs.get("pk")
        },
    )
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.deleted_at = timezone.now()
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
