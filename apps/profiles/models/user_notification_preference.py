import uuid
from django.db import models
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import NotificationChannelType


class UserNotificationPreference(TimestampedModel):
    """
    Stores user-specific preferences for receiving different types of notifications across various channels.
    Uses NotificationChannelType as a ForeignKey for channel.
    """

    preference_id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="notification_preferences"
    )
    notification_type = models.CharField(max_length=100)
    channel = models.ForeignKey(NotificationChannelType, to_field='code', db_column='channel', on_delete=models.PROTECT)
    is_enabled = models.BooleanField(default=True)

    class Meta:
        db_table = "user_notification_preferences"
        verbose_name = "User Notification Preference"
        verbose_name_plural = "User Notification Preferences"
        unique_together = ("user", "notification_type", "channel")
        indexes = [
            models.Index(fields=["user"], name="idx_unotifpref_uid"),
            models.Index(fields=["user", "notification_type", "channel"], name="idx_unotifpref_type_chan"),
        ]
