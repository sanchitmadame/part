import uuid

from django.contrib.auth.base_user import BaseUserManager
from django.utils import timezone


class CustomUserManager(BaseUserManager):
    """
    Custom manager for User model without username and password fields.

    This manager uses `primary_email` as the unique identifier for authentication.

    Methods:
        create_user(email, **extra_fields): Creates and saves a regular user.
        create_superuser(email, **extra_fields): Creates and saves a superuser.

    Notes:
        - Password field is intentionally omitted; authentication is handled separately.
        - Ensure email is always normalized and validated.
    """

    def create_user(self, primary_email, primary_phone=None, **extra_fields):
        if not primary_email:
            raise ValueError("The Primary Email must be set")

        if not primary_phone:
            raise ValueError("The Primary Phone must be set")

        email = self.normalize_email(primary_email)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("user_id", uuid.uuid4())
        user = self.model(
            primary_email=email, primary_phone=primary_phone, **extra_fields
        )
        user.save(using=self._db)
        return user

    def create_superuser(self, primary_email, primary_phone=None, **extra_fields):
        """
        Creates and returns a superuser.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            primary_email, primary_phone=primary_phone, **extra_fields
        )
