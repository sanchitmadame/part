import uuid
from django.db import models
from apps.accounts.models import User
from apps.reference.models import AccountRole, Persona
from apps.common.models.common import TimestampedModel

class ActiveProfile(TimestampedModel):
    last_profile_id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    profile = models.ManyToManyField(AccountRole, blank=True)
    persona = models.ManyToManyField(Persona, blank=True)
    is_active = models.BooleanField(default=False, null=False, blank=False)

    class Meta:
        db_table = "active_profiles"

    def __str__(self):
        return str(self.last_profile_id) 