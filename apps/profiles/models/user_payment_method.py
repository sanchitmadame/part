import uuid
from django.db import models
from apps.accounts.models import User
from apps.profiles.models.user_address import UserAddress
from apps.common.models.common import TimestampedModel
from apps.reference.models import PaymentMethodType, PaymentMethodStatus, PaymentMethodPurpose


class UserPaymentMethod(TimestampedModel):
    """
    Stores payment method tokens/metadata (PCI/PII). All PII fields should be encrypted at rest.
    Uses PaymentMethodType, PaymentMethodStatus, and PaymentMethodPurpose as ForeignKeys.
    """

    payment_method_id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="payment_methods"
    )
    method_type = models.ForeignKey(PaymentMethodType, to_field='code', db_column='method_type', on_delete=models.PROTECT)
    purpose = models.ForeignKey(PaymentMethodPurpose, to_field='code', db_column='purpose', on_delete=models.PROTECT)
    status = models.ForeignKey(PaymentMethodStatus, to_field='code', db_column='status', on_delete=models.PROTECT)
    deleted_at = models.DateTimeField(null=True, blank=True)
    payment_processor = models.CharField(max_length=50, null=True, blank=True)
    processor_token = models.CharField(
        max_length=255, null=True, blank=True, unique=True
    )
    card_brand = models.CharField(max_length=50, null=True, blank=True)
    card_last4 = models.CharField(max_length=4, null=True, blank=True)
    card_expiry_month = models.PositiveSmallIntegerField(null=True, blank=True)
    card_expiry_year = models.PositiveSmallIntegerField(null=True, blank=True)
    cardholder_name = models.CharField(
        max_length=255, null=True, blank=True
    )  # Encrypted
    bank_name = models.CharField(max_length=100, null=True, blank=True)
    account_holder_name = models.CharField(
        max_length=255, null=True, blank=True
    )  # Encrypted
    account_number_last4 = models.CharField(max_length=4, null=True, blank=True)
    account_iban_masked = models.CharField(max_length=50, null=True, blank=True)
    account_routing_number_masked = models.CharField(
        max_length=50, null=True, blank=True
    )
    account_country_code = models.CharField(max_length=2, null=True, blank=True)
    account_currency_code = models.CharField(max_length=3, null=True, blank=True)
    encrypted_bank_details = models.TextField(null=True, blank=True)
    wallet_provider = models.CharField(max_length=50, null=True, blank=True)
    wallet_identifier = models.CharField(
        max_length=255, null=True, blank=True
    )  # Masked/Encrypted
    billing_address = models.ForeignKey(
        UserAddress, null=True, blank=True, on_delete=models.SET_NULL
    )

    class Meta:
        db_table = "user_payment_methods"
        verbose_name = "User Payment Method"
        verbose_name_plural = "User Payment Methods"

    def __str__(self):
        return f"{self.user} Payment Method"
