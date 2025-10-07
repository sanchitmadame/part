"""
User Security Settings Serializers

Serializers for handling user-specific security settings including JWT lifetimes, 
session timeouts, and lockout policies.
"""

from rest_framework import serializers

from apps.accounts.models.user_security_settings import UserSecuritySettings


class UserSecuritySettingsSerializer(serializers.ModelSerializer):
    """
    Serializer for retrieving all user security settings.
    """
    class Meta:
        model = UserSecuritySettings
        fields = [
            'access_token_lifetime_hours',
            'refresh_token_lifetime_days',
            'session_timeout_hours',
            'failed_attempts_before_lockout',
            'lockout_duration_minutes',
            'progressive_lockout_enabled',
            'progressive_lockout_multiplier',
            'progressive_lockout_max_hours',
            'require_re_auth_for_actions',
            'concurrent_session_limit',
            'activity_tracking_preference',
            'cookie_tracking_management',
            'is_using_defaults',
        ]


class UserSecuritySettingsUpdateSerializer(serializers.Serializer):
    """
    Serializer for updating user security settings.
    
    Allows partial updates and validates input values.
    """
    access_token_lifetime_hours = serializers.IntegerField(required=False, min_value=1)
    refresh_token_lifetime_days = serializers.IntegerField(required=False, min_value=1)
    session_timeout_hours = serializers.IntegerField(required=False, min_value=1)
    failed_attempts_before_lockout = serializers.IntegerField(required=False, min_value=1)
    lockout_duration_minutes = serializers.IntegerField(required=False, min_value=1)
    progressive_lockout_enabled = serializers.BooleanField(required=False)
    progressive_lockout_multiplier = serializers.FloatField(required=False, min_value=1.0)
    progressive_lockout_max_hours = serializers.IntegerField(required=False, min_value=1)
    require_re_auth_for_actions = serializers.BooleanField(required=False)
    concurrent_session_limit = serializers.IntegerField(required=False, min_value=1)
    activity_tracking_preference = serializers.BooleanField(required=False)
    cookie_tracking_management = serializers.BooleanField(required=False)

    def validate(self, data):
        """
        Validate that if progressive lockout is enabled, multiplier and max hours are provided.
        """
        if 'progressive_lockout_enabled' in data and data['progressive_lockout_enabled']:
            if 'progressive_lockout_multiplier' not in data or 'progressive_lockout_max_hours' not in data:
                raise serializers.ValidationError(
                    "Multiplier and max hours are required when progressive lockout is enabled."
                )
        return data


class UserSecuritySettingsResponseSerializer(serializers.Serializer):
    """
    Serializer for the response containing user security settings.
    """
    user_security_settings = UserSecuritySettingsSerializer()


class ResetUserSecuritySettingsSerializer(serializers.Serializer):
    """
    Empty serializer for resetting user security settings.
    
    No input data is required.
    """
    pass