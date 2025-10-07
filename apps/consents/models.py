import uuid

from django.conf import settings
from django.db import models


class ConsentType(models.Model):
    code = models.CharField(max_length=64, unique=True)
    description = models.TextField(blank=True)
    latest_version = models.CharField(max_length=16, default="1")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.code


class UserConsent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    consent_type = models.ForeignKey(ConsentType, on_delete=models.CASCADE)
    status = models.CharField(
        max_length=16, choices=[("GRANTED", "Granted"), ("REVOKED", "Revoked")]
    )
    version = models.CharField(max_length=16, default="1")
    timestamp = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "consent_type", "version")
