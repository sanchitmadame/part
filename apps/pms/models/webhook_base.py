from django.db import models
from apps.common.models.common import TimestampedModel



class WebhookEvent(models.Model):
    pms_service = models.CharField(max_length=50, null=False, blank=False)
    event_name = models.CharField(max_length=50, null=False, blank=False)

    class Meta:
        indexes = [
            models.Index(fields=["event_name"]),
            models.Index(fields=["pms_service"]),
            models.Index(fields=["event_name", "pms_service"])
        ]

        verbose_name = "PMS Webhook Event"
        verbose_name_plural = "PMS Webhook Event"
        db_table = "webhook_event"