import logging

from rest_framework import serializers

from apps.accounts.models.user_role import UserRole
from apps.reference.models.persona import Persona
from apps.reference.models.account_role import AccountRole

logger = logging.getLogger(__name__)


class PersonaSerializer(serializers.ModelSerializer):
    """
    Serializer for Persona catalog entries.
    """

    class Meta:
        model = Persona
        fields = ["id", "name", "description", "is_active", "created_at"]
        read_only_fields = fields
        ref_name = "ProfilesPersonaSerializer"


class AssignPersonaSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    profile_id = serializers.CharField()

    def validate(self, data):
        profile_id = data["profile_id"]
        user_id = data["user_id"]

        try:
            profile = AccountRole.objects.get(id=profile_id)
        except AccountRole.DoesNotExist:
            raise serializers.ValidationError("Invalid profile_id.")

        if UserRole.objects.filter(
            user__user_id=user_id, profile=profile, status="ACTIVE"
        ).exists():
            raise serializers.ValidationError("User already has this profile assigned.")

        data["profile"] = profile  # carry forward the object
        return data

    def create(self, validated_data):
        return UserRole.objects.create(
            user_id=validated_data["user_id"],
            profile=validated_data["profile"],
            status="PENDING_APPROVAL",
            # granted_by=self.context["request"].user.user_id,  # add if UserRole has this field
        )
