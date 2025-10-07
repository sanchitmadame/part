from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.serializers.account_setup import (
    PinDisableSerializer,
    SetupPINSerializer,
)
from apps.accounts.services.security.pin_service import PinService
from apps.api_portal.views.security.common import SecurityRateThrottle
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.response import CustomResponse

custom_response = CustomResponse()
custom_logger = CustomLogger()


class PinSetupView(APIView):
    """
    Set or update the 6-digit PIN for security settings.
    POST /api/v3/portal/security/pin/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Set or update PIN",
        request_body=SetupPINSerializer,
        responses={200: openapi.Response("PIN created/updated")},
    )
    def post(self, request):
        try:
            serializer = SetupPINSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            service = PinService()
            result = service.create_or_update_pin(
                user=request.user, pin_code=serializer.validated_data["pin"]
            )

            if result.get("success"):
                return custom_response.success_response(
                    data=result.get("data", {}),
                    message=result.get("message", "PIN updated"),
                )
            return custom_response.error_response(
                error_message=result.get("message", "Failed to update PIN"),
                status_code=400,
            )
        except Exception as e:
            custom_logger.log_error(
                e, extra={"user_id": str(request.user.user_id), "error": str(e)}
            )
            return custom_response.error_response(
                error_message="Failed to update PIN", errors=str(e), status_code=500
            )


class PinDisableView(APIView):
    """
    Disable the existing 6-digit PIN.
    POST /api/v3/portal/security/pin/disable/
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [SecurityRateThrottle]

    @swagger_auto_schema(
        tags=["Security"],
        operation_summary="Disable PIN",
        request_body=PinDisableSerializer,
        responses={200: openapi.Response("PIN disabled")},
    )
    def post(self, request):
        try:
            serializer = PinDisableSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            # Only require confirmation flag - no PIN verification needed
            if not serializer.validated_data.get("confirm", False):
                return custom_response.error_response(
                    error_message="Confirmation required to disable PIN",
                    status_code=400,
                )

            service = PinService()
            # Commented out PIN verification - only auth token required now
            result = service.disable_pin(user=request.user)

            if result.get("success"):
                return custom_response.success_response(
                    data=result.get("data", {}),
                    message=result.get("message", "PIN disabled"),
                )
            return custom_response.error_response(
                error_message=result.get("message", "Failed to disable PIN"),
                status_code=400,
            )
        except Exception as e:
            custom_logger.log_error(
                e, extra={"user_id": str(request.user.user_id), "error": str(e)}
            )
            return custom_response.error_response(
                error_message="Failed to disable PIN", errors=str(e), status_code=500
            )
