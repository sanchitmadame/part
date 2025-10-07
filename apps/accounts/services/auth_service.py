import logging

from django.contrib.auth.hashers import make_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.authentication import CustomJWTAuthentication
from apps.accounts.helpers.account_helper import (
    create_or_update_user_profile,
    create_user_role_and_active_profile,
    log_login_attempt,
    save_authentication_method,
    save_password_history,
    save_user_device,
)
from apps.accounts.signals import create_legacy_user_auth
from apps.accounts.models import User
from apps.accounts.serializers.auth_serializers import (
    PasswordResetConfirmSerializer,
    UserLoginRequestSerializer,
    UserLoginTokenObtainPairSerializer,
    UserPasswordChangeSerializer,
)
from apps.accounts.serializers.registration_serializers import UserSignUpSerializer
from apps.accounts.tasks.email_notification import (
    send_reset_password_mail,
    send_signup_email_notification_task,
)
from apps.audit.constants.audit_events import AuditEvent
from apps.audit.services.audit_log_service import log_event
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.custom_exception import CustomAPIException
from apps.common.helpers.response import CustomResponse


class UserAccountView:
    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()

    def __init__(self, _request):
        self._request = _request

    def user_login(self):
        try:
            if hasattr(self._request, "_middleware_response"):
                return self._request._middleware_response
            serializer = UserLoginRequestSerializer(data=self._request.data)
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.data
            email = validated_data.get("primary_email")
            password = validated_data.get("password")
            serializer = UserLoginTokenObtainPairSerializer(
                data={"primary_email": email, "password": password},
                context={"request": self._request},
            )
            if serializer.is_valid():
                # Audit log for successful login
                user = User.objects.get(primary_email=email)
                log_event(
                    actor=user,
                    event_type=AuditEvent.LOGIN_SUCCESS,
                    request=self._request,
                    details={"method": "PASSWORD"},
                    log_type="AUTH",
                )
                return UserAccountView.cust_response.success_response(
                    serializer.validated_data, "User Logged In successfully", 200
                )
            else:
                return UserAccountView.cust_response.error_response(
                    {}, serializer.errors, 400
                )

        except CustomAPIException as ce:
            user = User.objects.filter(primary_email=email).first()
            log_event(
                actor=user,
                event_type=AuditEvent.LOGIN_FAILURE,
                request=self._request,
                details={"reason": ce.detail["message"], "email": email},
                log_type="AUTH",
            )
            log_login_attempt(
                email=email,
                ip_address=self._request.META.get("HTTP_X_FORWARDED_FOR")
                or self._request.META.get("REMOTE_ADDR"),
                user_agent=self._request.META.get("HTTP_USER_AGENT", ""),
                was_successful=False,
                failure_reason=ce.detail["message"],
            )
            return UserAccountView.cust_response.error_response(
                {}, ce.detail["message"], ce.status_code
            )

        except Exception as e:
            log_event(
                actor=None,
                event_type=AuditEvent.LOGIN_FAILURE,
                request=self._request,
                details={
                    "reason": str(e),
                    "email": email if "email" in locals() else None,
                },
                log_type="AUTH",
            )
            UserAccountView.custom_logger.log_error(
                self._request, e, service_name="PartmentAccount"
            )
            return UserAccountView.cust_response.error_response({}, str(e), 500)

    def user_register(self):
        try:
            serializer = UserSignUpSerializer(
                data=self._request.data, context={"request": self._request.data}
            )
            if serializer.is_valid():
                with transaction.atomic():
                    user = serializer.save()
                    user.save()
                    password = make_password(self._request.data.get("password"))
                    # Profile creation now happens in serializer.save() like legacy
                    transaction.on_commit(
                        lambda: create_or_update_user_profile(user, self._request.data)
                    )
                    transaction.on_commit(
                        lambda: save_password_history(str(user.user_id), password)
                    )
                    transaction.on_commit(
                        lambda: save_authentication_method(str(user.user_id), password)
                    )

                    # Handle email notification without requiring immediate Redis connection
                    def _queue_email_task():
                        try:
                            # Try to queue the email task
                            send_signup_email_notification_task.apply_async(
                                args=[
                                    str(user.user_id),
                                    user.primary_email,
                                    self._request.data.get("password"),
                                    self._request.data.get("redirect_path"),
                                    "verification"
                                ],
                                countdown=5  # Delay by 5 seconds to handle Redis reconnection
                            )
                        except Exception as e:
                            # Log the error but don't raise it - allow registration to complete
                            UserAccountView.custom_logger.log_error(
                                self._request,
                                e,
                                service_name="PartmentAccount",
                                extra={"email": user.primary_email},
                            )
                            
                    # Queue email task but don't fail registration if it fails
                    try:
                        transaction.on_commit(_queue_email_task)
                    except Exception as e:
                        UserAccountView.custom_logger.log_error(
                            self._request,
                            e,
                            service_name="PartmentAccount",
                            extra={"email": user.primary_email},
                        )
                        # Continue with registration even if email queueing fails

                # Create legacy UserAuth record for backward compatibility
                transaction.on_commit(lambda: create_legacy_user_auth(user))

                # Audit log for successful registration
                log_event(
                    actor=user,
                    event_type=AuditEvent.USER_REGISTERED,
                    request=self._request,
                    details={"email": user.primary_email},
                    log_type="AUTH",
                )
                return UserAccountView.cust_response.success_response(
                    {"user_id": str(user.user_id)},
                    "Signup successful. Please check your email to verify your account.",
                    201,
                )
            return UserAccountView.cust_response.error_response(
                {}, serializer.errors, 400
            )

        except CustomAPIException as ce:
            return UserAccountView.cust_response.error_response(
                {}, ce.detail["message"], ce.status_code
            )

        except Exception as e:
            UserAccountView.custom_logger.log_error(
                self._request, e, service_name="PartmentAccount"
            )
            return UserAccountView.cust_response.error_response({}, str(e), 500)


class UserRefreshLogoutView:
    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()

    def __init__(self, _request):
        self._request = _request

    def user_logout(self):
        try:
            refresh_token = self._request.data.get("refresh_token")

            if not refresh_token:
                return self.cust_response.error_response(
                    {}, "Access token is required", 400
                )

            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
                # Audit log for logout
                user = getattr(self._request, "user", None)
                log_event(
                    actor=user,
                    event_type=AuditEvent.LOGOUT,
                    request=self._request,
                    details={},
                    log_type="AUTH",
                )
                return self.cust_response.success_response(
                    {}, "User logged out successfully", status_code=200
                )

            except TokenError:
                return UserRefreshLogoutView.cust_response.error_response(
                    {}, "Invalid token", 401
                )

        except User.DoesNotExist:
            return UserRefreshLogoutView.cust_response.error_response(
                {}, "User not found", 404
            )
        except CustomAPIException as ce:
            return UserRefreshLogoutView.cust_response.error_response(
                {}, ce.detail["message"], ce.status_code
            )

        except Exception as e:
            UserRefreshLogoutView.custom_logger.log_error(
                self._request, e, service_name="PartmentAccount"
            )
            return UserRefreshLogoutView.cust_response.error_response({}, str(e), 500)


class PasswordViewActions:
    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()

    def __init__(self, _request):
        self._request = _request

    def password_reset_request(self):
        try:
            email = self._request.data.get("email")
            try:
                user = User.objects.get(primary_email=email)
            except User.DoesNotExist as e:
                return PasswordViewActions.cust_response.error_response(
                    {}, "No user found with this email.", 404
                )

            token = PasswordResetTokenGenerator().make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            reset_link = f"{self._request.scheme}://{self._request.get_host()}/api/v3/accounts/auth/password/reset/confirm/?uid={uid}&token={token}"
            send_reset_password_mail.delay(email, reset_link)
            return PasswordViewActions.cust_response.success_response(
                {}, "Password reset email sent", 200
            )

        except CustomAPIException as ce:
            return UserRefreshLogoutView.cust_response.error_response(
                {}, ce.detail["message"], ce.status_code
            )

        except Exception as e:
            UserRefreshLogoutView.custom_logger.log_error(
                self._request, e, service_name="PartmentAccount"
            )
            return UserRefreshLogoutView.cust_response.error_response({}, str(e), 500)

    def change_password(self):
        try:
            with transaction.atomic():
                serializer = UserPasswordChangeSerializer(
                    data=self._request.data, context={"request": self._request}
                )
                if serializer.is_valid():
                    return self.cust_response.success_response(
                        {}, "User Password Changed Successfully", status_code=200
                    )
                return self.cust_response.error_response(
                    {}, serializer.errors, status_code=400
                )

        except CustomAPIException as ce:
            return UserRefreshLogoutView.cust_response.error_response(
                {}, ce.detail["message"], ce.status_code
            )

        except Exception as e:
            UserRefreshLogoutView.custom_logger.log_error(
                self._request, e, service_name="PartmentAccount"
            )
            return UserRefreshLogoutView.cust_response.error_response({}, str(e), 500)

    def password_reset_confirm(self):
        try:
            with transaction.atomic():
                serializer = PasswordResetConfirmSerializer(data=self._request.data)
                serializer.is_valid(raise_exception=True)
                serializer.save()
                return self.cust_response.success_response(
                    {}, "Password has been reset successfully", status_code=200
                )

        except CustomAPIException as ce:
            return UserRefreshLogoutView.cust_response.error_response(
                {}, ce.detail["message"], ce.status_code
            )

        except Exception as e:
            UserRefreshLogoutView.custom_logger.log_error(
                self._request, e, service_name="PartmentAccount"
            )
            return UserRefreshLogoutView.cust_response.error_response({}, str(e), 500)
