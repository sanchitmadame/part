import logging
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User, VerificationCode, EmailLog

logger = logging.getLogger(__name__)



class EmailVerifyRequestSerializer(serializers.Serializer):
    code = serializers.CharField(required=True)
    redirect = serializers.CharField(required=True)


class EmailVerificationRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    redirect_path = serializers.CharField(required=True)


class EmailSentLogSaveSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailLog
        fields = ['user_email', 'email_type', 'unique_code']

    def create(self, validated_data):
        validated_data['expires_at'] = timezone.now() + timedelta(minutes=10)
        return super().create(validated_data)





class EmailVerificationConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(max_length=6)

    def validate(self, attrs):
        user = User.objects.get(primary_email=attrs["email"])
        now = timezone.now()
        try:
            vc = VerificationCode.objects.get(
                user=user, type="EMAIL", code=attrs["code"], used=False
            )
        except VerificationCode.DoesNotExist:
            raise serializers.ValidationError("Invalid or expired code.")
        if vc.expires_at < now:
            raise serializers.ValidationError("Code has expired.")
        attrs["user"] = user
        attrs["vc"] = vc
        return attrs

    def save(self):
        vc = self.validated_data.pop("vc")
        user = self.validated_data.pop("user")
        # Mark used and optionally set a flag on user
        vc.used = True
        vc.save()
        # set email_verified on user if field exists
        if hasattr(user, "is_email_verified"):
            user.is_email_verified = True
            user.save()
        return user


class ResendEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    redirect_path = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Optional redirect path after verification",
    )

    def validate_email(self, value):
        if not User.objects.filter(primary_email=value).exists():
            raise serializers.ValidationError("No account found with this email.")
        return value
