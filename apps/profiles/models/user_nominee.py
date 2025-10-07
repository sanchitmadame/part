import uuid
from django.db import models
from django.db.models import Q
from django.utils import timezone
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import RelationshipType, DocumentType, NomineeStatus

class UserNominee(TimestampedModel):
    """
    Stores nominee information for user accounts.
    A nominee is a designated person who can claim ownership of account
    in case of unforeseen circumstances.
    Contains sensitive PII requiring encryption and strict access control.
    """
    nominee_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Link to user model
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="nominees"
    )
    
    # Personal Information
    full_legal_name = models.CharField(max_length=255)
    relationship = models.ForeignKey(
        RelationshipType,
        to_field='code',
        db_column='relationship',
        on_delete=models.PROTECT
    )
    date_of_birth = models.DateField()
    nationality = models.CharField(max_length=100)
    profile_picture = models.CharField(max_length=512, null=True, blank=True)  # URL to secure storage
    
    # Contact Information
    email_address = models.EmailField()
    phone_number = models.CharField(max_length=20)
    
    # Identification
    id_document_type = models.ForeignKey(
        DocumentType,
        to_field='code',
        db_column='id_document_type',
        on_delete=models.PROTECT
    )
    id_number = models.CharField(max_length=100)
    id_expiry_date = models.DateField()
    
    # Application Status
    status = models.ForeignKey(
        NomineeStatus,
        to_field='code',
        db_column='status',
        on_delete=models.PROTECT,
        default='PENDING'
    )
    rejection_reason = models.TextField(null=True, blank=True)
    
    class Meta:
        db_table = "user_nominees"
        verbose_name = "User Nominee"
        verbose_name_plural = "User Nominees"
        indexes = [
            models.Index(fields=["user"], name="idx_user_nominees_user"),
            models.Index(fields=["status"], name="idx_user_nominees_status"),
        ]

    def __str__(self):
        return f"{self.user} - {self.full_legal_name}"

    def save(self, *args, **kwargs):
        # Ensure status is set
        if not self.status_id:
            self.status_id = 'PENDING'
        super().save(*args, **kwargs) 