from rest_framework import serializers
from apps.profiles.models.user_address import UserAddress
from apps.reference.models import AddressType


class UserAddressSerializer(serializers.ModelSerializer):
    """
    Serializer for UserAddress. Uses AddressType as a SlugRelatedField (code).
    """

    address_type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=AddressType.objects.all(),
        help_text="Type of address (e.g., PRIMARY, BILLING, etc.)",
    )

    class Meta:
        model = UserAddress
        fields = [
            "address_id",
            "user",
            "address_type",
            "recipient_name",
            "organization_name",
            "street_address_1",
            "street_address_2",
            "city",
            "state_province_region",
            "postal_code",
            "country_code",
            "deleted_at",
        ]
        read_only_fields = ["address_id", "user", "deleted_at"]
