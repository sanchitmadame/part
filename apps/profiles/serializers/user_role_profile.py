import logging

from rest_framework import serializers

from apps.reference.models.account_role import AccountRole

logger = logging.getLogger(__name__)


class ProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for Profile catalog entries.
    """

    persona = serializers.StringRelatedField()

    class Meta:
        model = AccountRole
        fields = [
            "id",
            "name",
            "persona",
            "role_type",
            "description",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields
        ref_name = "ProfilesProfileSerializer"
