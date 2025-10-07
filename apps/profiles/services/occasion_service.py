"""
Service functions for managing user special occasions.
"""

import logging
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.profiles.models.user_special_occasion import UserSpecialOccasion

logger = logging.getLogger(__name__)

def get_legacy_user(user):
    """
    This function is deprecated. We're focusing only on the new User model.
    """
    return None

def validate_occasion_data(data, user_id=None):
    """
    Validate occasion data.
    
    Args:
        data: Dict containing occasion data
        user_id: Optional user ID to check for duplicates
        
    Returns:
        Validated data or raises ValidationError
    """
    errors = {}
    
    # Check if name is provided
    name = data.get('name')
    if name and user_id:
        # Check for duplicate names for the same user
        if UserSpecialOccasion.objects.filter(user_id=user_id, name=name).exists():
            errors['name'] = f"Occasion '{name}' already exists."

    # Validate occasion date if provided
    occasion_date = data.get('occasion_date')
    if occasion_date:

        pass
    
    if errors:
        raise ValidationError(errors)
    
    return data

def get_user_occasions(user):
    """
    Get all occasions for a user.
    
    Args:
        user: The user object (accounts.User)
        
    Returns:
        QuerySet of user's special occasions
    """
    return UserSpecialOccasion.objects.filter(
        user=user, deleted_at__isnull=True
    )

def get_user_occasion(occasion_id, user):
    """
    Get a specific occasion for a user.
    
    Args:
        occasion_id: UUID of the occasion
        user: The user object (accounts.User)
        
    Returns:
        The occasion object or raises UserSpecialOccasion.DoesNotExist
    """
    return UserSpecialOccasion.objects.get(
        occasion_id=occasion_id, 
        user=user, 
        deleted_at__isnull=True
    )

def create_user_occasion(data, user):
    """
    Create a new special occasion for a user.
    
    Args:
        data: Validated data for the occasion
        user: The user object (accounts.User)
        
    Returns:
        The created occasion object
    """
    # Create the occasion using the User model
    occasion = UserSpecialOccasion.objects.create(user=user, **data)
    return occasion

def update_user_occasion(occasion, data):
    """
    Update a user's special occasion.
    
    Args:
        occasion: The occasion object to update
        data: Validated data for the update
        
    Returns:
        The updated occasion object
    """
    for field, value in data.items():
        setattr(occasion, field, value)
    
    occasion.save()
    return occasion

def delete_user_occasion(occasion_id, user, hard_delete=False):
    """
    Delete a user's special occasion.
    
    Args:
        occasion_id: UUID of the occasion to delete
        user: The user object (accounts.User)
        hard_delete: If True, permanently delete; if False, soft delete (default)
        
    Returns:
        True if deletion successful, False otherwise
    """
    try:
        occasion = get_user_occasion(occasion_id, user)
        
        if hard_delete:
            occasion.delete()
        else:
            occasion.deleted_at = timezone.now()
            occasion.save()
        
        return True
    except UserSpecialOccasion.DoesNotExist:
        logger.warning(f"Attempted to delete non-existent occasion with ID: {occasion_id}")
        return False
    except Exception as e:
        logger.error(f"Error deleting occasion {occasion_id}: {e}")
        return False 