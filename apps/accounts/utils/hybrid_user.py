"""
User utility functions for accounts.User model.
This file replaces the previous hybrid user utilities.
"""
from typing import Union
from django.core.exceptions import ObjectDoesNotExist

from apps.accounts.models import User


def get_user_by_email(email: str) -> User:
    """
    Get user by email address.
    
    Args:
        email: Email address to lookup
        
    Returns:
        User instance
        
    Raises:
        ObjectDoesNotExist: If no user found with the email
    """
    try:
        return User.objects.get(primary_email=email)
    except User.DoesNotExist:
        raise ObjectDoesNotExist(f"No user found with email: {email}")


def get_user_by_id(user_id: Union[str, int]) -> User:
    """
    Get user by user ID (UUID).
    
    Args:
        user_id: User ID (UUID string)
        
    Returns:
        User instance
        
    Raises:
        ObjectDoesNotExist: If no user found with the ID
    """
    try:
        return User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        raise ObjectDoesNotExist(f"No user found with ID: {user_id}")


def get_user_by_email_or_id(identifier: Union[str, int]) -> User:
    """
    Universal user lookup that tries both email and ID lookup methods.
    
    Args:
        identifier: Email address or user ID
        
    Returns:
        User instance
        
    Raises:
        ObjectDoesNotExist: If no user found with the identifier
    """
    # First try as email (if it contains @)
    if isinstance(identifier, str) and '@' in identifier:
        try:
            return get_user_by_email(identifier)
        except ObjectDoesNotExist:
            pass
    
    # Then try as ID
    try:
        return get_user_by_id(identifier)
    except ObjectDoesNotExist:
        pass
    
    raise ObjectDoesNotExist(f"No user found with identifier: {identifier}")


def get_user_email(user: User) -> str:
    """
    Get the email address from user instance.
    
    Args:
        user: User instance
        
    Returns:
        Email address string
    """
    return user.primary_email


def get_user_id(user: User) -> str:
    """
    Get the user ID from user instance.
    
    Args:
        user: User instance
        
    Returns:
        User ID as string
    """
    return str(user.user_id) 