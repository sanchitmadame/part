import uuid
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.utils import timezone

from apps.accounts.models import User
from apps.common.models.common import TimestampedModel



class UserDevice(TimestampedModel):
    device_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('User', on_delete=models.CASCADE, related_name='devices')
    user_agent = models.TextField()
    last_ip_address = models.GenericIPAddressField()
    last_location_info = models.JSONField(null=True, blank=True)  # JSONB
    is_trusted = models.BooleanField(default=False)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'user_devices'
        indexes = [
            models.Index(fields=['user', 'last_seen_at']),
        ]

    def __str__(self):
        return f"{self.user_id} - {self.device_id}"




class LoginAttempt(TimestampedModel):
    attempt_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_identifier = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    attempted_at = models.DateTimeField(default=timezone.now)
    was_successful = models.BooleanField(default=False)
    failure_reason = models.CharField(max_length=150,null=True,blank=True,help_text="Only filled when login fails")
    user = models.ForeignKey(
        'User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='login_attempts'
    )

    class Meta:
        db_table = 'login_attempts'
        indexes = [
            models.Index(fields=['user_identifier', 'attempted_at']),
            models.Index(fields=['user', 'attempted_at']),
        ]

    def __str__(self):
        return f"{self.user_identifier} - {'Success' if self.was_successful else 'Fail'}"



class UserAccountDisable(TimestampedModel):
    disable_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='account_disable')
    disable_date = models.DateField(null=False, blank=False)
    attempt = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = 'user_account_disable'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['user','attempt']),
        ]

    def __str__(self):
        return str(self.disable_id)

