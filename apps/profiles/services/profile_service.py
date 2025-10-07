"""
Profile services for user profile management.
"""

import logging
from datetime import date
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.common.crypto.fernet import ManageFernet
from apps.profiles.models.user_profile_detail import UserProfileDetail

logger = logging.getLogger(__name__)

# PII fields in the UserProfileDetail model that need encryption/decryption
PII_FIELDS = [
    'first_name', 
    'middle_name', 
    'last_name',
    'display_name',
    'bio',
    'preferred_language',
    'preferred_timezone', 
    'preferred_currency',
]


def encrypt_pii_field(plaintext: str) -> str:
    """
    Encrypts the given plaintext string using Fernet symmetric encryption.
    Returns a base64-encoded string.
    """
    if not plaintext:
        return plaintext
    fernet = ManageFernet()
    return fernet.encrypt(plaintext)


def decrypt_pii_field(token: str) -> str:
    """
    Decrypts a base64-encoded Fernet string back into the original plaintext.
    """
    if not token:
        return token
    fernet = ManageFernet()
    # ManageFernet.decrypt returns a list; for single-field, return the first element
    result = fernet.decrypt(token)
    return result[0] if result else ""


def encrypt_profile_data(data: dict) -> dict:
    """
    Encrypts PII fields in the provided data dictionary.
    """
    if not data:
        return data
        
    encrypted_data = data.copy()
    for field in PII_FIELDS:
        if field in encrypted_data and encrypted_data[field]:
            encrypted_data[field] = encrypt_pii_field(encrypted_data[field])
    
    return encrypted_data


def decrypt_profile_data(profile_data: dict) -> dict:
    """
    Decrypts PII fields in the provided profile data dictionary.
    """
    if not profile_data:
        return profile_data
        
    decrypted_data = profile_data.copy()
    for field in PII_FIELDS:
        if field in decrypted_data and decrypted_data[field]:
            decrypted_data[field] = decrypt_pii_field(decrypted_data[field])
    
    return decrypted_data


def get_user_profile(user):
    """
    Retrieve the UserProfileDetail for `user`. If none exists, auto-create with defaults.
    Returns (profile, created).
    """
    # If it's a legacy user, get the related new user
    new_user = getattr(user, 'account_user', user)

    defaults = {
        "first_name": None,
        "last_name": None,
        "date_of_birth": None,
        "preferred_language": "en-US",
        "preferred_timezone": "UTC",
        "preferred_currency": "EUR",
    }
    
    try:
        profile, created = UserProfileDetail.objects.get_or_create(
            user=new_user, defaults=defaults
        )
        return profile, created
    except Exception as e:
        logger.error(f"Error retrieving user profile: {e}")
        return None, False


def update_user_profile(profile, data):
    """
    Update a user's profile with the provided data.
    Ensures PII fields are properly handled.
    """
    if not profile:
        raise ValueError("Profile cannot be None")
        
    # Update the profile with the provided data
    for field, value in data.items():
        setattr(profile, field, value)
    
    # Validate the date of birth
    if data.get('date_of_birth') and isinstance(data['date_of_birth'], date) and data['date_of_birth'] > date.today():
        raise ValidationError({"date_of_birth": "Date of birth cannot be in the future."})
    
    profile.save()
    return profile


def delete_user_profile(profile_id, hard_delete=False):
    """
    Soft-delete or hard-delete a user profile.
    
    Args:
        profile_id: UUID of the profile to delete
        hard_delete: If True, permanently delete the record; if False (default), soft delete
        
    Returns:
        True if deletion was successful, False otherwise
    """
    try:
        profile = UserProfileDetail.objects.get(profile_detail_id=profile_id)
        
        if hard_delete:
            profile.delete()
        else:
            profile.deleted_at = timezone.now()
            profile.save()
            
        return True
    except UserProfileDetail.DoesNotExist:
        logger.warning(f"Attempted to delete non-existent profile with ID: {profile_id}")
        return False
    except Exception as e:
        logger.error(f"Error deleting profile {profile_id}: {e}")
        return False
        

def validate_profile_data(data):
    """
    Validates profile data before saving.
    
    Args:
        data: Dict containing profile data
        
    Returns:
        Validated data or raises ValidationError
    """
    errors = {}
    
    # Validate date_of_birth
    if 'date_of_birth' in data and data['date_of_birth']:
        if isinstance(data['date_of_birth'], date) and data['date_of_birth'] > date.today():
            errors['date_of_birth'] = "Date of birth cannot be in the future."
    
    # Add additional validation for other fields as needed
    
    if errors:
        raise ValidationError(errors)
    
    return data 