import uuid

from django.db import models

from apps.accounts.models import User


class AuditLogBusiness(models.Model):
    event_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor_user_id = models.ForeignKey(
        User,
        related_name="actor_business_audit_logs",
        on_delete=models.SET_NULL,
        null=True,
        db_column="actor_user_id",
    )
    is_impersonated_action = models.BooleanField(default=False)
    impersonator_user_id = models.ForeignKey(
        User,
        related_name="impersonator_business_audit_logs",
        on_delete=models.SET_NULL,
        null=True,
        db_column="impersonator_user_id",
    )
    event_type = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    target_entity_type = models.CharField(max_length=100)
    target_entity_id = models.CharField(max_length=100)
    details = models.JSONField(blank=True, null=True)

    class Meta:
        db_table = "audit_log_business"
        indexes = [
            models.Index(fields=["actor_user_id"]),
            models.Index(fields=["impersonator_user_id"]),
            models.Index(fields=["event_type"]),
            models.Index(fields=["timestamp"]),
            models.Index(fields=["target_entity_type", "target_entity_id"]),
        ]
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.timestamp} | {self.event_type} | {self.actor_user_id_id} -> {self.target_entity_type}:{self.target_entity_id}"
