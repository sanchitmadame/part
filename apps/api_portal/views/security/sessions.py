from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.accounts.serializers.session_serializers import SessionSerializer
from apps.api_portal.views.security.common import SecurityRateThrottle


class SecuritySessionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]
    serializer_class = SessionSerializer

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="List all active sessions (refresh tokens)",
        responses={200: SessionSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return OutstandingToken.objects.filter(user=self.request.user)


class SecuritySessionDeleteView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Revoke a single session",
        responses={204: openapi.Response("Session revoked"), 400: "Session not found"},
    )
    def delete(self, request, device_id, *args, **kwargs):
        user = request.user
        deleted, _ = OutstandingToken.objects.filter(user=user, id=device_id).delete()
        if not deleted:
            return Response(
                {"detail": "Session not found."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class SecuritySessionLogoutAllView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Logout from all sessions",
        responses={204: openapi.Response("All sessions revoked")},
    )
    def post(self, request, *args, **kwargs):
        OutstandingToken.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SecurityTrustDeviceView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Trust a device session",
        responses={204: openapi.Response("Device trusted")},
    )
    def post(self, request, device_id, *args, **kwargs):
        return Response(status=status.HTTP_204_NO_CONTENT)


class SecurityUntrustDeviceView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Untrust a device session",
        responses={204: openapi.Response("Device untrusted")},
    )
    def delete(self, request, device_id, *args, **kwargs):
        return Response(status=status.HTTP_204_NO_CONTENT)
