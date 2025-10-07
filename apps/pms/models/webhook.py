import uuid

from django.db import models
from django.contrib.postgres.fields import JSONField
from apps.common.models.common import TimestampedModel
from apps.pms.models.pms_system import PmsSystem


class PmsWebhookRegistration(TimestampedModel):
    """
    Model for tracking webhook registrations with Property Management Systems
    """

    class StatusChoices(models.TextChoices):
        ACTIVE = 'active', 'Active'
        INACTIVE = 'inactive', 'Inactive'
        PENDING = 'pending', 'Pending'
        FAILED = 'failed', 'Failed'

    registration_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the webhook registration"
    )
    pms_system = models.ForeignKey(
        'PmsSystem',
        on_delete=models.CASCADE,
        related_name='webhook_registrations',
        help_text="Associated PMS system"
    )
    target_url = models.URLField(
        max_length=500,
        help_text="Endpoint URL where webhooks should be delivered"
    )
    subscribed_events = models.CharField(max_length=100, null=False, blank=False,
        help_text="List of event types to subscribe to"
    )
    pms_webhook_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Identifier assigned by the PMS for this webhook registration"
    )
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.PENDING,
        help_text="Current status of the webhook registration"
    )

    class Meta:
        db_table = "pms_webhook_registrations"
        verbose_name = "PMS Webhook Registration"
        verbose_name_plural = "PMS Webhook Registrations"
        indexes = [
            models.Index(fields=['status'], name='pms_webhook_status_idx'),
            models.Index(fields=['pms_system'], name='pms_webhook_system_idx'),
            models.Index(fields=['pms_webhook_id'], name='pms_webhook_uid_idx'),
        ]


    def __str__(self):
        return f"Webhook {self.pms_webhook_id} for {self.pms_system.name} ({self.status})"





class PmsWebhookEventsReceived(TimestampedModel):
    event_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the webhook event receive"
    )
    pms_system = models.ForeignKey(PmsSystem, on_delete=models.CASCADE, null=False, blank=False)
    registration = models.ForeignKey(PmsWebhookRegistration, on_delete=models.CASCADE, null=False, blank=False)
    received_at = models.DateTimeField(auto_now_add=True, null=False, blank=False)
    payload = models.JSONField(default=dict, null=True, blank=True)
    event_type_detected = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=100, null=True, blank=True)
    entity_reference_id = models.CharField(max_length=100, null=True, blank=True)


    class Meta:
        db_table = "pms_webhook_events_received"
        verbose_name = "PMS Webhook Event Received"
        verbose_name_plural = "PMS Webhook Event Receive"
        indexes = [
            models.Index(fields=['pms_system']),
            models.Index(fields=['registration']),
            models.Index(fields=['pms_system', 'registration']),
        ]



    def __str__(self):
        return f"Webhook {str(self.event_id)}"
