import logging

from django.urls import resolve, Resolver404
from django.utils.deprecation import MiddlewareMixin

from apps.accounts.services.login_attempt_service import LoginAttemptService

logger = logging.getLogger(__name__)


class LoginAttemptMiddleware(MiddlewareMixin):
    """
    Middleware for tracking login attempts and rate limiting.
    Uses LoginAttemptService for better reusability and URL resolution for flexibility.
    """

    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.login_service = LoginAttemptService()

    def process_request(self, request):
        # Check if this is a login request using URL resolution
        if self._is_login_request(request):
            email = self.login_service.extract_email_from_request(request)

            # Check if account is already locked before processing login
            if email and self.login_service.is_locked(email):
                return self.login_service.get_locked_response()

            # Store email for response processing
            request.META["login_email"] = email

        return None

    def process_response(self, request, response):
        email = request.META.get("login_email")
        if email:
            # Track failed attempts (4xx status codes)
            if response.status_code in [400, 401, 403]:
                # Check if account got locked after this failure
                if self.login_service.register_failure(email):
                    return self.login_service.get_locked_response()

            # Clear tracking on successful login
            elif response.status_code == 200:
                self.login_service.register_success(email)

        return response

    def _is_login_request(self, request) -> bool:
        """
        Check if this is a login request using URL resolution.
        More flexible than hardcoded paths.
        """
        try:
            match = resolve(request.path_info)
            view_name = match.view_name
        except Resolver404:
            # URL doesn't match any pattern
            view_name = None
        except Exception as e:
            # Only log unexpected errors, not normal 404s
            view_name = None
            logger.error(f"Middleware: Unexpected error resolving view name: {e}")

        # Check for login view names (including versioned namespaces)
        login_view_names = [
            "accounts:login",
            "v3:accounts:login",
            "login",
            "auth:login",
        ]

        return request.method == "POST" and view_name in login_view_names
