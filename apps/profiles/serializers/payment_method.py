from rest_framework import serializers
from apps.profiles.models.user_payment_method import UserPaymentMethod
from apps.profiles.models.user_payment_method_assignment import (
    UserPaymentMethodAssignment,
)
from apps.reference.models import (
    PaymentMethodType, PaymentMethodStatus, PaymentMethodPurpose, PaymentContextType
)


class UserPaymentMethodSerializer(serializers.ModelSerializer):
    """
    Serializer for UserPaymentMethod. Uses PaymentMethodType, PaymentMethodStatus, and PaymentMethodPurpose as SlugRelatedFields (code).
    """

    is_default_in_context = serializers.SerializerMethodField()

    method_type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=PaymentMethodType.objects.all(),
        help_text="Type of payment method (e.g., CARD, BANK_ACCOUNT, etc.)",
    )
    status = serializers.SlugRelatedField(
        slug_field="code",
        queryset=PaymentMethodStatus.objects.all(),
        help_text="Status of payment method (e.g., ACTIVE, EXPIRED, etc.)",
    )
    purpose = serializers.SlugRelatedField(
        slug_field="code",
        queryset=PaymentMethodPurpose.objects.all(),
        help_text="Purpose of payment method (e.g., PAYIN, PAYOUT, BOTH)",
    )

    class Meta:
        model = UserPaymentMethod
        fields = [
            "payment_method_id",
            "user",
            "method_type",
            "purpose",
            "status",
            "deleted_at",
            "payment_processor",
            "processor_token",
            "card_brand",
            "card_last4",
            "card_expiry_month",
            "card_expiry_year",
            "cardholder_name",
            "bank_name",
            "account_holder_name",
            "account_number_last4",
            "account_iban_masked",
            "account_routing_number_masked",
            "account_country_code",
            "account_currency_code",
            "encrypted_bank_details",
            "wallet_provider",
            "wallet_identifier",
            "billing_address",
            "is_default_in_context",
        ]
        read_only_fields = ["payment_method_id", "user", "deleted_at"]

    def get_is_default_in_context(self, obj) -> bool:
        request = self.context.get("request")
        if not request or not getattr(request, "user", None):
            return False
        params = getattr(request, "query_params", {})
        context_type_code = params.get("context_type")
        context_value = params.get("context_value")
        purpose_code = params.get("purpose")
        if not (context_type_code and context_value and purpose_code):
            return False
        return UserPaymentMethodAssignment.objects.filter(
            user=request.user,
            payment_method=obj,
            context_type__code=context_type_code,
            context_value=context_value,
            purpose__code=purpose_code,
            is_default_in_context=True,
        ).exists()


class UserPaymentMethodAssignmentSerializer(serializers.ModelSerializer):
    """
    Serializer for UserPaymentMethodAssignment. Uses PaymentContextType and PaymentMethodPurpose as SlugRelatedFields (code).
    """

    context_type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=PaymentContextType.objects.all(),
        help_text="Context type for payment method assignment (e.g., GLOBAL, PERSONA, etc.)",
    )
    purpose = serializers.SlugRelatedField(
        slug_field="code",
        queryset=PaymentMethodPurpose.objects.all(),
        help_text="Purpose of payment method assignment (e.g., PAYIN, PAYOUT, BOTH)",
    )

    class Meta:
        model = UserPaymentMethodAssignment
        fields = [
            "assignment_id",
            "user",
            "payment_method",
            "context_type",
            "context_value",
            "purpose",
            "is_default_in_context",
        ]
        read_only_fields = ["assignment_id", "user"]


class SetDefaultPaymentMethodSerializer(serializers.Serializer):
    """Request serializer to set a default payment method within a scope."""

    payment_method = serializers.PrimaryKeyRelatedField(queryset=UserPaymentMethod.objects.all())
    context_type = serializers.SlugRelatedField(slug_field="code", queryset=PaymentContextType.objects.all())
    context_value = serializers.CharField(max_length=100)
    purpose = serializers.SlugRelatedField(slug_field="code", queryset=PaymentMethodPurpose.objects.all())

    def validate_payment_method(self, value: UserPaymentMethod):
        request = self.context.get("request")
        if not request or not getattr(request, "user", None):
            raise serializers.ValidationError("Invalid request context.")
        if value.user != request.user:
            raise serializers.ValidationError("Payment method does not belong to the current user.")
        if value.deleted_at is not None:
            raise serializers.ValidationError("Payment method has been deleted.")
        return value
