from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from apps.profiles.models.user_verification import UserVerification
from apps.profiles.serializers.user_verification import UserVerificationSerializer
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent


class UserVerificationViewSet(viewsets.ModelViewSet):
    serializer_class = UserVerificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserVerification.objects.filter(user=self.request.user)

    @audit_log_event(
        event_type=AuditEvent.READ_KYC_STATUS,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_returned": list(response.data.keys())
        },
    )
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_queryset().first()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @audit_log_event(
        event_type=AuditEvent.KYC_SUBMISSION_UPDATED,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_updated": list(request.data.keys())
        },
    )
    def partial_update(self, request, *args, **kwargs):
        instance = self.get_queryset().first()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @audit_log_event(
        event_type=AuditEvent.KYC_SUBMISSION_UPDATED,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "fields_updated": list(request.data.keys())
        },
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
