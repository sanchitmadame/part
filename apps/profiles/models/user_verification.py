import uuid
from django.db import models
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import VerificationType, VerificationStatus


class UserVerification(TimestampedModel):
    """
    Tracks the status of user identity verification (KYC) or business verification (KYB).
    Contains sensitive compliance data. Linked 1:1 to Auth service's user_id.
    Uses VerificationType and VerificationStatus as ForeignKeys.
    """

    verification_id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False
    )
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="verification"
    )
    verification_type = models.ForeignKey(VerificationType, to_field='code', db_column='verification_type', on_delete=models.PROTECT)
    status = models.ForeignKey(VerificationStatus, to_field='code', db_column='status', on_delete=models.PROTECT)
    vendor_reference_id = models.CharField(max_length=255, null=True, blank=True)
    country_context = models.CharField(max_length=2, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    rejected_reason = models.TextField(null=True, blank=True)
    deleted_at = models.DateTimeField(
        null=True, blank=True, help_text="Soft delete timestamp."
    )

    class Meta:
        db_table = "user_verifications"
        verbose_name = "User Verification"
        verbose_name_plural = "User Verifications"
        indexes = [
            models.Index(fields=["user"], name="idx_user_verifications_user"),
            models.Index(fields=["status"], name="idx_user_verifications_status"),
        ]
