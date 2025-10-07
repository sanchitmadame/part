import logging
from datetime import date

from rest_framework import serializers

from apps.profiles.models.user_profile_detail import UserProfileDetail
from apps.profiles.services.profile_service import encrypt_pii_field, decrypt_pii_field, PII_FIELDS

logger = logging.getLogger(__name__)


class UserProfileDetailSerializer(serializers.ModelSerializer):
    """
    Serializes the user's PII profile details. Handles encryption/decryption for PII fields.
    """

    primary_email = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = UserProfileDetail
        fields = [
            "profile_detail_id",
            "user",
            "first_name",
            "middle_name",
            "last_name",
            "display_name",
            "date_of_birth",
            "profile_picture_url",
            "bio",
            "preferred_language",
            "preferred_timezone",
            "preferred_currency",
            "deleted_at",
            "primary_email",
        ]
        read_only_fields = ["profile_detail_id", "user", "deleted_at", "primary_email"]

    def get_primary_email(self, instance):
        user = getattr(instance, 'user', None)
        return getattr(user, 'primary_email', None)

    def to_internal_value(self, data):
        iv = super().to_internal_value(data)
        for fld in PII_FIELDS:
            if fld in iv and iv.get(fld):
                iv[fld] = encrypt_pii_field(iv[fld])
        return iv

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        for fld in PII_FIELDS:
            if fld in rep and rep.get(fld):
                rep[fld] = decrypt_pii_field(rep[fld])
        return rep

    def validate_date_of_birth(self, value):
        if value and value > date.today():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value
