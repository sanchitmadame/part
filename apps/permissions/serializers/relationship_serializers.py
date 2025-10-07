import logging

from rest_framework import serializers

from .models import Relationship

logger = logging.getLogger(__name__)


class RelationshipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Relationship
        fields = [
            "id",
            "initiator",
            "target",
            "relationship_type",
            "status",
            "permissions",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "initiator", "status", "created_at", "updated_at"]

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["initiator"] = request.user
        return super().create(validated_data)

    def run_validation(self, data=serializers.empty):
        try:
            return super().run_validation(data)
        except serializers.ValidationError as exc:
            request = self.context.get("request")
            logger.warning(
                "RelationshipSerializer: validation error",
                extra={
                    "errors": exc.detail,
                    "data": data,
                    "user_id": getattr(request.user, "pk", None) if request else None,
                    "request_id": getattr(request, "id", None) if request else None,
                },
            )
            raise
