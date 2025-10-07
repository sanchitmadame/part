from rest_framework import serializers
from apps.profiles.models.user_verification import UserVerification
from apps.reference.models import VerificationType, VerificationStatus


class UserVerificationSerializer(serializers.ModelSerializer):
    """
    Serializer for UserVerification. Uses VerificationType and VerificationStatus as SlugRelatedFields (code).
    """

    verification_type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=VerificationType.objects.all(),
        help_text="Type of verification (e.g., INDIVIDUAL_KYC, BUSINESS_KYB)",
    )
    status = serializers.SlugRelatedField(
        slug_field="code",
        queryset=VerificationStatus.objects.all(),
        help_text="Status of verification (e.g., VERIFIED, REJECTED, etc.)",
    )

    class Meta:
        model = UserVerification
        fields = [
            "verification_id",
            "user",
            "verification_type",
            "status",
            "vendor_reference_id",
            "country_context",
            "verified_at",
            "last_checked_at",
            "rejected_reason",
            "deleted_at",
        ]
        read_only_fields = ["verification_id", "user", "deleted_at"]
