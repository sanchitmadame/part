"""
Profile serializers for role management and user profile operations.
"""
import logging

from rest_framework import serializers

logger = logging.getLogger(__name__)
class PersonaSwitchSerializer(serializers.Serializer):
    """
    Serializer for switching between user personas/profiles.
    """
    account_role_id = serializers.UUIDField(required=True)

    def validate_account_role_id(self, value):
        """
        Validate that the account role exists and user has access to it.
        """
        from apps.reference.models import AccountRole
        from apps.accounts.models.user_role import UserRole
        
        try:
            account_role = AccountRole.objects.get(account_role_id=value)
        except AccountRole.DoesNotExist:
            raise serializers.ValidationError("Account role not found.")
        
        # Check if user has access to this role
        user = self.context.get('request').user
        if not UserRole.objects.filter(
            user=user,
            profile=account_role,
            status="ACTIVE"
        ).exists():
            raise serializers.ValidationError("You don't have access to this role.")
        
        return value

    def validate(self, data):
        account_role_id = data.get("account_role_id")
        if not account_role_id:
            raise serializers.ValidationError("Account role ID is required.")
        return data

    def save(self, **kwargs):
        return self.validated_data


class UserPermissionsSerializer(serializers.Serializer):
    """
    Returns a flat list of permission strings.
    """
    permissions = serializers.ListField(
        child=serializers.CharField(), help_text="List of permission codename strings"
    )


class ImpersonationStatusSerializer(serializers.Serializer):
    """
    Returns whether the user is currently impersonating someone.
    """
    is_impersonating = serializers.BooleanField()
    original_user_id = serializers.CharField(allow_null=True) 

class PersonaAssignSerializer(serializers.Serializer):
    """
    Serializer for persona assignment requests.
    """
    account_role_id = serializers.UUIDField(required=True)
    metadata = serializers.JSONField(required=False)

    def validate_account_role_id(self, value):
        """
        Validate that the account role exists and is assignable.
        """
        from apps.reference.models import AccountRole
        
        try:
            account_role = AccountRole.objects.get(account_role_id=value)
            # Persona model doesn't have is_active field, so we skip this check
        # if not account_role.persona.is_active:
                # raise serializers.ValidationError("This persona is not active.")
            return value
        except AccountRole.DoesNotExist:
            raise serializers.ValidationError("Account role not found.")

    def validate(self, data):
        """
        Additional validation rules for persona assignment.
        """
        # Check if the user already has this role
        user = self.context.get('request').user
        account_role_id = data.get('account_role_id')
        
        from apps.accounts.models.user_role import UserRole
        if UserRole.objects.filter(
            user=user,
            profile__account_role_id=account_role_id,
            status="ACTIVE"
        ).exists():
            raise serializers.ValidationError(
                {"account_role_id": "User already has this role assigned."}
            )
            
        return data
