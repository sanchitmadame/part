import uuid

from django.db import models

from apps.accounts.models import User


class AuditLog(models.Model):
    event_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.ForeignKey(
        User,
        related_name="actor_audit_logs",
        on_delete=models.SET_NULL,
        null=True,
        db_column="user_id",
    )
    target_user_id = models.ForeignKey(
        User,
        related_name="target_audit_logs",
        on_delete=models.SET_NULL,
        null=True,
        db_column="target_user_id",
    )
    impersonator_user_id = models.ForeignKey(
        User,
        related_name="impersonator_audit_logs",
        on_delete=models.SET_NULL,
        null=True,
        db_column="impersonator_user_id",
    )
    target_entity_type = models.CharField(max_length=100, blank=True, null=True)
    target_entity_id = models.CharField(max_length=100, blank=True, null=True)
    event_type = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    details = models.JSONField(blank=True, null=True)
    actor_description = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = "audit_log"
        indexes = [
            models.Index(fields=["user_id"]),
            models.Index(fields=["target_user_id"]),
            models.Index(fields=["impersonator_user_id"]),
            models.Index(fields=["event_type"]),
            models.Index(fields=["timestamp"]),
        ]
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.timestamp} | {self.event_type} | {self.user_id_id} -> {self.target_user_id_id}"
