import logging

from django.contrib.auth.hashers import check_password

from apps.accounts.models import User
from apps.accounts.models.auth_method import AuthenticationMethod
from apps.common.helpers.CloudWatch.formatters import CustomLogger

logger = logging.getLogger(__name__)
custom_logger = CustomLogger()


def _normalize_boolean(value):
    """
    Convert various boolean representations to Python boolean.

    Args:
        value: Value to convert (string, boolean, etc)

    Returns:
        bool: Python boolean True/False
    """
    if isinstance(value, bool):
        return value
    elif isinstance(value, str):
        return value.lower() in ["true", "1", "yes", "y", "t"]
    elif isinstance(value, int):
        return value != 0
    else:
        return bool(value)


def is_password_reused(user, raw_password):
    """
    Check if a password has been used before by this user.

    Args:
        user: User instance
        raw_password: Plain text password to check

    Returns:
        bool: True if password was used before, False otherwise
    """
    # Check against password history via AuthenticationMethod
    auth_methods = AuthenticationMethod.objects.filter(
        user=user, auth_method__auth_type="PASSWORD"
    ).order_by("-created_at")

    for auth_method in auth_methods:
        if check_password(raw_password, auth_method.password_hash):
            return True
    return False
