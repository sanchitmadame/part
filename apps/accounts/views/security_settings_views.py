"""
Security Settings Views

DRF views for managing user-specific security policies including JWT lifetimes,
session timeouts, and lockout policies.
"""

import logging
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.exceptions import ValidationError
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from apps.accounts.models import User
from apps.accounts.serializers.user_security_settings import (
    UserSecuritySettingsSerializer,
    UserSecuritySettingsUpdateSerializer,
    UserSecuritySettingsResponseSerializer,
    ResetUserSecuritySettingsSerializer,
)
from apps.accounts.services.user_security_policy_service import UserSecurityPolicyService
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.custom_exception import CustomAPIException

logger = logging.getLogger(__name__)
custom_response = CustomResponse()


class UserSecuritySettingsViewSet(ViewSet):
    """
    ViewSet for managing user-specific security settings.
    
    Provides endpoints for:
    - Viewing current user's security settings
    - Updating user's security settings
    - Resetting user's settings to defaults
    """
    
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return empty queryset since we're using service layer."""
        return User.objects.none()
    
    @swagger_auto_schema(
        operation_summary="Get current user's security settings",
        operation_description="Retrieve the current user's security settings including JWT lifetimes, session timeouts, and lockout policies.",
        responses={
            200: openapi.Response(
                description="User security settings retrieved successfully",
                schema=UserSecuritySettingsResponseSerializer
            ),
            401: "Unauthorized - User not authenticated",
        },
        tags=['User Security Settings']
    )
    def list(self, request):
        """
        Get current user's security settings.
        """
        try:
            user = request.user
            
            # Get user's security settings
            user_settings = UserSecurityPolicyService.get_user_security_settings(user)
            
            # Serialize the data
            response_data = {
                'user_security_settings': UserSecuritySettingsSerializer(user_settings).data
            }
            
            return custom_response.success_response(
                data=response_data,
                message="User security settings retrieved successfully"
            )
            
        except Exception as e:
            logger.error(f"Error retrieving user security settings: {e}")
            return custom_response.error_response(
                error_message="Failed to retrieve user security settings",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_summary="Update user's security settings",
        operation_description="Update the current user's security settings. Only provided fields will be updated.",
        request_body=UserSecuritySettingsUpdateSerializer,
        responses={
            200: openapi.Response(
                description="User security settings updated successfully",
                schema=UserSecuritySettingsResponseSerializer
            ),
            400: "Bad request - Invalid data provided",
            401: "Unauthorized - User not authenticated",
        },
        tags=['User Security Settings']
    )
    @action(detail=False, methods=['put'], url_path='update')
    def update_settings(self, request):
        """
        Update user's security settings.
        
        Updates the user's security settings with the provided data.
        Only provided fields will be updated.
        """
        try:
            serializer = UserSecuritySettingsUpdateSerializer(data=request.data)
            if not serializer.is_valid():
                return custom_response.error_response(
                    error_message="Validation failed",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors
                )
            
            validated_data = serializer.validated_data
            user = request.user
            
            # Update user's security settings
            updated_settings = UserSecurityPolicyService.update_user_security_settings(
                user=user, **validated_data
            )
            
            # Get current settings for response
            current_settings = UserSecurityPolicyService.get_user_security_settings(user)
            
            response_data = {
                'user_security_settings': UserSecuritySettingsSerializer(current_settings).data
            }
            
            return custom_response.success_response(
                data=response_data,
                message="User security settings updated successfully"
            )
            
        except ValidationError as e:
            logger.warning(f"Validation error updating user security settings: {e}")
            return custom_response.error_response(
                error_message="Validation failed",
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=e.detail if hasattr(e, 'detail') else str(e)
            )
        except Exception as e:
            logger.error(f"Error updating user security settings: {e}")
            return custom_response.error_response(
                error_message="Failed to update user security settings",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_summary="Reset user's security settings to defaults",
        operation_description="Reset the current user's security settings to their default values.",
        request_body=ResetUserSecuritySettingsSerializer,
        responses={
            200: openapi.Response(
                description="User security settings reset successfully",
                schema=UserSecuritySettingsResponseSerializer
            ),
            400: "Bad request - Invalid data provided",
            401: "Unauthorized - User not authenticated",
        },
        tags=['User Security Settings']
    )
    @action(detail=False, methods=['post'], url_path='reset')
    def reset_to_defaults(self, request):
        """
        Reset user's security settings to defaults.
        """
        try:
            serializer = ResetUserSecuritySettingsSerializer(data=request.data)
            if not serializer.is_valid():
                return custom_response.error_response(
                    error_message="Validation failed",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors
                )
            
            user = request.user
            
            # Reset user's security settings to defaults
            reset_settings = UserSecurityPolicyService.reset_user_security_settings_to_defaults(user)
            
            # Get current settings for response
            current_settings = UserSecurityPolicyService.get_user_security_settings(user)
            
            response_data = {
                'user_security_settings': UserSecuritySettingsSerializer(current_settings).data
            }
            
            return custom_response.success_response(
                data=response_data,
                message="User security settings reset to defaults successfully"
            )
            
        except ValidationError as e:
            logger.warning(f"Validation error resetting user security settings: {e}")
            return custom_response.error_response(
                error_message="Validation failed",
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=e.detail if hasattr(e, 'detail') else str(e)
            )
        except Exception as e:
            logger.error(f"Error resetting user security settings: {e}")
            return custom_response.error_response(
                error_message="Failed to reset user security settings",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_summary="Clear user's security settings cache",
        operation_description="Clear the cache for user's security settings. Useful for testing or troubleshooting.",
        responses={
            200: "Cache cleared successfully",
            401: "Unauthorized - User not authenticated",
        },
        tags=['User Security Settings']
    )
    @action(detail=False, methods=['post'], url_path='clear-cache')
    def clear_cache(self, request):
        """
        Clear user's security settings cache.
        """
        try:
            user = request.user
            UserSecurityPolicyService.clear_user_cache(user)
            
            return custom_response.success_response(
                data={},
                message="User security settings cache cleared successfully"
            )
            
        except Exception as e:
            logger.error(f"Error clearing user security settings cache: {e}")
            return custom_response.error_response(
                error_message="Failed to clear user security settings cache",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
