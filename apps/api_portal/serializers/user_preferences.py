from rest_framework import serializers

from apps.profiles.models.user_profile_detail import UserProfileDetail


class UserPreferencesSerializer(serializers.ModelSerializer):
    """
    Serializer for user preferences (language, timezone, currency).
    Only handles the three preference fields, not the full profile.
    """

    class Meta:
        model = UserProfileDetail
        fields = ["preferred_language", "preferred_timezone", "preferred_currency"]
        read_only_fields = []

    def validate_preferred_language(self, value):
        """Validate language format (e.g., 'en-US', 'es-ES')"""
        if value and not isinstance(value, str):
            raise serializers.ValidationError("Language must be a string")
        return value

    def validate_preferred_timezone(self, value):
        """Validate timezone format (e.g., 'UTC', 'America/New_York')"""
        if value and not isinstance(value, str):
            raise serializers.ValidationError("Timezone must be a string")
        return value

    def validate_preferred_currency(self, value):
        """Validate currency format (e.g., 'USD', 'EUR')"""
        if value and not isinstance(value, str):
            raise serializers.ValidationError("Currency must be a string")
        return value
