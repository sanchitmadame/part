import uuid
from django.db import models
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User

class UserProfileDetail(TimestampedModel):
    profile_detail_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile_detail',
        unique=True
    )
    first_name = models.CharField(max_length=100, null=True, blank=True)
    middle_name = models.CharField(max_length=100, null=True, blank=True)
    last_name = models.CharField(max_length=100, null=True, blank=True)
    display_name = models.CharField(max_length=100, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    profile_picture_url = models.CharField(max_length=512, null=True, blank=True)
    bio = models.TextField(null=True, blank=True)
    gender = models.ForeignKey(
        'reference.GenderType',
        to_field='code',
        db_column='gender',
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )
    preferred_language = models.CharField(max_length=255, default="en-US")
    preferred_timezone = models.CharField(max_length=255, default="UTC")
    preferred_currency = models.CharField(max_length=255, default="EUR")
    deleted_at = models.DateTimeField(null=True, blank=True, help_text="Soft delete timestamp.")

    phone_number_country_code = models.CharField(max_length=10, null=True, blank=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    i_agree_on_terms_and_conditions = models.BooleanField(default=False)

    class Meta:
        db_table = 'user_profile_details'
        indexes = [
            models.Index(fields=["user"], name="idx_userprofdet_user"),
        ]

    def __str__(self):
        return f"{self.user} Profile Detail" 