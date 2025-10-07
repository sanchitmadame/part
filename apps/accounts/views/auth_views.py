"""
Authentication views for login and password management.
"""
import logging

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, generics, viewsets
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.serializers.auth_serializers import (
    UserLoginTokenObtainPairSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
)
from apps.accounts.serializers.api_key import APIKeySerializer
from apps.accounts.models import APIKey
from apps.accounts.models import User
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.accounts.services.auth_service import PasswordViewActions
from apps.accounts.authentication import CustomJWTAuthentication
from apps.accounts.signals.login_signals import login_success
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.conf import settings
from django.db import transaction
from apps.common.helpers.custom_exception import CustomAPIException
import time

# Initialize common helpers
custom_response = CustomResponse()
custom_logger = CustomLogger()

logger = logging.getLogger(__name__)


class PasswordResetThrottle(AnonRateThrottle):
    """Custom throttle for password reset requests."""
    scope = 'password_reset'
    rate = '5/hour'


class PasswordResetConfirmThrottle(AnonRateThrottle):
    """Custom throttle for password reset confirmation."""
    scope = 'password_reset_confirm'
    rate = '10/hour'


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom login view using JWT tokens.
    """
    serializer_class = UserLoginTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        """
        Override to return standardized CustomResponse format.
        """
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except (InvalidToken, TokenError, CustomAPIException):
            return custom_response.error_response(
                error_message="Invalid email or password.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        # Send login success signal for legacy replication
        try:
            user_id = serializer.validated_data.get("user_id")
            if user_id:
                user = User.objects.get(user_id=user_id)
                login_success.send(sender=self.__class__, user=user)
        except Exception as e:
            logger.error(f"Failed to send login success signal: {e}")

        return custom_response.success_response(
            data=serializer.validated_data,
            message="Login successful",
            status_code=status.HTTP_200_OK,
        )


class RevokeTokenView(APIView):
    """
    Revoke a refresh token.
    """
    @swagger_auto_schema(
        operation_summary="Revoke a refresh token",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "refresh": openapi.Schema(
                    type=openapi.TYPE_STRING, description="The refresh token to revoke"
                )
            },
            required=["refresh"],
        ),
        responses={
            205: openapi.Response("Token revoked successfully"),
            400: "Bad request (e.g. invalid or missing token)",
        },
    )
    def post(self, request, *args, **kwargs):
        try:
            refresh_token = request.data.get("refresh")
            if not refresh_token:
                return custom_response.error_response(
                    error_message="Refresh token is required.",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            token = RefreshToken(refresh_token)
            token.blacklist()
            return custom_response.success_response(
                data={},
                message="Token revoked successfully",
                status_code=status.HTTP_205_RESET_CONTENT
            )
        except Exception:
            return custom_response.error_response(
                error_message="Invalid token.",
                status_code=status.HTTP_400_BAD_REQUEST
            )


class UserPasswordView(viewsets.ViewSet):
    """
    API endpoint for password change using UserPasswordChangeSerializer.
    This is the working implementation from the legacy code.
    """
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def change_password(self, request):
        """
        Change password using UserPasswordChangeSerializer.
        """
        pass_obj = PasswordViewActions(request)
        return pass_obj.change_password()


class LogoutView(APIView):
    """
    View for user logout.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return custom_response.success_response(
                data={},
                message="Successfully logged out.",
                status_code=status.HTTP_205_RESET_CONTENT,
            )
        except KeyError:
            return custom_response.error_response(
                error_message="Missing refresh token.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except TokenError:
            return custom_response.error_response(
                error_message="Invalid or expired token.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )


class PasswordResetRequestView(APIView):
    """
    POST /auth/password/reset/
    Generate a reset token and email it to the user.
    Enhanced with security features:
    - Rate limiting (via DRF throttling)
    - Email enumeration prevention
    - Frontend-compatible URLs
    - HTTPS enforcement
    """
    throttle_classes = [PasswordResetThrottle]
    permission_classes = [AllowAny]
    
    @swagger_auto_schema(
        operation_summary="Request password reset",
        request_body=PasswordResetRequestSerializer,
        responses={
            200: openapi.Response("Password reset email sent (if email exists)"),
            429: "Rate limit exceeded",
        },
    )
    def post(self, request, *args, **kwargs):
        start_time = time.time()
        
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        
        # Always perform the same operations to prevent timing attacks
        user = None
        try:
            user = User.objects.get(primary_email=email)
        except User.DoesNotExist:
            pass
        
        if user:
            # Generate token and send email
            token_generator = PasswordResetTokenGenerator()
            token = token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Use frontend URL from settings
            frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
            reset_link = f"{frontend_url}/reset-password?uid={uid}&token={token}"
            
            # Log the attempt for security monitoring
            logger.info(f"Password reset requested for user {user.user_id} from IP {request.META.get('REMOTE_ADDR')}")
            
            try:
                # Use unified notification service for email
                from apps.notifications.services.notification_service import NotificationService
                notification_service = NotificationService()
                
                result = notification_service.send_notification(
                    template_name='password_reset',
                    recipient={
                        'email': email,
                        'name': getattr(user, 'first_name', '') or 'User',
                    },
                    context={
                        'user_name': getattr(user, 'first_name', '') or 'User',
                        'reset_link': reset_link,
                        'reset_url': reset_link,
                        'url': reset_link,
                        'reset_token': token,
                        'user_email': email,
                    },
                    channel='EMAIL',
                    priority='high'
                )
                
                if not result.get('success'):
                    logger.error(f"Failed to send password reset email: {result.get('message')}")
                    
            except Exception as e:
                logger.error(f"Error sending password reset email: {str(e)}")
        
        # Ensure consistent response time to prevent timing attacks
        elapsed = time.time() - start_time
        if elapsed < 0.5:  # Minimum response time
            time.sleep(0.5 - elapsed)
        
        # Always return success to prevent email enumeration
        return custom_response.success_response(
            data={},
            message="If an account with this email exists, a password reset link has been sent.",
            status_code=status.HTTP_200_OK
        )


class PasswordResetConfirmView(APIView):
    """
    POST /auth/password/reset/confirm/
    Validate token & set new password.
    Enhanced with security features:
    - Rate limiting (via DRF throttling)
    - Token invalidation after use
    - Comprehensive logging
    """
    throttle_classes = [PasswordResetConfirmThrottle]
    permission_classes = [AllowAny]
    
    @swagger_auto_schema(
        operation_summary="Confirm password reset",
        request_body=PasswordResetConfirmSerializer,
        responses={
            200: openapi.Response("Password reset successful"),
            400: "Invalid token or validation error",
            429: "Rate limit exceeded",
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Get user from serializer (already validated)
        user = serializer.validated_data.get('user')
        new_password = serializer.validated_data.get('new_password')
        
        try:
            # Use transaction to ensure atomicity
            with transaction.atomic():
                # Set new password (saves to authentication_methods table)
                user.set_password(new_password)               
                # Log successful password reset
                logger.info(f"Password reset completed for user {user.user_id} from IP {request.META.get('REMOTE_ADDR')}")
                
                # Optional: Send confirmation email
                try:
                    from apps.notifications.services.notification_service import NotificationService
                    notification_service = NotificationService()
                    
                    notification_service.send_notification(
                        template_name='password_reset_confirmation',
                        recipient={
                            'email': user.primary_email,
                            'name': getattr(user, 'first_name', '') or 'User',
                        },
                        context={
                            'user_name': getattr(user, 'first_name', '') or 'User',
                            'reset_time': time.strftime('%Y-%m-%d %H:%M:%S UTC'),
                            'reset_url': f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')}/login"
                        }
                    )
                except Exception as e:
                    logger.error(f"Error sending password reset confirmation email: {str(e)}")
            
            return custom_response.success_response(
                data={},
                message="Password has been reset successfully. Please log in with your new password.",
                status_code=status.HTTP_200_OK
            )
            
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            logger.warning(f"Invalid password reset attempt from IP {request.META.get('REMOTE_ADDR')}")
            return custom_response.error_response(
                error_message="Invalid or expired reset token.",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error during password reset: {str(e)}")
            return custom_response.error_response(
                error_message="An error occurred while resetting your password. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class APIKeyListCreateView(generics.ListCreateAPIView):
    """
    View for listing and creating API keys.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = APIKeySerializer

    def post(self, request, *args, **kwargs):
        user = request.user
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        key = serializer.save(user=user)
        return custom_response.success_response(
            data=self.get_serializer(key).data,
            message="API key created successfully",
            status_code=status.HTTP_201_CREATED
        )

    def get_queryset(self):
        return APIKey.objects.filter(user=self.request.user)


class APIKeyDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    View for retrieving, updating, and deleting API keys.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = APIKeySerializer
    lookup_field = "key_id"

    def get_queryset(self):
        return APIKey.objects.filter(user=self.request.user) 