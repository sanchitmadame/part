"""
Authentication serializers for login, password management, and token operations.
"""
import logging

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status
from apps.accounts.jwt_settings import DynamicRefreshToken
from apps.accounts.models import User, VerificationCode
from apps.accounts.models.active_profile import ActiveProfile
from apps.accounts.models.user_role import UserRole
from apps.accounts.models.auth_method import AuthenticationMethod, UserPasswordHistory
from apps.accounts.authentication import custom_authenticate
from apps.accounts.helpers.account_helper import save_user_device
from apps.accounts.utils.auth import is_password_reused
from apps.common.helpers.custom_exception import CustomAPIException

# Imports for legacy data patching
from apps.users.models import UserAuth, ProfileTable
from apps.investor.models import UserOrder
from apps.landlord.models import LandlordProperty
from apps.properties.models import PropertyPurchaseLead
from apps.users.serializers import (
    UserAuthSerializers,
    AccountTypeSerializers,
    ProfileTableSerializers,
)

# Import for profile mapping
from apps.accounts.utils.profile_utils import derive_legacy_flags_from_profile

logger = logging.getLogger(__name__)


class UserLoginRequestSerializer(serializers.Serializer):
    """
    Serializer for login request validation.
    """
    primary_email = serializers.CharField(required=True)
    password = serializers.CharField(required=True)


class UserLoginTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Serializer for JWT token generation during login.
    """
    username = serializers.EmailField(required=False)  # Make username optional
    primary_email = serializers.EmailField(required=False)  # Add primary_email field
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        # Handle both username and primary_email fields
        if 'primary_email' in attrs:
            # If primary_email is provided, use it
            email = attrs.pop('primary_email')
            if 'username' in attrs:
                attrs.pop('username')  # Remove username if both are provided
        elif 'username' in attrs:
            # If only username is provided, use it
            email = attrs.pop('username')
        else:
            raise serializers.ValidationError("Either 'username' or 'primary_email' is required")
        
        # Get the password
        password = attrs.get("password")
        request = self.context.get("request")
        
        # Get user by email directly
        try:
            user = User.objects.get(primary_email=email)
        except User.DoesNotExist:
            raise CustomAPIException("User not found", 400)
        if not user.is_active:
            raise CustomAPIException("Account is disabled", 400)
        
        # Authenticate the user
        custom_authenticate(user.user_id, password)
        
        # Use the new User model for token generation
        refresh = DynamicRefreshToken.for_user(user)

        refresh["user_id"] = str(user.user_id)
        refresh["primary_email"] = user.primary_email

        # Get active profiles from UserRole with optimized query
        user_roles = (
            UserRole.objects.filter(user=user, status="ACTIVE")
            .select_related("profile__persona")
            .order_by("-updated_at")
        )

        all_profile_ids = []
        active_profile_data = {}

        if user_roles.exists():
            all_profile_ids = [str(ur.profile_id) for ur in user_roles]
            last_active = user_roles.first()

            active_profile_data = {
                "id": str(last_active.profile_id),
                "name": getattr(last_active.profile, "display_name", "Unknown Profile"),
                "persona": getattr(last_active.profile.persona, "display_name", "Unknown Persona"),
                "persona_id": str(getattr(last_active.profile.persona, "persona_id", "")) or None,
            }
        else:
            # Fallback: ActiveProfile model with optimized query
            active_profile = (
                ActiveProfile.objects.filter(user=user)
                .prefetch_related("persona", "profile")
                .first()
            )

            if active_profile and active_profile.persona.exists() and active_profile.profile.exists():
                persona = active_profile.persona.first()
                profile = active_profile.profile.first()
                active_profile_data = {
                    "id": str(profile.account_role_id),
                    "name": profile.display_name,
                    "persona": persona.display_name,
                    "persona_id": str(persona.persona_id),
                }
                all_profile_ids = [str(profile.account_role_id)]
            else:
                active_profile_data = {
                    "id": None,
                    "name": "No Active Profile",
                    "persona": "No Persona Assigned",
                    "persona_id": None,
                }
        
        refresh["active_profile"] = active_profile_data
        refresh["active_profiles"] = all_profile_ids
        
        # Save user device information
        save_user_device(user, request)
        
        # --- Legacy Data Patching ---
        # Get the legacy UserAuth object to fetch related data.
        obj_userauth = UserAuth.objects.filter(email=user.primary_email).first()

        serializers_userauth = None
        serializers_account_type = None
        serializers_profiletable = None
        is_co_owner = False
        is_landlord = False
        is_investor = False

        if obj_userauth:
            serializers_userauth = UserAuthSerializers(user).data

            # Fetch related legacy data using the obj_userauth instance
            account_type_instance = obj_userauth.user_account_type_id
            if account_type_instance:
                serializers_account_type = AccountTypeSerializers(account_type_instance).data

            profile_instance = ProfileTable.objects.filter(user_auth_id=obj_userauth.id).first()
            if profile_instance:
                serializers_profiletable = ProfileTableSerializers(profile_instance).data

            # Determine legacy flags: use profile-based if available, else data-based fallback
            if active_profile_data and active_profile_data.get('name') not in [None, "No Active Profile"]:
                flags = derive_legacy_flags_from_profile(active_profile_data['name'])
                is_co_owner = flags['is_co_owner']
                is_landlord = flags['is_landlord']
                is_investor = flags['is_investor']
            else:
                # Fallback to data-based logic for users without profiles
                is_co_owner = PropertyPurchaseLead.objects.filter(user=user).exists()
                is_landlord = LandlordProperty.objects.filter(user_id=obj_userauth.id).exists() if obj_userauth else False
                is_investor = UserOrder.objects.filter(user_id=obj_userauth.id).exists() if obj_userauth else False


        return {
            "status": "success",
            "code": status.HTTP_200_OK,
            "message": "Login successful",
            "data": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "user_id": str(user.user_id),
                "primary_email": user.primary_email,
                "active_profiles": all_profile_ids,
                "active_profile": active_profile_data,
            },
            'token': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            },
            "user_data": serializers_userauth,
            "user_account_type_id": serializers_account_type,
            "user_profile": serializers_profiletable,
            "invited_user": None,  # Placeholder for FamilyMemberUser as requested
            "co_owner": is_co_owner,
            "landlord": is_landlord,
            "investor": is_investor,
        }


class UserPasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for password change with old password validation.
    """
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, validated_data):
        request = self.context.get("request")
        old_password = validated_data.get("old_password")
        new_password = validated_data.get("new_password")

        try:
            validate_password(new_password)
        except DjangoValidationError:
            raise CustomAPIException("New Password Format is not valid", 400)

        try:
            auth_method = AuthenticationMethod.objects.get(
                user=request.user.user_id, auth_method=1
            )
            if not check_password(old_password, auth_method.password_hash):
                raise CustomAPIException("Old Password is Incorrect", 400)
        except AuthenticationMethod.DoesNotExist:
            raise CustomAPIException("User Not Found", 404)
        try:
            user_pass_history = UserPasswordHistory.objects.get(
                user=request.user.user_id
            )
            if not check_password(old_password, user_pass_history.password):
                raise CustomAPIException("Old Password is Incorrect", 400)
            if check_password(new_password, user_pass_history.password):
                raise CustomAPIException("New Password is similer to old password", 400)

            new_password = make_password(new_password)
            auth_method.password_hash = new_password
            auth_method.save()
            user_pass_history.password = new_password
            user_pass_history.created_at = timezone.now()
            user_pass_history.save()

        except AuthenticationMethod.DoesNotExist:
            raise CustomAPIException("User Not Found", 404)

        return validated_data


class PasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for password change using JWT token.
    """
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def get_auth_user(self):
        user_id = self.context["request"].auth.get("user_id")
        return User.objects.get(user_id=user_id)

    def validate_old_password(self, value):
        user = self.get_auth_user()
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value

    def validate(self, data):
        user = self.get_auth_user()
        if is_password_reused(user, data["new_password"]):
            raise serializers.ValidationError("You cannot reuse an old password.")
        return data

    def save(self, **kwargs):
        user = self.get_auth_user()
        user.set_password(self.validated_data["new_password"])
        user.save()
        user.password_history.create(password=user.password)
        return user


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Serializer for password reset confirmation.
    """
    token = serializers.CharField()
    uid = serializers.CharField(help_text="Base-64 encoded user ID from the reset link")
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        from django.utils.encoding import force_str
        try:
            uid = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=uid)
        except Exception:
            raise serializers.ValidationError("Invalid UID")
        token = attrs["token"]
        if not PasswordResetTokenGenerator().check_token(user, token):
            raise CustomAPIException("Invalid or expired token", 400)
        attrs["user"] = user
        return attrs

    def save(self):
        auth_method = AuthenticationMethod.objects.get(
            user=self.validated_data["user"].user_id, auth_method=1
        )
        user_pass_history = UserPasswordHistory.objects.get(
            user=self.validated_data["user"].user_id
        )
        new_password = make_password(self.validated_data["new_password"])
        auth_method.password_hash = new_password
        auth_method.save()
        user_pass_history.password = new_password
        user_pass_history.created_at = timezone.now()
        user_pass_history.save()
        return self.validated_data


class PasswordResetRequestSerializer(serializers.Serializer):
    """
    Serializer for password reset request.
    """
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            User.objects.get(primary_email=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("No account found with this email.")
        return value


class PhoneVerificationRequestSerializer(serializers.Serializer):
    """
    Serializer for phone verification request.
    """
    phone_number = serializers.CharField()

    def validate_phone_number(self, value):
        if not User.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError(
                "No account found with this phone number."
            )
        return value


class PhoneVerificationConfirmSerializer(serializers.Serializer):
    """
    Serializer for phone verification confirmation.
    """
    phone_number = serializers.CharField()
    code = serializers.CharField(max_length=6)

    def validate(self, attrs):
        user = User.objects.get(phone_number=attrs["phone_number"])
        now = timezone.now()
        try:
            vc = VerificationCode.objects.get(
                user=user, type="PHONE", code=attrs["code"], used=False
            )
        except VerificationCode.DoesNotExist:
            raise serializers.ValidationError("Invalid verification code.")
        except Exception as e:
            logger.error(f"Unexpected error in phone verification: {e}")
            raise serializers.ValidationError("Verification failed.")
        if vc.expires_at < now:
            raise serializers.ValidationError("Code has expired.")
        attrs["user"] = user
        attrs["vc"] = vc
        return attrs

    def save(self):
        vc = self.validated_data.pop("vc")
        user = self.validated_data.pop("user")
        vc.used = True
        vc.save()
        if hasattr(user, "is_phone_verified"):
            user.is_phone_verified = True
            user.save()
        return user 