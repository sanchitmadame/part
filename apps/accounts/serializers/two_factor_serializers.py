"""
Two-factor authentication serializers for TOTP, SMS, and backup codes.
"""
from rest_framework import serializers


class TwoFAStatusSerializer(serializers.Serializer):
    """
    Serializer for 2FA status response.
    """
    totp_enabled = serializers.BooleanField()
    sms_enabled = serializers.BooleanField()
    backup_count = serializers.IntegerField()
    global_2fa_enabled = serializers.BooleanField()


class TOTPSetupSerializer(serializers.Serializer):
    """
    Serializer for TOTP setup response (Authenticator App).
    """
    secret_key = serializers.CharField(help_text="Base32 secret key for authenticator app")
    qr_code_url = serializers.CharField(help_text="QR code URL for easy setup")
    qr_uri = serializers.CharField(help_text="Provisioning URI for authenticator app")
    qr_code_image = serializers.CharField(help_text="Base64 encoded QR code image (PNG)")
    backup_codes = serializers.ListField(
        child=serializers.CharField(),
        help_text="Backup codes for recovery"
    )
    backup_codes_needed = serializers.BooleanField()
    method_id = serializers.CharField(help_text="2FA method ID")


class TOTPVerifySerializer(serializers.Serializer):
    """
    Serializer for TOTP verification request.
    """
    code = serializers.CharField(
        min_length=6,
        max_length=6,
        help_text="6-digit TOTP code from authenticator app"
    )

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Code must contain only digits")
        return value


class TOTPDisableSerializer(serializers.Serializer):
    """
    Serializer for TOTP disable request.
    """
    confirm = serializers.BooleanField(
        default=True,
        help_text="Confirmation to disable TOTP"
    )


class SMSSetupRequestSerializer(serializers.Serializer):
    """
    Serializer for SMS 2FA setup request.
    """
    phone_number = serializers.CharField(
        required=False,
        help_text="Phone number (optional, uses account phone if not provided)"
    )


class SMSVerifySerializer(serializers.Serializer):
    """
    Serializer for SMS verification request.
    """
    code = serializers.CharField(
        min_length=6,
        max_length=6,
        help_text="6-digit SMS verification code"
    )

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Code must contain only digits")
        return value


class SMSDisableSerializer(serializers.Serializer):
    """
    Serializer for SMS 2FA disable request.
    """
    confirm = serializers.BooleanField(
        default=True,
        help_text="Confirmation to disable SMS 2FA"
    )


class BackupCodeGenerateSerializer(serializers.Serializer):
    """
    Serializer for backup code generation request and response.
    """
    count = serializers.IntegerField(
        default=10,
        min_value=5,
        max_value=20,
        help_text="Number of backup codes to generate (5-20)"
    )
    codes = serializers.ListField(
        child=serializers.CharField(),
        read_only=True,
        help_text="Generated backup codes"
    )


class BackupCodeVerifySerializer(serializers.Serializer):
    """
    Serializer for backup code verification request.
    """
    code = serializers.CharField(
        min_length=8,
        max_length=8,
        help_text="8-character backup code"
    )

    def validate_code(self, value):
        # Backup codes should be alphanumeric uppercase
        if not value.isalnum() or not value.isupper():
            raise serializers.ValidationError(
                "Backup code must be 8 uppercase alphanumeric characters"
            )
        return value


class TwoFactorLoginVerifySerializer(serializers.Serializer):
    """
    Serializer for 2FA verification during login.
    """
    METHOD_CHOICES = [
        ("TOTP", "TOTP"),
        ("SMS", "SMS"),
        ("BACKUP", "Backup Code")
    ]
    
    code = serializers.CharField(
        help_text="2FA verification code"
    )
    method = serializers.ChoiceField(
        choices=METHOD_CHOICES,
        help_text="2FA method being used"
    )

    def validate(self, attrs):
        code = attrs.get('code')
        method = attrs.get('method')
        
        if method in ['TOTP', 'SMS'] and len(code) != 6:
            raise serializers.ValidationError(
                "TOTP and SMS codes must be 6 digits"
            )
        elif method == 'BACKUP' and len(code) != 8:
            raise serializers.ValidationError(
                "Backup codes must be 8 characters"
            )
        
        if method in ['TOTP', 'SMS'] and not code.isdigit():
            raise serializers.ValidationError(
                "TOTP and SMS codes must contain only digits"
            )
        elif method == 'BACKUP' and (not code.isalnum() or not code.isupper()):
            raise serializers.ValidationError(
                "Backup codes must be uppercase alphanumeric"
            )
        
        return attrs


class TwoFactorSetupSerializer(serializers.Serializer):
    """
    Serializer for general 2FA setup operations.
    """
    method = serializers.ChoiceField(
        choices=[("TOTP", "TOTP"), ("SMS", "SMS")],
        help_text="2FA method to setup"
    )


class TwoFactorVerificationSerializer(serializers.Serializer):
    """
    Serializer for general 2FA verification operations.
    """
    code = serializers.CharField(
        help_text="Verification code"
    )
    method = serializers.ChoiceField(
        choices=[("TOTP", "TOTP"), ("SMS", "SMS"), ("BACKUP", "Backup Code")],
        help_text="2FA method"
    )


class BackupCodeSerializer(serializers.Serializer):
    """
    Serializer for backup code operations.
    """
    code = serializers.CharField(
        min_length=8,
        max_length=8,
        help_text="8-character backup code"
    )
    remaining_codes = serializers.IntegerField(
        read_only=True,
        help_text="Number of remaining unused backup codes"
    )
    code_valid = serializers.BooleanField(
        read_only=True,
        help_text="Whether the backup code was valid"
    )