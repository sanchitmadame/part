from rest_framework import viewsets, permissions
from apps.profiles.models.user_notification_preference import UserNotificationPreference
from apps.profiles.serializers.user_notification_preference import (
    UserNotificationPreferenceSerializer,
)
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent


class UserNotificationPreferenceViewSet(viewsets.ModelViewSet):
    serializer_class = UserNotificationPreferenceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserNotificationPreference.objects.filter(user=self.request.user)

    @audit_log_event(
        event_type=AuditEvent.READ_NOTIFICATION_PREFERENCES,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_returned": list(response.data.keys())
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @audit_log_event(
        event_type=AuditEvent.UPDATE_NOTIFICATION_PREFERENCES,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_updated": list(request.data.keys())
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @audit_log_event(
        event_type=AuditEvent.READ_NOTIFICATION_PREFERENCES,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "count": len(response.data) if isinstance(response.data, list) else 1
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
