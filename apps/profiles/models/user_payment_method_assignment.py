import uuid
from django.db import models
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.profiles.models.user_payment_method import UserPaymentMethod
from apps.reference.models import PaymentContextType, PaymentMethodPurpose


class UserPaymentMethodAssignment(TimestampedModel):
    """
    Assigns payment methods to users in different contexts (persona, profile, business line).
    Uses PaymentContextType and PaymentMethodPurpose as ForeignKeys.
    """

    assignment_id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="payment_method_assignments"
    )
    payment_method = models.ForeignKey(
        UserPaymentMethod, on_delete=models.CASCADE, related_name="assignments"
    )
    context_type = models.ForeignKey(PaymentContextType, to_field='code', db_column='context_type', on_delete=models.PROTECT)
    context_value = models.CharField(max_length=100)
    purpose = models.ForeignKey(PaymentMethodPurpose, to_field='code', db_column='purpose', on_delete=models.PROTECT)
    is_default_in_context = models.BooleanField(default=False)

    class Meta:
        db_table = "user_payment_method_assignments"
        verbose_name = "User Payment Method Assignment"
        verbose_name_plural = "User Payment Method Assignments"
        unique_together = (
            "user",
            "context_type",
            "context_value",
            "purpose",
            "is_default_in_context",
        )

    def __str__(self):
        return f"{self.user} - {self.payment_method} ({self.context_type}:{self.context_value})"
