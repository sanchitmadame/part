"""
Session views for device and session management.
"""
import logging

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.accounts.serializers.session_serializers import (
    SessionSerializer,
    DeviceSerializer,
)

logger = logging.getLogger(__name__)


class SessionListView(generics.ListAPIView):
    """
    View for listing all active sessions.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = SessionSerializer

    @swagger_auto_schema(
        operation_summary="List all active sessions (refresh tokens)",
        responses={200: SessionSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        user = request.user
        qs = OutstandingToken.objects.filter(user=user)
        logger.debug(f"SessionListView: user {user.primary_email} has {qs.count()} tokens")
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return OutstandingToken.objects.filter(user=self.request.user)


class SessionDeleteView(APIView):
    """
    View for revoking a single session.
    """
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Revoke a single session",
        responses={
            204: openapi.Response("Session revoked"),
            400: "Bad request (invalid device_id or user)",
        },
    )
    def delete(self, request, device_id, *args, **kwargs):
        user = request.user
        deleted, _ = OutstandingToken.objects.filter(user=user, id=device_id).delete()
        if not deleted:
            logger.warning(
                f"SessionDeleteView: token {device_id} not found for user {user.primary_email}"
            )
            return Response(
                {"detail": "Session not found."}, status=status.HTTP_400_BAD_REQUEST
            )
        logger.info(
            f"SessionDeleteView: user {user.primary_email} revoked session {device_id}"
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class SessionLogoutAllView(APIView):
    """
    View for logging out from all sessions.
    """
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Logout from all sessions",
        responses={204: openapi.Response("All sessions revoked")},
    )
    def post(self, request, *args, **kwargs):
        user = request.user
        tokens = OutstandingToken.objects.filter(user=user)
        count = tokens.count()
        tokens.delete()
        logger.info(f"SessionLogoutAllView: user {user.primary_email} revoked {count} tokens")
        return Response(status=status.HTTP_204_NO_CONTENT)


class UntrustDeviceView(APIView):
    """
    View for untrusting a device session.
    """
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Untrust a device session",
        responses={204: openapi.Response("Device untrusted")},
    )
    def delete(self, request, device_id, *args, **kwargs):
        logger.info(
            f"UntrustDeviceView: user {request.user.primary_email} untrusted session {device_id}"
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TrustDeviceView(APIView):
    """
    View for trusting a device session.
    """
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Trust a device session",
        responses={204: openapi.Response("Device trusted")},
    )
    def post(self, request, device_id, *args, **kwargs):
        logger.info(
            f"TrustDeviceView: user {request.user.primary_email} trusted session {device_id}"
        )
        return Response(status=status.HTTP_204_NO_CONTENT) 