"""
Registration views for user signup and email verification.
"""
import logging

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers.registration_serializers import (
    UserSignUpSerializer,
    EmailVerificationSerializer,
)
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent

logger = logging.getLogger(__name__)


class SignUpView(APIView):
    """
    View for user registration/signup.
    """
    permission_classes = [AllowAny]

    @audit_log_event(
        event_type=AuditEvent.USER_REGISTERED,
        log_type='AUTH',
        get_details=lambda request, response, *args, **kwargs: {
            "user_id": response.data.get("user_id") if response and hasattr(response, 'data') else None
        }
    )
    def post(self, request):
        # Use the UserAccountView service for registration
        from apps.accounts.services.auth_service import UserAccountView
        auth_service = UserAccountView(request)
        return auth_service.user_register()


class EmailVerificationView(APIView):
    """
    View for email verification.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        # Placeholder implementation
        return Response({"message": "EmailVerificationView not implemented yet"}, status=status.HTTP_501_NOT_IMPLEMENTED) 