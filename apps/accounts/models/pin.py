import uuid
from django.db import models
from django.utils import timezone
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import PINStatus


class UserPIN(TimestampedModel):
    """
    Stores secure 6-digit PIN for user account access and transaction confirmation.
    PIN is hashed for security and includes rate limiting for failed attempts.
    
    Migration Notes:
    - This is a new model for v3 API
    - No legacy data migration required
    """
    pin_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name="pin",
        help_text="User who owns this PIN"
    )
    pin_hash = models.CharField(
        max_length=255, 
        help_text="Hashed 6-digit PIN using Django's password hashers"
    )
    status = models.ForeignKey(
        PINStatus, 
        to_field='code', 
        db_column='status', 
        on_delete=models.PROTECT,
        default='ACTIVE',
        help_text="Current status of the PIN (ACTIVE, LOCKED, DISABLED)"
    )
    failed_attempts = models.PositiveIntegerField(
        default=0,
        help_text="Number of consecutive failed PIN attempts"
    )
    locked_until = models.DateTimeField(
        null=True, 
        blank=True,
        help_text="PIN locked until this time due to failed attempts"
    )
    last_used_at = models.DateTimeField(
        null=True, 
        blank=True,
        help_text="Timestamp of last successful PIN usage"
    )
    
    class Meta:
        db_table = "user_pins"
        verbose_name = "User PIN"
        verbose_name_plural = "User PINs"
        indexes = [
            models.Index(fields=["user"], name="idx_user_pins_user"),
            models.Index(fields=["status"], name="idx_user_pins_status"),
        ]
    
    def __str__(self):
        return f"PIN for {self.user.primary_email}"
    

    
    def is_locked(self):
        """Check if PIN is currently locked due to failed attempts."""
        if self.locked_until and self.locked_until > timezone.now():
            return True
        return False
    
    def record_failed_attempt(self):
        """Record a failed PIN attempt and potentially lock the PIN."""
        self.failed_attempts += 1
        
        # Lock PIN after 5 failed attempts for 30 minutes
        if self.failed_attempts >= 5:
            self.locked_until = timezone.now() + timezone.timedelta(minutes=30)
            self.status_id = 'LOCKED'
        
        self.save()
    
    def record_successful_attempt(self):
        """Record a successful PIN attempt and reset failed attempts."""
        self.failed_attempts = 0
        self.locked_until = None
        self.last_used_at = timezone.now()
        self.status_id = 'ACTIVE'
        self.save()
    
    def reset_failed_attempts(self):
        """Reset failed attempts counter."""
        self.failed_attempts = 0
        self.locked_until = None
        self.status_id = 'ACTIVE'
        self.save() 