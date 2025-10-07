from rest_framework import serializers
from apps.reference.models.profile import Profile
from apps.accounts.models.user_role import UserRole


class PersonaSwitchSerializer(serializers.Serializer):
    profile_id = serializers.IntegerField()

    def validate_profile_id(self, value):
        user = self.context["request"].user
        try:
            profile = Profile.objects.get(id=value)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Profile does not exist.")
        
        # Check if user has access to this profile
        has_access = UserRole.objects.filter(
            user_id=user.user_id, profile=profile, status="ACTIVE"
        ).exists()
        if not has_access:
            raise serializers.ValidationError("You don't have access to this profile.")
        
        return value


class ImpersonationStatusSerializer(serializers.Serializer):
    """
    Returns whether the user is currently impersonating someone.
    """
    is_impersonating = serializers.BooleanField()
    original_user_id = serializers.CharField(allow_null=True)


class UserPermissionsSerializer(serializers.Serializer):
    """
    Returns a flat list of permission strings.
    """
    permissions = serializers.ListField(
        child=serializers.CharField(), help_text="List of permission codename strings"
    )
