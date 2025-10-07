"""
Service functions for family member management with validation and business logic.
"""

import logging
from typing import List, Dict, Optional, Tuple
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.utils import timezone
from django.db import transaction

from apps.profiles.models.family_member import UserFamilyMember
from apps.accounts.models import User
from apps.reference.models.enums import RelationshipType
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger

# Initialize custom response and logger
custom_response = CustomResponse()
custom_logger = CustomLogger()


def validate_family_member_data(data: Dict) -> Dict:
    """
    Validate family member data with comprehensive checks.
    
    Args:
        data: Dictionary containing family member data
        
    Returns:
        Validated data dictionary
        
    Raises:
        ValidationError: If data is invalid
    """
    errors = {}
    
    # Validate relationship_type
    relationship_type = data.get("relationship_type")
    if not relationship_type:
        errors["relationship_type"] = "Relationship type is required."
    else:
        try:
            RelationshipType.objects.get(code=relationship_type)
        except RelationshipType.DoesNotExist:
            errors["relationship_type"] = f"Invalid relationship type: {relationship_type}"
    
    # Validate permissions
    permissions = data.get("permissions", [])
    if not isinstance(permissions, list):
        errors["permissions"] = "Permissions must be a list."
    else:
        # Validate each permission is a string
        for permission in permissions:
            if not isinstance(permission, str):
                errors["permissions"] = "All permissions must be strings."
                break
    
    # Validate context consistency
    context_type = data.get("context_entity_type")
    context_id = data.get("context_entity_id")
    if bool(context_type) != bool(context_id):
        errors["context_entity_type"] = "Both context_entity_type and context_entity_id must be provided together."
        errors["context_entity_id"] = "Both context_entity_type and context_entity_id must be provided together."
    
    # Validate expires_at if provided
    expires_at = data.get("expires_at")
    if expires_at and expires_at <= timezone.now():
        errors["expires_at"] = "Expiry date must be in the future."
    
    if errors:
        raise ValidationError(errors)
    
    return data


def get_user_family_members(user: User, status_filter: Optional[str] = None) -> List[UserFamilyMember]:
    """
    Get all family members for a user, optionally filtered by status.
    
    Args:
        user: The user whose family members to retrieve
        status_filter: Optional status filter (e.g., 'ACTIVE', 'PENDING_INVITE')
        
    Returns:
        List of UserFamilyMember objects
    """
    queryset = UserFamilyMember.objects.filter(
        user=user,
        deleted_at__isnull=True
    )
    
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    
    return queryset.order_by('-created_at')


def get_user_family_member(family_member_id: str, user: User) -> UserFamilyMember:
    """
    Get a specific family member relationship, ensuring ownership.
    
    Args:
        family_member_id: UUID of the family member relationship
        user: The user who should own this relationship
        
    Returns:
        UserFamilyMember object
        
    Raises:
        UserFamilyMember.DoesNotExist: If not found or doesn't belong to user
    """
    return UserFamilyMember.objects.get(
        family_member_id=family_member_id,
        user=user,
        deleted_at__isnull=True
    )


def get_family_member_invitations(user: User) -> List[UserFamilyMember]:
    """
    Get all pending invitations where the user is the family member (receiving invitations).
    
    Args:
        user: The user receiving invitations
        
    Returns:
        List of pending UserFamilyMember invitations
    """
    return UserFamilyMember.objects.filter(
        family_member_user=user,
        status='PENDING_INVITE',
        deleted_at__isnull=True
    ).order_by('-invited_at')


def create_family_member_invitation(
    user: User,
    family_member_email: str,
    relationship_type: str,
    permissions: List[str] = None,
    context_entity_type: Optional[str] = None,
    context_entity_id: Optional[str] = None,
    expires_at: Optional[timezone.datetime] = None
) -> Tuple[UserFamilyMember, bool]:
    """
    Create a family member invitation by email.
    
    Args:
        user: The user sending the invitation
        family_member_email: Email of the user to invite
        relationship_type: Type of relationship
        permissions: List of permissions to grant
        context_entity_type: Optional context type for scoped permissions
        context_entity_id: Optional context ID for scoped permissions
        expires_at: Optional expiry date for temporary access
        
    Returns:
        Tuple of (UserFamilyMember object, created boolean)
        
    Raises:
        ValidationError: If data is invalid
        User.DoesNotExist: If family member email not found
    """
    # Find the family member user by email
    try:
        family_member_user = User.objects.get(primary_email=family_member_email)
    except User.DoesNotExist:
        raise ValidationError({"family_member_email": f"User with email {family_member_email} not found."})
    
    # Validate user cannot invite themselves
    if user == family_member_user:
        raise ValidationError({"family_member_email": "You cannot invite yourself as a family member."})
    
    # Prepare data for validation
    data = {
        "relationship_type": relationship_type,
        "permissions": permissions or [],
        "context_entity_type": context_entity_type,
        "context_entity_id": context_entity_id,
        "expires_at": expires_at,
    }
    
    # Validate the data
    validate_family_member_data(data)
    
    # Check if relationship already exists
    existing_relationship = UserFamilyMember.objects.filter(
        user=user,
        family_member_user=family_member_user,
        context_entity_type=context_entity_type,
        context_entity_id=context_entity_id,
        deleted_at__isnull=True
    ).first()
    
    if existing_relationship:
        if existing_relationship.status == 'PENDING_INVITE':
            raise ValidationError({"family_member_email": "An invitation is already pending for this user."})
        elif existing_relationship.status == 'ACTIVE':
            raise ValidationError({"family_member_email": "This user is already a family member."})
        elif existing_relationship.status in ['DECLINED', 'REVOKED']:
            # Reactivate the relationship
            existing_relationship.status = 'PENDING_INVITE'
            existing_relationship.relationship_type_id = relationship_type
            existing_relationship.permissions = permissions or []
            existing_relationship.expires_at = expires_at
            existing_relationship.save()
            return existing_relationship, False
    
    # Create new relationship
    with transaction.atomic():
        family_member = UserFamilyMember.objects.create(
            user=user,
            family_member_user=family_member_user,
            relationship_type_id=relationship_type,
            permissions=permissions or [],
            context_entity_type=context_entity_type,
            context_entity_id=context_entity_id,
            expires_at=expires_at,
            status='PENDING_INVITE'
        )
    
    return family_member, True


def accept_family_member_invitation(family_member_id: str, user: User) -> UserFamilyMember:
    """
    Accept a family member invitation.
    
    Args:
        family_member_id: UUID of the family member relationship
        user: The user accepting the invitation
        
    Returns:
        Updated UserFamilyMember object
        
    Raises:
        UserFamilyMember.DoesNotExist: If invitation not found
        ValidationError: If invitation cannot be accepted
    """
    try:
        family_member = UserFamilyMember.objects.get(
            family_member_id=family_member_id,
            family_member_user=user,
            status='PENDING_INVITE',
            deleted_at__isnull=True
        )
    except UserFamilyMember.DoesNotExist:
        raise ValidationError({"family_member_id": "Invitation not found or already processed."})
    
    # Check if invitation has expired
    if family_member.expires_at and family_member.expires_at < timezone.now():
        family_member.status = 'EXPIRED'
        family_member.save()
        raise ValidationError({"family_member_id": "This invitation has expired."})
    
    # Accept the invitation
    family_member.accept_invitation()
    
    return family_member


def decline_family_member_invitation(family_member_id: str, user: User) -> UserFamilyMember:
    """
    Decline a family member invitation.
    
    Args:
        family_member_id: UUID of the family member relationship
        user: The user declining the invitation
        
    Returns:
        Updated UserFamilyMember object
        
    Raises:
        UserFamilyMember.DoesNotExist: If invitation not found
        ValidationError: If invitation cannot be declined
    """
    try:
        family_member = UserFamilyMember.objects.get(
            family_member_id=family_member_id,
            family_member_user=user,
            status='PENDING_INVITE',
            deleted_at__isnull=True
        )
    except UserFamilyMember.DoesNotExist:
        raise ValidationError({"family_member_id": "Invitation not found or already processed."})
    
    # Decline the invitation
    family_member.decline_invitation()
    
    return family_member


def update_family_member(family_member_id: str, user: User, data: Dict) -> UserFamilyMember:
    """
    Update a family member relationship.
    
    Args:
        family_member_id: UUID of the family member relationship
        user: The user who owns this relationship
        data: Dictionary containing update data
        
    Returns:
        Updated UserFamilyMember object
        
    Raises:
        UserFamilyMember.DoesNotExist: If relationship not found
        ValidationError: If data is invalid
    """
    family_member = get_user_family_member(family_member_id, user)
    
    # Validate only the fields being updated
    errors = {}
    
    # Validate relationship_type if provided
    if 'relationship_type' in data:
        relationship_type = data['relationship_type']
        if not relationship_type:
            errors["relationship_type"] = "Relationship type is required."
        else:
            try:
                RelationshipType.objects.get(code=relationship_type)
            except RelationshipType.DoesNotExist:
                errors["relationship_type"] = f"Invalid relationship type: {relationship_type}"
    
    # Validate permissions if provided
    if 'permissions' in data:
        permissions = data['permissions']
        if not isinstance(permissions, list):
            errors["permissions"] = "Permissions must be a list."
        else:
            # Validate each permission is a string
            for permission in permissions:
                if not isinstance(permission, str):
                    errors["permissions"] = "All permissions must be strings."
                    break
    
    # Validate context consistency if either field is provided
    context_type = data.get('context_entity_type')
    context_id = data.get('context_entity_id')
    if context_type is not None or context_id is not None:
        if bool(context_type) != bool(context_id):
            errors["context_entity_type"] = "Both context_entity_type and context_entity_id must be provided together."
            errors["context_entity_id"] = "Both context_entity_type and context_entity_id must be provided together."
    
    # Validate expires_at if provided
    if 'expires_at' in data:
        expires_at = data['expires_at']
        if expires_at and expires_at <= timezone.now():
            errors["expires_at"] = "Expiry date must be in the future."
    
    if errors:
        raise ValidationError(errors)
    
    # Update fields
    if 'relationship_type' in data:
        family_member.relationship_type_id = data['relationship_type']
    if 'permissions' in data:
        family_member.permissions = data['permissions']
    if 'context_entity_type' in data:
        family_member.context_entity_type = data['context_entity_type']
    if 'context_entity_id' in data:
        family_member.context_entity_id = data['context_entity_id']
    if 'expires_at' in data:
        family_member.expires_at = data['expires_at']
    
    family_member.save()
    
    return family_member


def remove_family_member(family_member_id: str, user: User) -> bool:
    """
    Remove a family member relationship (soft delete).
    
    Args:
        family_member_id: UUID of the family member relationship
        user: The user who owns this relationship
        
    Returns:
        True if successfully removed
        
    Raises:
        UserFamilyMember.DoesNotExist: If relationship not found
    """
    family_member = get_user_family_member(family_member_id, user)
    
    # Soft delete
    family_member.deleted_at = timezone.now()
    family_member.save()
    
    return True


def revoke_family_member_access(family_member_id: str, user: User) -> UserFamilyMember:
    """
    Revoke access for an active family member.
    
    Args:
        family_member_id: UUID of the family member relationship
        user: The user who owns this relationship
        
    Returns:
        Updated UserFamilyMember object
        
    Raises:
        UserFamilyMember.DoesNotExist: If relationship not found
        ValidationError: If relationship is not active
    """
    family_member = get_user_family_member(family_member_id, user)
    
    if family_member.status != 'ACTIVE':
        raise ValidationError({"family_member_id": "Can only revoke access for active family members."})
    
    family_member.revoke_access()
    
    return family_member


def check_family_member_permission(
    user: User,
    family_member_user: User,
    permission_key: str,
    context_entity_type: Optional[str] = None,
    context_entity_id: Optional[str] = None
) -> bool:
    """
    Check if a family member has a specific permission.
    
    Args:
        user: The primary user (granting permissions)
        family_member_user: The family member user (receiving permissions)
        permission_key: The permission to check
        context_entity_type: Optional context type for scoped permissions
        context_entity_id: Optional context ID for scoped permissions
        
    Returns:
        True if the family member has the permission
    """
    try:
        family_member = UserFamilyMember.objects.get(
            user=user,
            family_member_user=family_member_user,
            status='ACTIVE',
            deleted_at__isnull=True,
            context_entity_type=context_entity_type,
            context_entity_id=context_entity_id
        )
        
        # Check if relationship has expired
        if family_member.is_expired:
            return False
        
        return family_member.has_permission(permission_key)
        
    except UserFamilyMember.DoesNotExist:
        return False


def get_available_relationship_types() -> List[Dict]:
    """
    Get all available relationship types for family member invitations.
    
    Returns:
        List of relationship type dictionaries
    """
    return list(RelationshipType.objects.values('code', 'label').order_by('label'))


def get_family_member_permissions() -> List[str]:
    """
    Get all available permission keys for family members.
    
    Returns:
        List of permission keys
    """
    return [
        'CAN_BOOK_STAYS',
        'CAN_VIEW_CALENDAR',
        'CAN_VIEW_PROPERTIES',
        'CAN_VIEW_BOOKINGS',
        'CAN_VIEW_PAYMENTS',
        'CAN_VIEW_DOCUMENTS',
        'CAN_EDIT_PROFILE',
        'CAN_MANAGE_SETTINGS',
    ] 