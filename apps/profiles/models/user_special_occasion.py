import uuid
from django.db import models
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import OccasionType, OccasionRelation


class UserSpecialOccasion(TimestampedModel):
    """
    Stores user-provided dates for special events like birthdays or anniversaries for themselves or specified relations.
    Uses OccasionType and OccasionRelation as ForeignKeys.
    """

    occasion_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="special_occasions"
    )
    occasion_type = models.ForeignKey(OccasionType, to_field='code', db_column='occasion_type', on_delete=models.PROTECT)
    relation = models.ForeignKey(OccasionRelation, to_field='code', db_column='relation', on_delete=models.PROTECT)
    related_person_name = models.CharField(
        max_length=200, null=True, blank=True
    )  # Encrypted in service/serializer
    occasion_date = models.DateField()  # Encrypted in service/serializer
    notes = models.TextField(null=True, blank=True)
    deleted_at = models.DateTimeField(
        null=True, blank=True, help_text="Soft delete timestamp."
    )

    class Meta:
        db_table = "user_special_occasions"
        verbose_name = "User Special Occasion"
        verbose_name_plural = "User Special Occasions"
        indexes = [
            models.Index(fields=["user"], name="idx_uspecocc_user"),
        ]

    def __str__(self):
        rel = f" ({self.relation})" if self.relation else ""
        return f"{self.user}{rel} - {self.occasion_type} on {self.occasion_date}"
