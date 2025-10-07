import uuid
from django.db import models
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models import AccountRole

class UserRole(TimestampedModel):
    """
    Links users to roles/authorization profiles with status, grant date, and optional metadata.
    """
    user_role_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    profile = models.ForeignKey(AccountRole, on_delete=models.CASCADE, related_name="user_roles")
    status = models.CharField(max_length=32, default="ACTIVE")
    granted_at = models.DateTimeField(auto_now_add=True)
    last_active = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, null=True, blank=True)

    class Meta:
        db_table = "user_roles"
        verbose_name = "User Role"
        verbose_name_plural = "User Roles"
        unique_together = ("user", "profile")

    def __str__(self):
        return f"{self.user} - {self.profile} ({self.status})" 