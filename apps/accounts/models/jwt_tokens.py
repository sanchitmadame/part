"""
Custom JWT token blacklist models that extend SimpleJWT's models with UUID user support.
This maintains framework compatibility while supporting the new accounts.User model.
"""
from django.conf import settings
from django.db import models
from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken, BlacklistedToken
)


class CustomOutstandingToken(OutstandingToken):
    """
    Custom OutstandingToken that supports UUID user IDs.
    Extends the framework's model to maintain compatibility.
    
    Key points:
    - Inherits all framework behavior including auto_now_add for created_at
    - Only overrides the user field to support UUID
    - Maintains framework's table name and structure
    """
    # Override only the user field to support UUID
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        db_index=True,
    )

    class Meta:
        # Use the same table name as the framework
        db_table = 'token_blacklist_outstandingtoken'
        ordering = ("user",)


class CustomBlacklistedToken(BlacklistedToken):
    """
    Custom BlacklistedToken that references CustomOutstandingToken.
    Extends the framework's model to maintain compatibility.
    """
    # Override to reference our custom OutstandingToken
    token = models.OneToOneField(
        CustomOutstandingToken,
        on_delete=models.CASCADE,
    )

    class Meta:
        # Use the same table name as the framework
        db_table = 'token_blacklist_blacklistedtoken' 