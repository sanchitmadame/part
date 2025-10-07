from rest_framework import serializers

from apps.audit.models.audit_log_business import AuditLogBusiness


class AuditLogBusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLogBusiness
        fields = [
            "event_id",
            "actor_user_id",
            "is_impersonated_action",
            "impersonator_user_id",
            "event_type",
            "timestamp",
            "target_entity_type",
            "target_entity_id",
            "details",
        ]
        read_only_fields = fields
