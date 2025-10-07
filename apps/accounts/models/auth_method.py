import uuid

from django.db import models

from apps.common.models.common import TimestampedModel
from apps.reference.models import AuthType


class AuthenticationMethod(TimestampedModel):
    """
    Stores authentication methods associated with a user. Supports multiple methods such as
    password, Google, Facebook, etc.

    Fields:
        auth_method_id (UUID): Primary key, auto-generated UUID for each authentication method.
        user (ForeignKey): Reference to the associated user.
        auth_method (ForeignKey): Reference to the authentication type (e.g., Password, Google).
        password_hash (CharField): Hashed password for password-based authentication (nullable).
        provide_user_id (CharField): Provider-specific user ID (e.g., Google UID).
        provide_email (CharField): Email received from the provider.
        is_enabled (BooleanField): Flag indicating if this method is currently active.
        last_used_at (DateTimeField): Timestamp of the last time this method was used.

    Meta:
        db_table: Custom database table name as 'authentication_method'.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, null=False, blank=False)
    auth_method = models.ForeignKey(AuthType, on_delete=models.CASCADE, null=False, blank=False)
    password_hash = models.CharField(max_length=255, null=True, blank=True)
    provide_user_id = models.CharField(max_length=255, null=True, blank=True)
    provide_email = models.CharField(max_length=255, null=True, blank=True)
    is_enabled = models.BooleanField(default=False)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "authentication_method"

    def __str__(self):
        return str(self.id)




class UserPasswordHistory(TimestampedModel):
    password_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="password_history"
    )
    password = models.CharField(max_length=255)

    class Meta:
        db_table = "Password_History"

    def __str__(self):
        return self.password_id
