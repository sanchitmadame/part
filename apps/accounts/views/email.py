import logging

from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.jwt_settings import DynamicRefreshToken


from apps.accounts.models import EmailLog, User
from apps.accounts.services import create_and_send_email_code
from apps.accounts.services.email_service import UserEmailView
from apps.accounts.tasks.email_notification import send_signup_email_notification_task
from apps.accounts.models.active_profile import ActiveProfile

from apps.accounts.serializers import (
    ResendEmailSerializer,
)
from apps.common.crypto.fernet import ManageFernet
from apps.accounts.serializers.email import EmailVerificationRequestSerializer, EmailVerificationConfirmSerializer
from apps.accounts.serializers.auth_serializers import PhoneVerificationRequestSerializer, PhoneVerificationConfirmSerializer
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.accounts.models.user_role import UserRole

# Initialize common helpers
custom_response = CustomResponse()
custom_logger = CustomLogger()

logger = logging.getLogger(__name__)


class UserEmailViewSet(viewsets.ModelViewSet):
    """
    Consolidated email verification ViewSet.
    """
    permission_classes = [AllowAny]

    def user_email_verify(self, request):
        """
        Verify user email using verification code.
        :param request: HTTP request with verification code
        :return: JSON response
        """
        auth_obj = UserEmailView(request)
        return auth_obj.email_verify()

    def resend_email_verification(self, request):
        """
        Resend email verification to user.
        :param request: HTTP request with user email
        :return: JSON response
        """
        auth_obj = UserEmailView(request)
        return auth_obj.resend_email_verification()


class VerifyEmailView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        # Handle GET requests for email verification (same logic as POST)
        return self.verify_email(request)
    
    def post(self, request):
        # Handle POST requests for email verification
        return self.verify_email(request)
    
    def verify_email(self, request):
        try:
            code = request.GET.get("code")
            redirect_path = request.GET.get("redirect")

            if not code:
                return custom_response.error_response(
                    error_message="Verification code is required.",
                    status_code=400,
                )

            # --- Decrypt the code ---
            mf = ManageFernet()

            try:
                uid, email = mf.decrypt(code.encode("utf-8"))
                if not uid or not email:
                    raise ValueError("Decrypted code missing uid or email")
            except Exception as e:
                custom_logger.log_error(e, service_name="VerifyEmailView", extra={"step": "Fernet decrypt failed"})
                return custom_response.error_response(
                    error_message="Invalid verification code format.",
                    status_code=400,
                )

            # --- Get user ---
            try:
                user = User.objects.get(user_id=uid, primary_email=email)
            except User.DoesNotExist:
                custom_logger.log_error(Exception(f"User not found for uid={uid}, email={email}"), service_name="VerifyEmailView")
                return custom_response.error_response(
                    error_message="User not found.",
                    status_code=400,
                )

            if user.email_verified:
                return custom_response.error_response(
                    error_message="Email already verified.",
                    status_code=400,
                )

            # --- Check EmailLog ---
            log = EmailLog.objects.filter(
                user_email=user.primary_email, unique_code=code
            ).last()
            if not log or log.unique_code != code:
                custom_logger.log_error(Exception("Invalid or reused verification code attempt."), service_name="VerifyEmailView")
                return custom_response.error_response(
                    error_message="Invalid verification code.",
                    status_code=400,
                )

            current_time = timezone.now()
            if current_time > log.expires_at or log.is_expired:
                custom_logger.log_error(Exception("Verification code expired."), service_name="VerifyEmailView")
                return custom_response.error_response(
                    error_message="Verification code has expired.",
                    status_code=400,
                )

            # --- Activate user, mark code as used ---
            log.is_expired = True
            log.save()

            user.is_active = True
            user.email_verified = True
            user.save()

            # --- Issue JWT tokens using new User model ---
            try:

                refresh = DynamicRefreshToken.for_user(user)
                refresh["user_id"] = str(user.user_id)
                refresh["primary_email"] = user.primary_email

                
                user_roles = UserRole.objects.filter(user=user, status="ACTIVE")
                
                active_profiles_qs = ActiveProfile.objects.filter(user=user, is_active=True)
                
                active_profiles = []
                active_profile_data = {}
                
                if user_roles.exists():
                    # Use UserRole data with proper foreign key relationship
                    first_role = user_roles.first()
                    active_profiles = [str(ur.profile.account_role_id) for ur in user_roles]
                    
                    # Access profile directly through foreign key relationship
                    profile = first_role.profile  # This is the AccountRole object
                    persona = profile.persona     # This is the Persona object
                    
                    active_profile_data = {
                        "id": str(profile.account_role_id),
                        "name": profile.display_name,
                        "persona": persona.display_name,
                        "persona_id": str(persona.persona_id),
                    }
                    
                elif active_profiles_qs.exists():
                    # Fallback to ActiveProfile data
                    active_profile_obj = active_profiles_qs.first()
                    if active_profile_obj.profile.exists():
                        profile = active_profile_obj.profile.first()
                        persona = active_profile_obj.persona.first() if active_profile_obj.persona.exists() else None                        
                        active_profiles = [str(profile.account_role_id)]
                        active_profile_data = {
                            "id": str(profile.account_role_id),
                            "name": profile.display_name,
                            "persona": persona.display_name if persona else "OWNER",
                            "persona_id": str(persona.persona_id) if persona else str(profile.account_role_id),
                        }
                else:
                    active_profiles = []
                    active_profile_data = {
                        "id": None,
                        "name": "No Active Profile",
                        "persona": "No Persona Assigned",
                        "persona_id": None,
                    }

                refresh["active_profile"] = active_profile_data
                refresh["active_profiles"] = active_profiles
                
                response_data = {
                    "detail": "Email verified successfully.",
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                    "user_id": str(user.user_id),
                    "primary_email": user.primary_email,
                    "active_profiles": active_profiles,
                    "active_profile": active_profile_data,
                }
                
            except Exception as e:
                custom_logger.log_error(e, service_name="VerifyEmailView", extra={"step": "JWT token generation"})
                response_data = {
                    "user_id": str(user.user_id),
                    "primary_email": user.primary_email,
                    "active_profiles": [],
                    "active_profile": None,
                }

            response_data["detail"] = "Email verified successfully."

            # Optionally include redirect_path for frontend navigation
            if redirect_path:
                response_data["redirect_path"] = redirect_path

            return custom_response.success_response(
                data=response_data,
                message="Email verified successfully.",
                status_code=200,
            )

        except Exception as e:
            custom_logger.log_error(e, service_name="VerifyEmailView")
            return custom_response.error_response(
                error_message=f"Internal server error: {str(e)}",
                status_code=500,
            )


class ResendVerifyEmail(APIView):
    permission_classes = [permissions.AllowAny]  # allow unauthenticated

    def post(self, request):
        serializer = ResendEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        redirect_path = serializer.validated_data.get("redirect_path") or request.data.get("redirect_path", None)

        try:
            user = User.objects.get(primary_email=email)
        except User.DoesNotExist:
            return custom_response.success_response(
                data={},
                message="If an account with this email exists, a confirmation email has been sent.",
                status_code=status.HTTP_200_OK
            )
        if user.email_verified:
            return custom_response.error_response(
                error_message="Email already verified.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Use Celery task for asynchronous email sending
        from django.db import transaction
        try:
            def _queue_email_task():
                try:
                    send_signup_email_notification_task.delay(
                        str(user.user_id),
                        user.primary_email,
                        None,  # No password needed for resend
                        redirect_path,
                        'verification'
                    )
                    logger.info(f"Queued verification email for {user.primary_email}")
                except Exception as e:
                    custom_logger.log_error(e, service_name="ResendVerifyEmail", extra={"email": user.primary_email})
                    raise

            transaction.on_commit(_queue_email_task)
        except Exception as e:
            custom_logger.log_error(e, service_name="ResendVerifyEmail", extra={"email": user.primary_email})
            return custom_response.error_response(
                error_message="Failed to send verification email. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return custom_response.success_response(
            data={},
            message="If an account with this email exists, a confirmation email has been sent.",
            status_code=status.HTTP_200_OK,
        )


# Alias for backwards compatibility with urls.py
ResendEmailConfirmationView = ResendVerifyEmail

class EmailVerificationRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = EmailVerificationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.get(primary_email=email)
        create_and_send_email_code(user, email)
        return custom_response.success_response(
            data={},
            message="Verification code sent.",
            status_code=status.HTTP_200_OK
        )

class EmailVerificationConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = EmailVerificationConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return custom_response.success_response(
            data={},
            message="Email verified successfully.",
            status_code=status.HTTP_200_OK
        )

class PhoneVerificationRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PhoneVerificationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone_number"]
        user = User.objects.get(phone_number=phone)
        from apps.accounts.services import create_and_send_phone_code
        create_and_send_phone_code(user, phone)
        return custom_response.success_response(
            data={},
            message="Verification code sent.",
            status_code=status.HTTP_200_OK
        )

class PhoneVerificationConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PhoneVerificationConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return custom_response.success_response(
            data={},
            message="Phone verified successfully.",
            status_code=status.HTTP_200_OK
        )
