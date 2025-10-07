import uuid
from django.db import models
from apps.reference.models.persona import Persona
from apps.common.models.common import TimestampedModel

class AccountRole(TimestampedModel):
    account_role_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name="account_roles")
    display_name = models.CharField(max_length=100, null=False, blank=False)
    description = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "account_role"
        verbose_name = "Account Role"
        verbose_name_plural = "Account Roles"

    def __str__(self):
        return self.display_name 