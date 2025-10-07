import uuid
from django.db import models
from django.contrib.postgres.fields import JSONField
from apps.common.models.common import TimestampedModel



class PmsSystem(TimestampedModel):
    """
    Property Management System integration model
    """
    pms_system_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the PMS system"
    )
    name = models.CharField(max_length=255, help_text="Name of the PMS system")
    api_base_url = models.URLField(max_length=500, help_text="Base URL for the PMS API")
    authentication_type = models.CharField(
        max_length=50,
        choices=[
            ('OAUTH2', 'OAuth 2.0'),
            ('API_KEY', 'API Key')
        ],
        help_text="Authentication method used by the PMS"
    )
    adapter_configuration_details = models.JSONField(
        default=dict,
        help_text="Configuration details specific to the PMS adapter"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this PMS integration is active"
    )

    class Meta:
        indexes = [
            models.Index(fields=["name"]),
        ]

        verbose_name = "PMS System"
        verbose_name_plural = "PMS Systems"
        db_table = "pms_systems"

    def __str__(self):
        return f"{self.name} ({'Active' if self.is_active else 'Inactive'})"