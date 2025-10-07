from rest_framework import serializers

from .models import ConsentType, UserConsent


class ConsentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentType
        fields = ["code", "description", "latest_version", "is_active"]


class UserConsentSerializer(serializers.ModelSerializer):
    consent_type = serializers.SlugRelatedField(
        slug_field="code", queryset=ConsentType.objects.all()
    )

    class Meta:
        model = UserConsent
        fields = ["id", "user", "consent_type", "status", "version", "timestamp"]
        read_only_fields = ["id", "user", "timestamp"]
