from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import permissions, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.serializers.two_factor_serializers import (
    TOTPDisableSerializer,
    TOTPSetupSerializer,
    TOTPVerifySerializer,
)
from apps.accounts.services.security.two_factor_service import TwoFactorService
from apps.api_portal.views.security.common import SecurityRateThrottle
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.response import CustomResponse

custom_response = CustomResponse()
custom_logger = CustomLogger()


class AuthenticatorSetupView(APIView):
    """
    Start TOTP (Authenticator App) setup for the authenticated user.
    POST /api/v3/portal/security/authenticator/setup/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Set up Authenticator App (TOTP)",
        responses={200: TOTPSetupSerializer()},
    )
    def post(self, request, *args, **kwargs):
        try:
            service = TwoFactorService(request=request, user=request.user)
            result = service.setup_authenticator(request.user)
            if result.get("success"):
                return custom_response.success_response(
                    data=result["data"], message=result["message"]
                )
            return custom_response.error_response(
                error_message=result.get("message", "Failed to setup authenticator"),
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return custom_response.error_response(
                error_message=str(e), status_code=status.HTTP_400_BAD_REQUEST
            )


class AuthenticatorVerifyView(APIView):
    """
    Verify TOTP code and enable Authenticator App.
    POST /api/v3/portal/security/authenticator/verify/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Verify and enable TOTP 2FA",
        request_body=TOTPVerifySerializer,
        responses={200: openapi.Response("TOTP verified and enabled")},
    )
    def post(self, request, *args, **kwargs):
        serializer = TOTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = TwoFactorService(request=request, user=request.user)
        result = service.verify_authenticator_setup(
            request.user, serializer.validated_data["code"]
        )
        if result.get("success"):
            return custom_response.success_response(
                data=result["data"], message=result["message"]
            )
        return custom_response.error_response(
            error_message=result.get("message", "Failed to verify TOTP"),
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class AuthenticatorDisableView(APIView):
    """
    Disable Authenticator App (TOTP) for the authenticated user.
    POST /api/v3/portal/security/authenticator/disable/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Disable TOTP 2FA",
        request_body=TOTPDisableSerializer,
        responses={200: openapi.Response("TOTP disabled")},
    )
    def post(self, request, *args, **kwargs):
        serializer = TOTPDisableSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = TwoFactorService(request=request, user=request.user)
        result = service.disable_authenticator(request.user)
        if result.get("success"):
            return custom_response.success_response(
                data=result["data"], message=result["message"]
            )
        return custom_response.error_response(
            error_message=result.get("message", "Failed to disable TOTP"),
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class AuthenticatorStatusView(APIView):
    """
    Get Authenticator App (TOTP) status for the authenticated user.
    GET /api/v3/portal/security/authenticator/status/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Get TOTP status",
        responses={200: openapi.Response("TOTP status retrieved")},
    )
    def get(self, request, *args, **kwargs):
        service = TwoFactorService(request=request, user=request.user)
        result = service.get_authenticator_status(request.user)
        if result.get("success"):
            return custom_response.success_response(
                data=result["data"], message=result["message"]
            )
        return custom_response.error_response(
            error_message=result.get("message", "Failed to get TOTP status"),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
