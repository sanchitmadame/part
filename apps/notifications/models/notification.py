import uuid
from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import NotificationChannelType


class NotificationTemplate(TimestampedModel):
    """
    Centralized template management for all notification channels.
    Supports versioning and multi-channel templates.
    """
    
    TEMPLATE_TYPES = [
        ('EMAIL', 'Email'),
        ('SMS', 'SMS'),
        ('WHATSAPP', 'WhatsApp'),
        ('PUSH', 'Push Notification'),
        ('IN_APP', 'In-App Message'),
    ]
    
    template_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, help_text="Template identifier name")
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPES)
    channel = models.ForeignKey(
        NotificationChannelType, 
        to_field='code', 
        db_column='channel',
        on_delete=models.PROTECT
    )
    
    # Template content
    subject = models.CharField(max_length=200, blank=True, help_text="Email subject or SMS/WhatsApp title")
    body_text = models.TextField(help_text="Plain text content")
    body_html = models.TextField(blank=True, help_text="HTML content for emails")
    
    # Template metadata
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    
    # Template variables documentation
    variables = models.JSONField(
        default=dict,
        help_text="JSON object documenting available template variables"
    )
    
    class Meta:
        db_table = "notification_templates"
        verbose_name = "Notification Template"
        verbose_name_plural = "Notification Templates"
        unique_together = ("name", "template_type", "version")
        indexes = [
            models.Index(fields=["name", "template_type"], name="idx_notif_template_name_type"),
            models.Index(fields=["template_type", "is_active"], name="idx_notif_template_type_active"),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.template_type}) v{self.version}"


class NotificationBatch(TimestampedModel):
    """
    Groups related notifications for batch processing and tracking.
    """
    
    batch_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, help_text="Batch identifier")
    description = models.TextField(blank=True)
    
    # Batch metadata
    total_count = models.PositiveIntegerField(default=0)
    sent_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    
    # Batch status
    is_completed = models.BooleanField(default=False)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = "notification_batches"
        verbose_name = "Notification Batch"
        verbose_name_plural = "Notification Batches"
        indexes = [
            models.Index(fields=["is_completed", "created_at"], name="idx_notif_batch_status"),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.sent_count}/{self.total_count})"


class NotificationLog(TimestampedModel):
    """
    Comprehensive logging for all notification deliveries across channels.
    Tracks delivery status, retries, and provides audit trail.
    """
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('QUEUED', 'Queued'),
        ('SENDING', 'Sending'),
        ('SENT', 'Sent'),
        ('DELIVERED', 'Delivered'),
        ('FAILED', 'Failed'),
        ('BOUNCED', 'Bounced'),
        ('REJECTED', 'Rejected'),
    ]
    
    log_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Recipient information
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name="notification_logs",
        null=True, blank=True,
        help_text="User recipient (if applicable)"
    )
    recipient_email = models.EmailField(blank=True)
    recipient_phone = models.CharField(max_length=20, blank=True)
    recipient_name = models.CharField(max_length=100, blank=True)
    
    # Notification details
    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="notification_logs"
    )
    batch = models.ForeignKey(
        NotificationBatch,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="notification_logs"
    )
    
    channel = models.ForeignKey(
        NotificationChannelType,
        to_field='code',
        db_column='channel',
        on_delete=models.PROTECT
    )
    
    # Content
    subject = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    
    # Delivery tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    provider = models.CharField(max_length=50, blank=True, help_text="Provider used for delivery")
    external_id = models.CharField(max_length=100, blank=True, help_text="Provider's message ID")
    
    # Retry and error handling
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)
    error_message = models.TextField(blank=True)
    
    # Timestamps
    queued_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)
    
    # Generic foreign key for related objects
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    related_object = GenericForeignKey('content_type', 'object_id')
    
    # Additional metadata
    metadata = models.JSONField(
        default=dict,
        help_text="Additional metadata for the notification"
    )
    
    class Meta:
        db_table = "notification_logs"
        verbose_name = "Notification Log"
        verbose_name_plural = "Notification Logs"
        indexes = [
            models.Index(fields=["user"], name="idx_notif_log_user"),
            models.Index(fields=["status", "created_at"], name="idx_notif_log_status"),
            models.Index(fields=["channel", "status"], name="idx_notif_log_channel_status"),
            models.Index(fields=["template"], name="idx_notif_log_template"),
            models.Index(fields=["batch"], name="idx_notif_log_batch"),
            models.Index(fields=["external_id"], name="idx_notif_log_external_id"),
        ]
    
    def __str__(self):
        recipient = self.recipient_email or self.recipient_phone or f"User {self.user_id}"
        return f"{self.channel} to {recipient} - {self.status}"
    
    @property
    def is_successful(self):
        """Check if notification was successfully delivered."""
        return self.status in ['SENT', 'DELIVERED']
    
    @property
    def can_retry(self):
        """Check if notification can be retried."""
        return (
            self.status in ['FAILED', 'BOUNCED', 'REJECTED'] and
            self.retry_count < self.max_retries
        )


class DeliveryStatus(TimestampedModel):
    """
    Real-time delivery status updates from providers.
    Webhook endpoint updates for tracking delivery confirmations.
    """
    
    status_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    notification_log = models.ForeignKey(
        NotificationLog,
        on_delete=models.CASCADE,
        related_name="delivery_statuses"
    )
    
    # Status information
    status = models.CharField(max_length=20)
    provider_status = models.CharField(max_length=50, help_text="Provider-specific status")
    provider_response = models.JSONField(
        default=dict,
        help_text="Full provider response data"
    )
    
    # Timing
    reported_at = models.DateTimeField(help_text="When provider reported this status")
    
    class Meta:
        db_table = "delivery_statuses"
        verbose_name = "Delivery Status"
        verbose_name_plural = "Delivery Statuses"
        indexes = [
            models.Index(fields=["notification_log"], name="idx_delivery_status_log"),
            models.Index(fields=["status", "reported_at"], name="idx_delivery_status_time"),
        ]
    
    def __str__(self):
        return f"{self.notification_log} - {self.status} at {self.reported_at}"
