import logging

from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.authentication import CustomJWTAuthentication
from apps.profiles.services.profile_service import (
    get_user_profile
)
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent

logger = logging.getLogger(__name__)


class ProfileDetailView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /profiles/me/ - Retrieve or update the authenticated user's profile details."""

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileDetailSerializer

    # @swagger_auto_schema(
    #     operation_summary="Get current user's profile detail",
    #     responses={200: ProfileDetailSerializer()},
    # )
    @audit_log_event(
        event_type=AuditEvent.READ_PROFILE_DETAILS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "fields_returned": list(response.data.keys())
        }
    )
    def get(self, request, *args, **kwargs):
        profile, created = get_user_profile(request.user)
        logger.debug(
            f"ProfileDetailView: user {request.user.user_id} get profile (created={created})"
        )
        # --- Audit Log for profile read ---
        return Response(self.get_serializer(profile).data)

    # @swagger_auto_schema(
    #     operation_summary="Update current user's profile detail",
    #     request_body=ProfileDetailSerializer,
    #     responses={200: ProfileDetailSerializer()},
    # )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_PROFILE_DETAILS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "fields_updated": list(request.data.keys())
        }
    )
    def patch(self, request, *args, **kwargs):
        profile, created = get_user_profile(request.user)
        logger.debug(
            f"ProfileDetailView: user {request.user.user_id} patch profile with data {request.data}"
        )
        serializer = self.get_serializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        logger.info(
            "ProfileDetailView: user {user_id} profile updated",
            extra={
                "user_id": request.user.user_id,
                "fields_updated": list(request.data.keys()),
                "request_id": getattr(request, "id", None),
            },
        )
        # --- Audit Log for profile update ---
        return Response(serializer.data)
