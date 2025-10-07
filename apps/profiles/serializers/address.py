from rest_framework import serializers

from apps.profiles.models.user_address import UserAddress
from apps.profiles.services.address_service import PII_FIELDS, encrypt_pii_field, decrypt_pii_field


class UserAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAddress
        fields = "__all__"
        read_only_fields = ["address_id", "user", "created_at", "updated_at", "deleted_at"]

    def to_internal_value(self, data):
        """Encrypt PII fields before saving to database"""
        internal_value = super().to_internal_value(data)
        
        # Encrypt PII fields
        for field in PII_FIELDS:
            if field in internal_value and internal_value[field]:
                internal_value[field] = encrypt_pii_field(internal_value[field])
                
        return internal_value

    def to_representation(self, instance):
        """Decrypt PII fields before sending to client"""
        representation = super().to_representation(instance)
        
        # Decrypt PII fields
        for field in PII_FIELDS:
            if field in representation and representation[field]:
                representation[field] = decrypt_pii_field(representation[field])
                
        return representation

    def validate_street_address_1(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Street address cannot be blank.")
        return value

    def validate_country_code(self, value):
        if not value or len(value) != 2 or not value.isalpha():
            raise serializers.ValidationError(
                "Country must be a valid 2-letter ISO code."
            )
        return value
