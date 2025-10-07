from rest_framework import serializers
from apps.profiles.models.user_notification_preference import UserNotificationPreference
from apps.reference.models import NotificationChannelType


class UserNotificationPreferenceSerializer(serializers.ModelSerializer):
    """
    Serializer for UserNotificationPreference. Uses NotificationChannelType as a SlugRelatedField (code).
    """

    channel = serializers.SlugRelatedField(
        slug_field="code",
        queryset=NotificationChannelType.objects.all(),
        help_text="Notification channel (e.g., EMAIL, SMS, etc.)",
    )

    class Meta:
        model = UserNotificationPreference
        fields = [
            "preference_id",
            "user",
            "notification_type",
            "channel",
            "is_enabled",
        ]
        read_only_fields = ["preference_id", "user"]
