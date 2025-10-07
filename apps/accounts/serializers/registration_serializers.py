"""
Registration serializers for user signup and email verification.
"""

import logging

from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.models.active_profile import ActiveProfile
from apps.accounts.models.user_role import UserRole
from apps.reference.models.account_role import AccountRole
from apps.reference.models.persona import Persona

logger = logging.getLogger(__name__)


class UserSignUpSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration/signup.
    Matches legacy implementation exactly.
    """

    class Meta:
        model = User
        fields = ["primary_email", "primary_phone"]

    def make_profile_active(self, user, data):
        """
        Creates BOTH ActiveProfile AND UserRole records like legacy + login expects.
        """
        try:
            persona_display = self.context["request"]["persona"]
            profile_display = self.context["request"]["profile"]

            persona = Persona.objects.get(display_name=persona_display)
            profile = AccountRole.objects.get(display_name=profile_display)

            # Create ActiveProfile (legacy compatibility)
            active_profile = ActiveProfile.objects.create(user=user)
            active_profile.persona.add(persona)
            active_profile.profile.add(profile)

            # Create UserRole (required for login/verify email responses)
            user_role = UserRole.objects.create(
                user=user, profile=profile, status="ACTIVE", granted_at=timezone.now()
            )

            logger.info(
                f"Successfully created ActiveProfile AND UserRole {user_role.user_role_id} for user {user.user_id}"
            )

        except (Persona.DoesNotExist, AccountRole.DoesNotExist) as e:
            logger.error(f"Profile creation failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in profile creation: {e}")

    def create(self, validated_data):
        """
        Create user exactly like legacy implementation.
        """
        user = User(**validated_data)
        user.save()

        request = self.context["request"]
        if "persona" in request:
            self.make_profile_active(user, validated_data)

        return user


class EmailVerificationSerializer(serializers.Serializer):
    """
    Serializer for email verification.
    """

    pass
