import logging

from apps.accounts.models import User
# from apps.profiles.models.profile_detail import UserPersonaLinkDetail
from apps.accounts.models.active_profile import ActiveProfile
from apps.accounts.models.auth_method import AuthenticationMethod
from apps.reference.models import AccountRole, AuthType
from apps.users.models import AccountType, UserAuth
from apps.accounts.utils.profile_utils import derive_account_type_from_profile
from apps.common.helpers.CloudWatch.formatters import CustomLogger

custom_logger = CustomLogger()


def create_legacy_user_auth(user):
    """
    Automatically create a corresponding legacy UserAuth record when a new accounts.User is created.
    """
    try:
        # Get password from AuthenticationMethod
        try:
            auth_method = AuthenticationMethod.objects.get(
                user=user,
                auth_method__auth_type='PASSWORD',
                is_enabled=True
            )
            password = auth_method.password_hash
        except AuthenticationMethod.DoesNotExist:
            # If no password auth method exists yet, skip creation
            return

        # Get account type from ActiveProfile via AccountRole
        account_type_id = AccountRole.objects.filter(
            activeprofile__user=user,
            activeprofile__is_active=True
        ).order_by('-created_at').values_list('display_name', flat=True).first()

        if account_type_id:
            account_type = AccountType.objects.filter(pk=derive_account_type_from_profile(account_type_id)).first()
        else:
            account_type = AccountType.objects.first()

        defaults = {
            "password": password,  # hashed password from AuthenticationMethod
            "is_active": user.is_active,
            "user_account_type_id": account_type,  # FK instance
        }
        UserAuth.objects.get_or_create(
            email=user.primary_email.lower(),
            defaults=defaults,
        )

    except Exception as e:
        custom_logger.log_error(e, service_name="PartmentAccount")


