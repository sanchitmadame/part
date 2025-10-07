from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.serializers.two_factor_serializers import (
    SMSDisableSerializer,
    SMSSetupRequestSerializer,
    SMSVerifySerializer,
)
from apps.accounts.services.security.two_factor_service import TwoFactorService
from apps.api_portal.views.security.common import SecurityRateThrottle
from apps.common.helpers.response import CustomResponse

custom_response = CustomResponse()


class SMSSetupView(APIView):
    """
    Request SMS verification code for 2FA setup.
    POST /api/v3/portal/security/sms/setup/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Request SMS 2FA setup code",
        request_body=SMSSetupRequestSerializer,
        responses={200: openapi.Response("SMS verification code sent")},
    )
    def post(self, request, *args, **kwargs):
        serializer = SMSSetupRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = TwoFactorService(request=request, user=request.user)
        result = service.send_sms_verification_code()
        if result.get("success"):
            return custom_response.success_response(
                data=result.get("data", {}),
                message=result.get("message", "SMS code sent"),
            )
        return custom_response.error_response(
            error_message=result.get("message", "Failed to send SMS code"),
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class SMSVerifyView(APIView):
    """
    Verify SMS code and enable SMS 2FA.
    POST /api/v3/portal/security/sms/verify/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Verify and enable SMS 2FA",
        request_body=SMSVerifySerializer,
        responses={200: openapi.Response("SMS 2FA verified and enabled")},
    )
    def post(self, request, *args, **kwargs):
        serializer = SMSVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = TwoFactorService(request=request, user=request.user)
        result = service.verify_sms(code=serializer.validated_data["code"])
        if result.get("success"):
            return custom_response.success_response(
                data=result.get("data", {}),
                message=result.get("message", "SMS verified"),
            )
        return custom_response.error_response(
            error_message=result.get("message", "Failed to verify SMS"),
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class SMSDisableView(APIView):
    """
    Disable SMS 2FA for the authenticated user.
    POST /api/v3/portal/security/sms/disable/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Disable SMS 2FA",
        request_body=SMSDisableSerializer,
        responses={200: openapi.Response("SMS 2FA disabled")},
    )
    def post(self, request, *args, **kwargs):
        serializer = SMSDisableSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = TwoFactorService(request=request, user=request.user)
        result = service.disable_sms()
        if result.get("success"):
            return custom_response.success_response(
                data=result.get("data", {}),
                message=result.get("message", "SMS disabled"),
            )
        return custom_response.error_response(
            error_message=result.get("message", "Failed to disable SMS 2FA"),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
