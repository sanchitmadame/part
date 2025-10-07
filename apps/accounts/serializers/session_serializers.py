"""
Session serializers for managing user sessions and tokens.
"""
import logging

from rest_framework import serializers
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

logger = logging.getLogger(__name__)


class SessionSerializer(serializers.ModelSerializer):
    """
    Lists a single refresh-token record as a 'session'.
    """
    device_id = serializers.CharField(source="id")
    jti = serializers.CharField()
    created = serializers.DateTimeField(source="created_at")
    expires = serializers.DateTimeField(source="expires_at")

    class Meta:
        model = OutstandingToken
        fields = ("device_id", "jti", "created", "expires")


class DeviceSerializer(serializers.Serializer):
    """
    Serializer for device management.
    """
    pass 