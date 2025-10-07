from rest_framework import serializers

from apps.accounts.models import APIKey


class APIKeySerializer(serializers.ModelSerializer):
    class Meta:
        model = APIKey
        fields = [
            "key_id",
            "name",
            "key",
            "user",
            "created_at",
            "last_used_at",
            "is_active",
        ]
        read_only_fields = ["key_id", "user", "created_at", "last_used_at"]
        extra_kwargs = {
            "key": {"write_only": True},
        }
