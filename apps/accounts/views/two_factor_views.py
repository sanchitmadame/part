"""
Two-factor authentication views for TOTP, SMS, and backup codes.
"""
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, permissions
from rest_framework.views import APIView

from apps.accounts.services.two_factor_service import TwoFactorService
from apps.accounts.serializers.two_factor_serializers import (
    TwoFAStatusSerializer,
    BackupCodeGenerateSerializer,
    BackupCodeVerifySerializer,
)
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.custom_exception import CustomAPIException

# Initialize common helpers
custom_response = CustomResponse()
custom_logger = CustomLogger()


class TwoFAStatusView(APIView):
    """
    Get current 2FA status for the authenticated user.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Get 2FA status",
        responses={200: TwoFAStatusSerializer()}
    )
    def get(self, request, *args, **kwargs):
        service = TwoFactorService(request=request, user=request.user)
        result = service.get_2fa_status(str(request.user.user_id))
        
        if result.get('success'):
            return custom_response.success_response(
                data=result['data'],
                message=result['message']
            )
        else:
            return custom_response.error_response(
                error_message=result.get('message', 'Failed to get 2FA status'),
                status_code=status.HTTP_400_BAD_REQUEST
            )


class BackupCodeGenerateView(APIView):
    """
    Generate backup codes for 2FA recovery.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Generate backup codes",
        request_body=BackupCodeGenerateSerializer,
        responses={200: BackupCodeGenerateSerializer()}
    )
    def post(self, request, *args, **kwargs):
        serializer = BackupCodeGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        service = TwoFactorService(request=request, user=request.user)
        result = service.generate_backup_codes(
            str(request.user.user_id),
            serializer.validated_data.get('count', 10)
        )
        
        if result.get('success'):
            return custom_response.success_response(
                data=result['data'],
                message=result['message']
            )
        else:
            return custom_response.error_response(
                error_message=result.get('message', 'Failed to generate backup codes'),
                status_code=status.HTTP_400_BAD_REQUEST
            )


class BackupCodeVerifyView(APIView):
    """
    Verify a backup code for 2FA.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Verify backup code",
        request_body=BackupCodeVerifySerializer,
        responses={200: openapi.Response("Backup code verified")}
    )
    def post(self, request, *args, **kwargs):
        serializer = BackupCodeVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        service = TwoFactorService(request=request, user=request.user)
        result = service.verify_backup_code(
            str(request.user.user_id),
            serializer.validated_data['code']
        )
        
        if result.get('success'):
            return custom_response.success_response(
                data=result['data'],
                message=result['message']
            )
        else:
            return custom_response.error_response(
                error_message=result.get('message', 'Failed to verify backup code'),
                status_code=status.HTTP_400_BAD_REQUEST
            )