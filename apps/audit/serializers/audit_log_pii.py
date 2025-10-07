from rest_framework import serializers

from apps.audit.models import AuditLogPII


class AuditLogPIISerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLogPII
        fields = [
            "event_id",
            "actor_user_id",
            "actor_service_name",
            "is_impersonated_action",
            "impersonator_user_id",
            "target_user_id",
            "target_entity_type",
            "target_entity_id",
            "event_type",
            "timestamp",
            "success",
            "ip_address",
            "user_agent",
            "details",
        ]

    def validate_details(self, value):
        # GDPR compliance
        pii_keys = {
            "first_name",
            "last_name",
            "full_name",
            "email",
            "phone",
            "address",
            "dob",
            "date_of_birth",
            "ssn",
            "passport",
            "credit_card",
            "iban",
            "bank_account",
            "street",
            "city",
            "zip",
            "postal",
            "country",
        }
        if isinstance(value, dict):
            for key in value.keys():
                if key.lower() in pii_keys:
                    raise serializers.ValidationError(
                        f"PII key '{key}' is not allowed in audit log details."
                    )
        return value
