import uuid

from django.db import models


class TwoFactorMethod(models.Model):
    METHOD_CHOICES = [("TOTP", "TOTP"), ("SMS", "SMS")]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)
    secret = models.CharField(max_length=100, null=True, blank=True)  # for TOTP
    enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "method")]


class BackupCode(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE)
    code_hash = models.CharField(max_length=128)  # store a hash
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class VerificationCode(models.Model):
    """
    Stores one-time codes for email and phone verification.
    """

    CODE_TYPE_CHOICES = [
        ("EMAIL", "Email"),
        ("PHONE", "Phone"),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="verification_codes",
    )
    code = models.CharField(max_length=6)
    type = models.CharField(max_length=10, choices=CODE_TYPE_CHOICES)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["user", "type"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.type} code for {self.user_id}: {self.code}"
