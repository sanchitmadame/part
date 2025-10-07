import logging
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import UserRateThrottle
from rest_framework import status

from apps.accounts.services.account_setup_service import AccountSetupService
from apps.profiles.services.picture_service import PictureService
from apps.accounts.serializers.account_setup import (
    AccountPortalUnifiedSerializer,
    SetupPINSerializer,
    SetupVerificationRequestSerializer,
    SetupVerificationConfirmSerializer,
    SetupPreferencesSerializer,
    SetupCompleteProfileSerializer,
    PinDisableSerializer,
)
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger

logger = logging.getLogger(__name__)
custom_response = CustomResponse()
custom_logger = CustomLogger()


class SetupRateThrottle(UserRateThrottle):
    """Custom throttle for setup operations: 10 per minute."""
    rate = '10/minute'
    scope = 'setup_operations'


class AccountSetupPortalView(APIView):
    """
    Unified account portal view that provides complete account setup information.
    GET /api/v3/accounts/setup/portal/
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get comprehensive account setup information."""
        custom_response = CustomResponse()
        try:
            user = request.user
            serializer = AccountPortalUnifiedSerializer(user, context={'request': request})
            
            
            return custom_response.success_response(
                data=serializer.data,
                message="Account setup data retrieved successfully"
            )
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "user_id": str(request.user.user_id) if request.user.is_authenticated else None,
                    "error": str(e)
                }
            )
            return custom_response.error_response(
                error_message="Failed to retrieve account setup data",
                errors=str(e),
                status_code=500
            )


class SetupPINView(APIView):
    """
    Handle PIN creation in setup flow.
    POST /api/v3/accounts/setup/pin/
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [SetupRateThrottle]
    
    def post(self, request):
        """Create or update PIN in setup flow."""
        custom_response = CustomResponse()
        try:
            serializer = SetupPINSerializer(data=request.data)
            if not serializer.is_valid():
                return custom_response.error_response(
                    error_message="Invalid PIN data",
                    errors=serializer.errors,
                    status_code=400
                )
            
            setup_service = AccountSetupService()
            result = setup_service.create_or_update_pin(
                user=request.user,
                pin_code=serializer.validated_data['pin']
            )
            
            if result['success']:
                return custom_response.success_response(
                    data=result['data'],
                    message=result['message']
                )
            else:
                return custom_response.error_response(
                    error_message=result['message'],
                    status_code=400
                )
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "user_id": str(request.user.user_id),
                    "error": str(e)
                }
            )
            return custom_response.error_response(
                error_message="Failed to create PIN",
                errors=str(e),
                status_code=500
            )


class SetupVerificationView(APIView):
    """
    Handle verification code operations in setup flow.
    POST /api/v3/accounts/setup/verification/send/ - Send verification code
    POST /api/v3/accounts/setup/verification/confirm/ - Confirm verification code
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [SetupRateThrottle]
    
    def post(self, request):
        """Send verification code."""
        custom_response = CustomResponse()
        try:
            serializer = SetupVerificationRequestSerializer(
                data=request.data, 
                context={'request': request}
            )
            if not serializer.is_valid():
                return custom_response.error_response(
                    error_message="Invalid verification request",
                    errors=serializer.errors,
                    status_code=400
                )
            
            setup_service = AccountSetupService()
            result = setup_service.send_verification_code(
                user=request.user,
                verification_type=serializer.validated_data['type']
            )
            
            if result['success']:
                return custom_response.success_response(
                    data=result.get('data', {}),
                    message=result['message']
                )
            else:
                return custom_response.error_response(
                    error_message=result['message'],
                    status_code=400
                )
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "user_id": str(request.user.user_id),
                    "error": str(e)
                }
            )
            return custom_response.error_response(
                error_message="Failed to send verification code",
                errors=str(e),
                status_code=500
            )


class SetupVerificationConfirmView(APIView):
    """
    Handle verification code confirmation in setup flow.
    POST /api/v3/accounts/setup/verification/confirm/
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [SetupRateThrottle]
    
    def post(self, request):
        """Confirm verification code."""
        custom_response = CustomResponse()
        try:
            serializer = SetupVerificationConfirmSerializer(data=request.data)
            if not serializer.is_valid():
                return custom_response.error_response(
                    error_message="Invalid verification data",
                    errors=serializer.errors,
                    status_code=400
                )
            
            setup_service = AccountSetupService()
            result = setup_service.verify_code_and_update_status(
                user=request.user,
                verification_type=serializer.validated_data['type'],
                code=serializer.validated_data['code']
            )
            
            if result['success']:
                return custom_response.success_response(
                    data=result.get('data', {}),
                    message=result['message']
                )
            else:
                return custom_response.error_response(
                    error_message=result['message'],
                    status_code=400
                )
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "user_id": str(request.user.user_id),
                    "error": str(e)
                }
            )
            return custom_response.error_response(
                error_message="Failed to verify code",
                errors=str(e),
                status_code=500
            )


class SetupPreferencesView(APIView):
    """
    Handle user preferences setup.
    PUT /api/v3/accounts/setup/preferences/
    """
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        """Update user preferences in setup flow."""
        custom_response = CustomResponse()
        try:
            serializer = SetupPreferencesSerializer(data=request.data)
            if not serializer.is_valid():
                return custom_response.error_response(
                    error_message="Invalid preferences data",
                    errors=serializer.errors,
                    status_code=400
                )
            
            setup_service = AccountSetupService()
            result = setup_service.update_preferences(
                user=request.user,
                preferences_data=serializer.validated_data
            )
            
            if result['success']:
                return custom_response.success_response(
                    data=result.get('data', {}),
                    message=result['message']
                )
            else:
                return custom_response.error_response(
                    error_message=result['message'],
                    status_code=400
                )
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "user_id": str(request.user.user_id),
                    "error": str(e)
                }
            )
            return custom_response.error_response(
                error_message="Failed to update preferences",
                errors=str(e),
                status_code=500
            )


class SetupCompleteProfileView(APIView):
    """
    Handle complete profile setup including addresses.
    PUT /api/v3/accounts/setup/profile/
    """
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        """Update complete profile information including addresses."""
        custom_response = CustomResponse()
        try:
            serializer = SetupCompleteProfileSerializer(data=request.data)
            if not serializer.is_valid():
                return custom_response.error_response(
                    error_message="Invalid profile data",
                    errors=serializer.errors,
                    status_code=400
                )
            
            # Separate profile data from addresses
            profile_data = {
                key: value for key, value in serializer.validated_data.items()
                if key != 'addresses'
            }
            addresses_data = serializer.validated_data.get('addresses', [])
            
            setup_service = AccountSetupService()
            result = setup_service.update_complete_profile(
                user=request.user,
                profile_data=profile_data,
                addresses_data=addresses_data
            )
            
            if result['success']:
                return custom_response.success_response(
                    data=result.get('data', {}),
                    message=result['message']
                )
            else:
                return custom_response.error_response(
                    error_message=result['message'],
                    status_code=400
                )
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "user_id": str(request.user.user_id),
                    "error": str(e)
                }
            )
            return custom_response.error_response(
                error_message="Failed to update profile",
                errors=str(e),
                status_code=500
            )


class SetupProgressView(APIView):
    """
    Get account setup progress.
    GET /api/v3/accounts/setup/progress/
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get account setup progress information."""
        custom_response = CustomResponse()
        try:
            setup_service = AccountSetupService()
            result = setup_service.get_setup_progress(request.user)
            
            if result['success']:
                return custom_response.success_response(
                    data=result['data'],
                    message="Setup progress retrieved successfully"
                )
            else:
                return Response(
                )
            
        except Exception as e:
            return custom_response.error_response(
                error_message="Failed to retrieve account setup data",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ProfilePictureUploadView(APIView):
    """
    Handle profile picture upload during account setup.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Upload profile picture",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'profile_picture': openapi.Schema(
                    type=openapi.TYPE_FILE,
                    description='Profile picture file (JPEG, PNG, WebP, max 5MB)'
                )
            },
            required=['profile_picture']
        ),
        responses={
            200: openapi.Response(
                description="Profile picture uploaded successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'message': openapi.Schema(type=openapi.TYPE_STRING),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'document_id': openapi.Schema(type=openapi.TYPE_STRING),
                                'profile_picture_url': openapi.Schema(type=openapi.TYPE_STRING),
                                'file_size': openapi.Schema(type=openapi.TYPE_INTEGER)
                            }
                        )
                    }
                )
            ),
            400: openapi.Response(description="Invalid file or validation error"),
            500: openapi.Response(description="Upload failed")
        }
    )
    def post(self, request):
        """Upload profile picture."""
        try:
            if 'profile_picture' not in request.FILES:
                return custom_response.error_response(
                    error_message="No profile picture file provided",
                    status_code=400
                )
            
            picture_file = request.FILES['profile_picture']
            picture_service = PictureService()
            
            result = picture_service.upload_profile_picture(
                user_id=str(request.user.user_id),
                image_file=picture_file
            )
            
            if result['success']:
                return custom_response.success_response(
                    data=result['data'],
                    message=result['message']
                )
            else:
                return custom_response.error_response(
                    error_message=result['message'],
                    status_code=400
                )
                
        except Exception as e:
            return custom_response.error_response(
                error_message=f"Profile picture upload failed: {str(e)}",
                status_code=500
            )
    
    @swagger_auto_schema(
        operation_description="Get current profile picture URL",
        responses={
            200: openapi.Response(
                description="Profile picture URL retrieved",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'profile_picture_url': openapi.Schema(
                                    type=openapi.TYPE_STRING,
                                    nullable=True
                                ),
                                'document_id': openapi.Schema(
                                    type=openapi.TYPE_STRING,
                                    nullable=True
                                ),
                                'uploaded_at': openapi.Schema(
                                    type=openapi.TYPE_STRING,
                                    nullable=True
                                )
                            }
                        )
                    }
                )
            )
        }
    )
    def get(self, request):
        """Get current profile picture URL."""
        try:
            picture_service = PictureService()
            
            result = picture_service.get_profile_picture_url(
                user_id=str(request.user.user_id)
            )
            
            return custom_response.success_response(
                data=result['data'],
                message=result['message']
            )
            
        except Exception as e:
            return custom_response.error_response(
                error_message=f"Profile picture retrieval failed: {str(e)}",
                status_code=500
            )
    
    @swagger_auto_schema(
        operation_description="Delete profile picture",
        responses={
            200: openapi.Response(
                description="Profile picture deleted successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'message': openapi.Schema(type=openapi.TYPE_STRING)
                    }
                )
            )
        }
    )
    def delete(self, request):
        """Delete profile picture."""
        try:
            picture_service = PictureService()
            
            result = picture_service.delete_profile_picture(
                user_id=str(request.user.user_id)
            )
            
            return custom_response.success_response(
                data={},
                message=result['message']
            )
            
        except Exception as e:
            return custom_response.error_response(
                error_message=f"Profile picture deletion failed: {str(e)}",
                status_code=500
            )


