from rest_framework import serializers
from datetime import date

from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail, UserAddress
from apps.profiles.services.profile_service import decrypt_profile_data
from apps.reference.models import VerificationMethodType, AddressType


class SetupPINSerializer(serializers.Serializer):
    """Serializer for PIN creation in setup flow."""
    
    pin = serializers.CharField(
        max_length=6,
        min_length=6,
        help_text="6-digit PIN code"
    )
    
    def validate_pin(self, value):
        """Validate PIN format and security."""
        if not value.isdigit():
            raise serializers.ValidationError("PIN must contain only digits.")
        
        if len(value) != 6:
            raise serializers.ValidationError("PIN must be exactly 6 digits.")
        
        # Prevent common weak patterns
        weak_patterns = ['123456', '654321', '000000', '111111', '222222', 
                        '333333', '444444', '555555', '666666', '777777', 
                        '888888', '999999', '012345', '543210']
        
        if value in weak_patterns:
            raise serializers.ValidationError("PIN cannot be a common or sequential pattern.")
        
        return value


class SetupVerificationRequestSerializer(serializers.Serializer):
    """Serializer for requesting verification codes in setup flow."""
    
    type = serializers.ChoiceField(
        choices=[('email', 'Email'), ('phone', 'Phone')],
        help_text="Type of verification (email or phone)"
    )
    
    def validate(self, attrs):
        """Validate verification request based on user data."""
        user = self.context['request'].user
        verification_type = attrs['type']
        
        if verification_type == 'email':
            if not user.primary_email:
                raise serializers.ValidationError("No email address available for verification.")
        elif verification_type == 'phone':
            if not user.primary_phone:
                raise serializers.ValidationError("No phone number available for verification.")
        
        return attrs


class SetupVerificationConfirmSerializer(serializers.Serializer):
    """Serializer for confirming verification codes in setup flow."""
    
    type = serializers.ChoiceField(
        choices=[('email', 'Email'), ('phone', 'Phone')],
        help_text="Type of verification (email or phone)"
    )
    code = serializers.CharField(
        max_length=6,
        min_length=6,
        help_text="6-digit verification code"
    )
    
    def validate_code(self, value):
        """Validate verification code format."""
        if not value.isdigit():
            raise serializers.ValidationError("Verification code must contain only digits.")
        
        if len(value) != 6:
            raise serializers.ValidationError("Verification code must be exactly 6 digits.")
        
        return value


class SetupPreferencesSerializer(serializers.Serializer):
    """Serializer for user preferences setup."""
    
    preferred_language = serializers.CharField(
        max_length=255,
        default="en-US",
        help_text="Preferred language code (e.g., en-US, nl-NL)"
    )
    preferred_currency = serializers.CharField(
        max_length=255,
        default="EUR",
        help_text="Preferred currency code (e.g., EUR, USD)"
    )
    preferred_timezone = serializers.CharField(
        max_length=255,
        default="UTC",
        help_text="Preferred timezone (e.g., UTC, Europe/Amsterdam)"
    )
    verification_method = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Preferred verification method (SMS or WHATSAPP)"
    )
    
    def validate_verification_method(self, value):
        """Validate verification method exists."""
        if value:
            try:
                VerificationMethodType.objects.get(code=value)
            except VerificationMethodType.DoesNotExist:
                raise serializers.ValidationError("Invalid verification method.")
        return value


class SetupAddressSerializer(serializers.Serializer):
    """Serializer for address data in profile setup."""
    
    address_type = serializers.CharField(
        max_length=50,
        help_text="Address type code (e.g., RESIDENTIAL, BILLING)"
    )
    recipient_name = serializers.CharField(
        max_length=200,
        required=False,
        allow_blank=True
    )
    organization_name = serializers.CharField(
        max_length=200,
        required=False,
        allow_blank=True
    )
    street_address_1 = serializers.CharField(
        max_length=255,
        help_text="Primary street address"
    )
    street_address_2 = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        help_text="Secondary street address (apartment, suite, etc.)"
    )
    city = serializers.CharField(
        max_length=100,
        help_text="City name"
    )
    state_province_region = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        help_text="State, province, or region"
    )
    postal_code = serializers.CharField(
        max_length=20,
        help_text="Postal or ZIP code"
    )
    country_code = serializers.CharField(
        max_length=2,
        default="NL",
        help_text="Two-letter country code (ISO 3166-1 alpha-2)"
    )
    
    def validate_address_type(self, value):
        """Validate address type exists."""
        try:
            AddressType.objects.get(code=value)
        except AddressType.DoesNotExist:
            raise serializers.ValidationError("Invalid address type.")
        return value
    
    def validate_country_code(self, value):
        """Validate country code format."""
        if len(value) != 2:
            raise serializers.ValidationError("Country code must be exactly 2 characters.")
        return value.upper()


class SetupCompleteProfileSerializer(serializers.Serializer):
    """Serializer for complete profile setup including addresses."""
    
    # Profile fields
    first_name = serializers.CharField(
        max_length=100,
        help_text="First name"
    )
    middle_name = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        help_text="Middle name (optional)"
    )
    last_name = serializers.CharField(
        max_length=100,
        help_text="Last name"
    )
    display_name = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        help_text="Display name (optional)"
    )
    date_of_birth = serializers.DateField(
        help_text="Date of birth (YYYY-MM-DD)"
    )
    profile_picture_url = serializers.CharField(
        max_length=512,
        required=False,
        allow_blank=True,
        help_text="Profile picture URL (optional)"
    )
    bio = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Bio/description (optional)"
    )
    gender = serializers.CharField(
        max_length=16,
        required=False,
        allow_blank=True,
        help_text="Gender code (MALE, FEMALE, OTHER)"
    )
    
    # Contact recovery fields on User
    recovery_email = serializers.EmailField(required=False, allow_blank=True)
    recovery_phone = serializers.CharField(required=False, allow_blank=True, max_length=255)
    
    # Address data
    addresses = SetupAddressSerializer(
        many=True,
        required=False,
        help_text="List of addresses (residential, billing, etc.)"
    )
    
    def validate_date_of_birth(self, value):
        """Validate date of birth."""
        if value > date.today():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        
        # Check minimum age (e.g., 13 years old)
        from datetime import timedelta
        min_age_date = date.today() - timedelta(days=13*365)
        if value > min_age_date:
            raise serializers.ValidationError("User must be at least 13 years old.")
        
        return value
    
    def validate_gender(self, value):
        if not value:
            return value
        from apps.reference.models import GenderType
        try:
            GenderType.objects.get(code=value)
        except GenderType.DoesNotExist:
            raise serializers.ValidationError("Invalid gender code.")
        return value
    
    def validate_addresses(self, value):
        """Validate addresses data."""
        if not value:
            return value
        
        # Check for duplicate address types
        address_types = [addr['address_type'] for addr in value]
        if len(address_types) != len(set(address_types)):
            raise serializers.ValidationError("Duplicate address types are not allowed.")
        
        # Ensure at least one required field per address
        for addr in value:
            if not addr.get('street_address_1'):
                raise serializers.ValidationError("Street address is required for all addresses.")
            if not addr.get('city'):
                raise serializers.ValidationError("City is required for all addresses.")
            if not addr.get('postal_code'):
                raise serializers.ValidationError("Postal code is required for all addresses.")
        
        return value


class SetupProgressSerializer(serializers.Serializer):
    """Serializer for setup progress response."""
    
    pin_created = serializers.BooleanField(read_only=True)
    phone_verified = serializers.BooleanField(read_only=True)
    email_verified = serializers.BooleanField(read_only=True)
    preferences_set = serializers.BooleanField(read_only=True)
    security_methods_configured = serializers.BooleanField(read_only=True)
    profile_completed = serializers.BooleanField(read_only=True)
    addresses_added = serializers.BooleanField(read_only=True)
    completion_percentage = serializers.IntegerField(read_only=True)
    completed_steps = serializers.IntegerField(read_only=True)
    total_steps = serializers.IntegerField(read_only=True)
    is_complete = serializers.BooleanField(read_only=True)


class AccountPortalUnifiedSerializer(serializers.ModelSerializer):
    """
    Unified serializer for complete account portal data.
    Combines user, profile, addresses, and setup progress.
    """
    
    # Profile information
    profile = serializers.SerializerMethodField()
    
    # Addresses
    addresses = serializers.SerializerMethodField()
    
    # Setup progress
    setup_progress = serializers.SerializerMethodField()
    
    # PIN status
    pin_status = serializers.SerializerMethodField()
    
    # Security methods
    security_methods = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'user_id', 'primary_email', 'email_verified', 
            'primary_phone', 'phone_verified',
            'recovery_email', 'recovery_email_verified', 
            'recovery_phone', 'recovery_phone_verified',
            'verification_method', 'is_2fa_globally_enabled', 
            'date_joined', 'last_login',
            'profile', 'addresses', 'setup_progress', 
            'pin_status', 'security_methods'
        ]
        read_only_fields = [
            'user_id', 'date_joined', 'last_login'
        ]
    
    def get_profile(self, obj):
        """Get profile information."""
        try:
            profile = obj.profile_detail
            raw = {
                'first_name': profile.first_name,
                'middle_name': profile.middle_name,
                'last_name': profile.last_name,
                'display_name': profile.display_name,
                'bio': profile.bio,
                'preferred_language': profile.preferred_language,
                'preferred_timezone': profile.preferred_timezone,
                'preferred_currency': profile.preferred_currency,
            }
            decrypted = decrypt_profile_data(raw)
            return {
                'first_name': decrypted.get('first_name'),
                'middle_name': decrypted.get('middle_name'),
                'last_name': decrypted.get('last_name'),
                'display_name': decrypted.get('display_name'),
                'date_of_birth': profile.date_of_birth,
                'profile_picture_url': profile.profile_picture_url,
                'gender': (profile.gender.code if profile.gender_id else None),
                'bio': decrypted.get('bio'),
                'preferred_language': decrypted.get('preferred_language'),
                'preferred_timezone': decrypted.get('preferred_timezone'),
                'preferred_currency': decrypted.get('preferred_currency'),
            }
        except UserProfileDetail.DoesNotExist:
            return None
    
    def get_addresses(self, obj):
        """Get user addresses."""
        addresses = UserAddress.objects.filter(
            user=obj, 
            deleted_at__isnull=True
        ).select_related('address_type')
        
        return [
            {
                'address_id': str(addr.address_id),
                'address_type': addr.address_type.code,
                'recipient_name': addr.recipient_name,
                'organization_name': addr.organization_name,
                'street_address_1': addr.street_address_1,
                'street_address_2': addr.street_address_2,
                'city': addr.city,
                'state_province_region': addr.state_province_region,
                'postal_code': addr.postal_code,
                'country_code': addr.country_code
            }
            for addr in addresses
        ]
    
    def get_setup_progress(self, obj):
        """Get setup progress information."""
        from apps.accounts.services.account_setup_service import AccountSetupService
        service = AccountSetupService()
        result = service.get_setup_progress(obj)
        return result['data'] if result['success'] else None
    
    def get_pin_status(self, obj):
        """Get PIN status information."""
        from apps.accounts.models import UserPIN
        try:
            pin = UserPIN.objects.get(user=obj)
            return {
                'has_pin': True,
                'is_locked': pin.is_locked(),
                'status': pin.status.code,
                'failed_attempts': pin.failed_attempts,
                'locked_until': pin.locked_until,
                'last_used_at': pin.last_used_at
            }
        except UserPIN.DoesNotExist:
            return {
                'has_pin': False,
                'is_locked': False,
                'status': None,
                'failed_attempts': 0,
                'locked_until': None,
                'last_used_at': None
            }
    
    def get_security_methods(self, obj):
        """Get configured security methods."""
        methods = {
            'pin_enabled': False,
            'sms_enabled': False,
            'whatsapp_enabled': False,
            'authenticator_enabled': False,
            'email_2fa_enabled': False
        }
        
        # Check PIN
        from apps.accounts.models import UserPIN
        try:
            pin = UserPIN.objects.get(user=obj)
            methods['pin_enabled'] = (pin.status_id == 'ACTIVE' and not pin.is_locked())
        except UserPIN.DoesNotExist:
            pass
        
        # Check verification method
        if obj.verification_method:
            if obj.verification_method.code == 'SMS':
                methods['sms_enabled'] = obj.phone_verified
            elif obj.verification_method.code == 'WHATSAPP':
                methods['whatsapp_enabled'] = obj.phone_verified
        
        # Check authenticator (TOTP)
        from apps.accounts.models import TwoFactorMethod
        try:
            TwoFactorMethod.objects.get(user=obj, method='TOTP', enabled=True)
            methods['authenticator_enabled'] = True
        except TwoFactorMethod.DoesNotExist:
            pass
        
        # Email 2FA is based on email verification
        methods['email_2fa_enabled'] = obj.email_verified
        
        return methods


class PinDisableSerializer(serializers.Serializer):
    """Serializer for disabling PIN in setup flow."""
    confirm = serializers.BooleanField(
        default=True,
        help_text="Confirmation to disable PIN"
    )
