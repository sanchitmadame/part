import uuid
from django.db import models
from django.db.models import Q
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import AddressType


class UserAddress(TimestampedModel):
    """
    Stores physical addresses for users, categorized by type (e.g., primary, billing).
    Contains sensitive PII requiring encryption and strict access control.
    Linked to Auth service's user_id.
    Uses AddressType as a ForeignKey for address_type.
    """

    address_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    address_type = models.ForeignKey(AddressType, to_field='code', db_column='address_type', on_delete=models.PROTECT)
    recipient_name = models.CharField(max_length=200, null=True, blank=True)
    organization_name = models.CharField(max_length=200, null=True, blank=True)
    street_address_1 = models.CharField(max_length=255)
    street_address_2 = models.CharField(max_length=255, null=True, blank=True)
    city = models.CharField(max_length=100)
    state_province_region = models.CharField(max_length=100, null=True, blank=True)
    postal_code = models.CharField(max_length=20)
    country_code = models.CharField(max_length=2, default="NL")
    deleted_at = models.DateTimeField(
        null=True, blank=True, help_text="Soft delete timestamp."
    )

    class Meta:
        db_table = "user_addresses"
        verbose_name = "User Address"
        verbose_name_plural = "User Addresses"
        indexes = [
            models.Index(
                fields=["user", "address_type"], name="idx_user_addresses_user_type"
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "address_type"],
                condition=Q(deleted_at__isnull=True) & Q(address_type__in=["PRIMARY", "BILLING"]),
                name="uniq_user_active_primary_billing",
            )
        ]

    def __str__(self):
        return f"{self.user} Address"
