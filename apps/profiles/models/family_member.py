import uuid
from django.db import models
from django.core.exceptions import ValidationError
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.reference.models.enums import RelationshipType
from django.utils import timezone


class UserFamilyMember(TimestampedModel):
    """
    Manages family member relationships between users, allowing granular access control
    and scoped permissions. Follows the Auth Service user_relationships table design.
    
    This model enables users to grant specific permissions to family members or guests
    within defined contexts (e.g., properties, bookings).
    """
    family_member_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Primary user (the one granting access)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='family_members',
        help_text="The user granting access to family members"
    )
    
    # Family member user (the one receiving access)
    family_member_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='family_of',
        help_text="The user receiving access from the primary user"
    )
    
    # Relationship type from Auth Service enum
    relationship_type = models.ForeignKey(
        RelationshipType,
        on_delete=models.PROTECT,
        to_field='code',
        help_text="Type of relationship (e.g., FAMILY_MEMBER, SPOUSE_PARTNER, GUEST)"
    )
    
    # Status from Auth Service enum (PENDING_INVITE, ACTIVE, REVOKED, DECLINED, EXPIRED)
    status = models.CharField(
        max_length=50,
        choices=[
            ('PENDING_INVITE', 'Pending Invite'),
            ('ACTIVE', 'Active'),
            ('REVOKED', 'Revoked'),
            ('DECLINED', 'Declined'),
            ('EXPIRED', 'Expired'),
        ],
        default='PENDING_INVITE',
        help_text="Current status of the family member relationship"
    )
    
    # Granular permissions granted to family member
    permissions = models.JSONField(
        default=list,
        help_text="List of permission keys, e.g., ['CAN_BOOK_STAYS', 'CAN_VIEW_CALENDAR']"
    )
    
    # Optional context for scoped permissions
    context_entity_type = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Optional: The type of entity to which these permissions apply (e.g., 'PropertyShare')"
    )
    
    context_entity_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Optional: The specific ID of the entity to which these permissions apply"
    )
    
    # Timestamps
    invited_at = models.DateTimeField(auto_now_add=True, help_text="When the invitation was sent")
    accepted_at = models.DateTimeField(null=True, blank=True, help_text="When the invitation was accepted")
    expires_at = models.DateTimeField(
        null=True, 
        blank=True, 
        help_text="Optional expiry date for temporary guest access"
    )
    
    # Soft delete
    deleted_at = models.DateTimeField(null=True, blank=True, help_text="Soft delete timestamp")

    class Meta:
        db_table = 'user_family_members'
        verbose_name = 'User Family Member'
        verbose_name_plural = 'User Family Members'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['family_member_user']),
            models.Index(fields=['status']),
            models.Index(fields=['relationship_type']),
            models.Index(fields=['deleted_at']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['family_member_user', 'status']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'family_member_user', 'context_entity_type', 'context_entity_id'],
                condition=models.Q(deleted_at__isnull=True),
                name='unique_user_family_member_context'
            ),
            models.CheckConstraint(
                check=~models.Q(user=models.F('family_member_user')),
                name='check_user_family_member_not_self'
            ),
        ]

    def __str__(self):
        return f"{self.user} -> {self.family_member_user} ({self.relationship_type})"

    def clean(self):
        """Custom validation for the model."""
        super().clean()
        
        # Ensure user cannot add themselves as family member
        if self.user == self.family_member_user:
            raise ValidationError("A user cannot add themselves as a family member.")
        
        # Validate permissions format
        if not isinstance(self.permissions, list):
            raise ValidationError("Permissions must be a list.")
        
        # Validate context consistency
        if bool(self.context_entity_type) != bool(self.context_entity_id):
            raise ValidationError("Both context_entity_type and context_entity_id must be provided together.")

    def save(self, *args, **kwargs):
        """Override save to ensure validation and set accepted_at timestamp."""
        self.clean()
        
        # Set accepted_at when status changes to ACTIVE
        if self.status == 'ACTIVE' and not self.accepted_at:
            self.accepted_at = self.updated_at or timezone.now()
        
        super().save(*args, **kwargs)

    @property
    def is_active(self):
        """Check if the family member relationship is active."""
        return self.status == 'ACTIVE' and not self.deleted_at

    @property
    def is_expired(self):
        """Check if the family member relationship has expired."""
        return self.expires_at and self.expires_at < timezone.now()

    def has_permission(self, permission_key):
        """Check if the family member has a specific permission."""
        return permission_key in self.permissions

    def add_permission(self, permission_key):
        """Add a permission to the family member."""
        if permission_key not in self.permissions:
            self.permissions.append(permission_key)
            self.save(update_fields=['permissions', 'updated_at'])

    def remove_permission(self, permission_key):
        """Remove a permission from the family member."""
        if permission_key in self.permissions:
            self.permissions.remove(permission_key)
            self.save(update_fields=['permissions', 'updated_at'])

    def accept_invitation(self):
        """Accept the family member invitation."""
        if self.status == 'PENDING_INVITE':
            self.status = 'ACTIVE'
            self.accepted_at = timezone.now()
            self.save(update_fields=['status', 'accepted_at', 'updated_at'])

    def decline_invitation(self):
        """Decline the family member invitation."""
        if self.status == 'PENDING_INVITE':
            self.status = 'DECLINED'
            self.save(update_fields=['status', 'updated_at'])

    def revoke_access(self):
        """Revoke access for the family member."""
        if self.status == 'ACTIVE':
            self.status = 'REVOKED'
            self.save(update_fields=['status', 'updated_at']) 