from django.utils import timezone
from django.utils.timezone import now
from rest_framework.exceptions import ValidationError

from apps.accounts.models import LoginAttempt, User
from apps.accounts.models.active_profile import ActiveProfile
from apps.accounts.models.auth_method import AuthenticationMethod, UserPasswordHistory
from apps.accounts.models.user_role import UserRole
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.profiles.models.user_profile_detail import UserProfileDetail
from apps.reference.models import AuthType
from apps.reference.models.account_role import AccountRole
from apps.reference.models.persona import Persona

custom_logger = CustomLogger()


def save_authentication_method(user_id, password, auth_type="PASSWORD"):
    try:
        auth_type, _ = AuthType.objects.get_or_create(auth_type=auth_type)
        AuthenticationMethod.objects.create(
            user_id=user_id,
            auth_method=auth_type,
            password_hash=password,
            is_enabled=True,
        )
    except Exception as e:
        custom_logger.log_error(e, service_name="AccountHelper")


def save_password_history(user_id, password):
    try:
        UserPasswordHistory.objects.create(user_id=user_id, password=password)
    except Exception as e:
        custom_logger.log_error(e, service_name="AccountHelper")


def log_login_attempt(
    email: str,
    ip_address: str,
    user_agent: str,
    was_successful: bool,
    failure_reason: str = None,
):
    """
    Logs a login attempt to the database.

    :param email: The email/identifier attempted.
    :param ip_address: IP address from which login was attempted.
    :param user_agent: Browser/device agent string.
    :param was_successful: Boolean indicating success/failure.
    :param failure_reason: Reason for failure (optional).
    """
    try:
        user = User.objects.filter(primary_email=email).first()
        LoginAttempt.objects.create(
            user_identifier=email,
            ip_address=ip_address,
            user_agent=user_agent,
            attempted_at=now(),
            was_successful=was_successful,
            failure_reason=failure_reason if not was_successful else None,
            user=user if user else None,
        )
    except Exception as e:
        custom_logger.log_error(e, service_name="AccountHelper")


def save_user_device(user, request):
    """
    Logs the user's device information (IP, user agent, etc.).
    Updates the existing record if it matches user + IP + user_agent.
    """
    try:
        from apps.accounts.models import UserDevice

        ip_address = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[
            0
        ].strip() or request.META.get("REMOTE_ADDR")
        user_agent = request.META.get("HTTP_USER_AGENT", "")

        location_info = (
            request.data.get("location_info")
            if "location_info" in request.data
            else None
        )
        device, created = UserDevice.objects.update_or_create(
            user=user,
            last_ip_address=ip_address,
            user_agent=user_agent,
            defaults={
                "last_seen_at": timezone.now(),
                "last_location_info": location_info,
            },
        )
        return device
    except Exception as e:
        custom_logger.log_error(e, service_name="AccountHelper")
        return None


def create_or_update_user_profile(user, data: dict):
    """
    Uses UserProfileDetailsSerializer to create or update profile with validation.

    :param user: User instance
    :param data: dict containing profile fields
    :return: (profile_instance, created: bool)
    :raises: ValidationError if serializer is invalid
    """
    try:
        from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer

        try:
            instance = UserProfileDetail.objects.get(user=user)
            created = False
        except UserProfileDetail.DoesNotExist:
            instance = None
            created = True

        serializer = UserProfileDetailSerializer(
            instance=instance, data=data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        profile = serializer.save(user=user)

        return profile, created

    except ValidationError as e:
        raise e


def create_user_role_and_active_profile(user, data: dict):
    """
    Creates UserRole and ActiveProfile records from registration payload.

    :param user: User instance
    :param data: dict containing 'persona' and 'profile' fields
    :return: (user_role, active_profile) or (None, None) if no persona/profile
    """

    try:
        persona_display = data.get("persona")  # e.g., "OWNER"
        profile_display = data.get("profile")  # e.g., "LANDLORD"

        if not persona_display or not profile_display:
            custom_logger.log_error(
                Exception("Missing persona or profile in registration data"),
                service_name="AccountHelper",
                extra={"user_id": str(user.user_id), "data": data},
            )
            return None, None

        # Get persona and profile objects with case-insensitive lookup
        try:
            persona = Persona.objects.get(display_name__iexact=persona_display)
        except Persona.DoesNotExist:
            # List available personas for debugging
            available_personas = list(
                Persona.objects.values_list("display_name", flat=True)
            )
            custom_logger.log_error(
                Exception(f"Persona not found: {persona_display}"),
                service_name="AccountHelper",
                extra={
                    "user_id": str(user.user_id),
                    "available_personas": available_personas,
                },
            )
            return None, None

        try:
            # Handle special case mappings for profile names
            profile_mapping = {
                "LANDLORD": "Landlord Partner",
                "SELLER": "Individual Seller",
            }
            lookup_name = profile_mapping.get(profile_display.upper(), profile_display)
            account_role = AccountRole.objects.get(display_name__iexact=lookup_name)
        except AccountRole.DoesNotExist:
            # List available account roles for debugging
            available_roles = list(
                AccountRole.objects.values_list("display_name", flat=True)
            )
            custom_logger.log_error(
                Exception(f"AccountRole not found: {profile_display}"),
                service_name="AccountHelper",
                extra={
                    "user_id": str(user.user_id),
                    "available_roles": available_roles,
                },
            )
            return None, None

        # Create UserRole record (for login/verify email responses)
        current_time = timezone.now()
        user_role = UserRole.objects.create(
            user=user, 
            profile=account_role, 
            status="ACTIVE", 
            granted_at=current_time,
            last_active=current_time  # Set initial last_active timestamp
        )

        # Create ActiveProfile record (for legacy compatibility)
        active_profile = ActiveProfile.objects.create(user=user, is_active=True)
        active_profile.persona.add(persona)
        active_profile.profile.add(account_role)

        # Update user's last_active_profile
        user.last_active_profile = str(account_role.account_role_id)
        user.save(update_fields=["last_active_profile"])

        custom_logger.log_error(
            Exception(
                f"SUCCESS: Created UserRole and ActiveProfile for user {user.user_id}"
            ),
            service_name="AccountHelper",
            extra={
                "user_id": str(user.user_id),
                "persona": persona_display,
                "profile": profile_display,
                "user_role_id": str(user_role.user_role_id),
                "account_role_id": str(account_role.account_role_id),  # Fixed to use correct field name
            },
        )

        return user_role, active_profile

    except Exception as e:
        custom_logger.log_error(e, service_name="AccountHelper")
        return None, None
