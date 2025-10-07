from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "event_id",
            "user_id",
            "target_user_id",
            "impersonator_user_id",
            "target_entity_type",
            "target_entity_id",
            "event_type",
            "timestamp",
            "ip_address",
            "user_agent",
            "details",
        ]
