import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.common.models.common import TimestampedModel
from apps.accounts.managers.custom_managers import CustomUserManager


class User(TimestampedModel, AbstractBaseUser, PermissionsMixin):
    """
    Custom User model using UUID as primary key and email/phone-based authentication.

    This model disables Django's default password storage by overriding the password field
    with a property. All authentication is handled via separate models like AuthenticationMethod.

    Fields:
        user_id (UUID): Primary key for the user (auto-generated).
        primary_email (EmailField): Unique email used for login (USERNAME_FIELD).
        email_verified (Boolean): Status of primary email verification.
        primary_phone (CharField): Unique phone number for the user.
        phone_verified (Boolean): Status of primary phone verification.
        recovery_email (EmailField): Optional recovery email.
        recovery_email_verified (Boolean): Verification status for recovery email.
        recovery_phone (CharField): Optional recovery phone.
        recovery_phone_verified (Boolean): Verification status for recovery phone.
        is_staff (Boolean): Determines if user can access Django admin.
        is_active (Boolean): Whether the account is active.
        is_superuser (Boolean): Superuser flag.
        is_2fa_globally_enabled (Boolean): Global toggle for enabling two-factor auth.
        date_joined (DateTimeField): User's registration datetime.
        last_login (DateTimeField): Last login timestamp.
        password (property): Always returns None to avoid password usage on this model.

    Relationships:
        groups: Many-to-many relationship to Django's auth.Group model.
        user_permissions: Many-to-many relationship to Django's auth.Permission model.

    Meta:
        db_table: "users"

    USERNAME_FIELD:
        - primary_email is used as the unique identifier for authentication.

    Notes:
        - A custom user manager (CustomUserManager) must handle user creation.
        - Actual authentication (password) should be handled through linked models
          like `AuthenticationMethod`.
    """

    groups = models.ManyToManyField(
        "auth.Group",
        related_name="auth_user_set",
        blank=True,
        help_text="The groups this user belongs to.",
        related_query_name="auth_user",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        related_name="auth_user_permissions",
        blank=True,
        help_text="Specific permissions for this user.",
        related_query_name="auth_user_permission",
    )
    user_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    primary_email = models.EmailField(max_length=255, unique=True, null=False)
    email_verified = models.BooleanField(default=False)
    primary_phone = models.CharField(max_length=255, unique=True, null=True, blank=True)
    phone_verified = models.BooleanField(default=False)
    recovery_email = models.EmailField(max_length=255, null=True, blank=True)
    recovery_email_verified = models.BooleanField(default=False)
    recovery_phone = models.CharField(max_length=255, null=True, blank=True)
    recovery_phone_verified = models.BooleanField(default=False)
    verification_method = models.ForeignKey(
        'reference.VerificationMethodType', 
        to_field='code', 
        db_column='verification_method', 
        on_delete=models.PROTECT,
        null=True, 
        blank=True,
        help_text="Preferred verification method for phone verification (SMS/WhatsApp)"
    )
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    is_2fa_globally_enabled = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    # Override the password property to handle Django's authentication
    @property
    def password(self):
        return "!placeholder!"
    
    
    def check_password(self, raw_password):
        """
        Override check_password to use AuthenticationMethod
        """
        try:
            # Import here to avoid circular import
            from apps.accounts.models.auth_method import AuthenticationMethod
            auth_method = AuthenticationMethod.objects.get(
                user=self,
                auth_method__auth_type='PASSWORD',
                is_enabled=True
            )
            from django.contrib.auth.hashers import check_password
            return check_password(raw_password, auth_method.password_hash)
        except AuthenticationMethod.DoesNotExist:
            return False

    def set_password(self, raw_password):
        """
        Override set_password to use AuthenticationMethod
        """
        from django.contrib.auth.hashers import make_password
        from apps.accounts.models.auth_method import AuthenticationMethod
        from apps.reference.models import AuthType
        
        # Get or create password auth method type
        password_auth_type = AuthType.objects.get(auth_type='PASSWORD')
        
        # Get or create authentication method for this user
        auth_method, created = AuthenticationMethod.objects.get_or_create(
            user=self,
            auth_method=password_auth_type,
            defaults={
                'password_hash': make_password(raw_password),
                'is_enabled': True
            }
        )
        
        if not created:
            # Update existing password
            auth_method.password_hash = make_password(raw_password)
            auth_method.is_enabled = True
            auth_method.save()

    USERNAME_FIELD = "primary_email"
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.primary_email 