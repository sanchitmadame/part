import uuid

from django.db import models

from apps.accounts.models import User
from apps.common.models.common import TimestampedModel
from apps.reference.models import EmailType



class VerificationToken(TimestampedModel):
    TARGET_CHOICES = [
        ('phone', 'PHONE'),
        ('email', 'EMAIL'),
    ]
    token_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=False, blank=False)
    email_type = models.ForeignKey(EmailType, on_delete=models.CASCADE, null=False, blank=False)
    token_hash = models.CharField(max_length=255, null=False, blank=False)
    target = models.CharField(max_length=10, choices=TARGET_CHOICES)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_expired = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "verification_tokens"

    def __str__(self):
        return str(self.token_id)
