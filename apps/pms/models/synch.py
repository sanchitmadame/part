import uuid

from django.db import models

from apps.pms.models import PmsSystem
from apps.pms.models.webhook import PmsWebhookEventsReceived


class EntitySyncQueue(models.Model):
    queue_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the entity synch queue"
    )
    entity_type = models.CharField(max_length=100, null=True, blank=True)
    local_entity_id = models.CharField(max_length=255, null=True, blank=True)
    pms_entity_identifier = models.CharField(max_length=255, null=True, blank=True)
    pms_system = models.ForeignKey(PmsSystem, on_delete=models.CASCADE, null=False, blank=False)
    sync_operation = models.CharField(max_length=100, null=True, blank=True)
    payload_to_process = models.JSONField(default=dict, null=True, blank=True)
    status = models.CharField(max_length=50, null=True, blank=True)
    retry_count = models.IntegerField(default=0, null=True, blank=True)
    webhook_event = models.ForeignKey(PmsWebhookEventsReceived, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        db_table = 'entity_sync_queue'
        verbose_name = "Entity Synch Queue"
        verbose_name_plural = "Entity Synch Queue Table"
        indexes = [
            models.Index(fields=['local_entity_id'])
        ]
