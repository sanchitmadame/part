import uuid
from datetime import timedelta
from django.utils import timezone

from django.db import models
from apps.accounts.models.user import User
from apps.common.models.common import TimestampedModel
from apps.reference.models import EmailType


class EmailLog(TimestampedModel):
    email_log_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_email = models.CharField(max_length=100, null=False, blank=False)
    email_type = models.ForeignKey(EmailType, on_delete=models.CASCADE, null=False, blank=False)
    status = models.BooleanField(default=False, null=True, blank=True)
    unique_code = models.CharField(max_length=255)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_expired = models.BooleanField(default=False)
    remarks = models.TextField(blank=True, null=True)


    class Meta:
        db_table = "email_logs"

    def __str__(self):
        return self.email_log_id
