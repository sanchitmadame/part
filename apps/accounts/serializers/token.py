import hashlib

from django.contrib.auth.hashers import make_password
from rest_framework import serializers
from datetime import timedelta
from django.utils import timezone
from apps.accounts.models.tokens import VerificationToken


class VerificationTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = VerificationToken
        fields = [
            "user",
            "email_type",
            "token_hash",
            "target",
            "expires_at"        ]
        read_only_fields = ["token_id", "created_at", "updated_at", "expires_at"]

    def create(self, validated_data):
        validated_data["expires_at"] = timezone.now() + timedelta(minutes=10)
        # validated_data["token_hash"] = make_password(validated_data.get('token'))
        return super().create(validated_data)
