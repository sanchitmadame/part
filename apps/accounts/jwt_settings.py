"""
Dynamic JWT Settings

This module provides dynamic JWT settings that can be updated from the database
without requiring a server restart. Now uses user-specific settings.
"""

from datetime import timedelta
from django.conf import settings
from django.core.cache import cache
from apps.accounts.services.user_security_policy_service import UserSecurityPolicyService, UserDynamicJWTSettings


class DynamicJWTSettings:
    """
    Dynamic JWT settings that read from user-specific database settings.
    
    This class provides methods to get JWT settings from the database
    with fallback to Django settings.
    """
    
    CACHE_KEY = 'jwt_settings'
    CACHE_TIMEOUT = 300  # 5 minutes
    
    @classmethod
    def get_access_token_lifetime(cls, user=None):
        """
        Get access token lifetime from database or fallback to settings.
        If user is provided, uses user-specific settings.
        """
        if user:
            return UserDynamicJWTSettings.get_access_token_lifetime(user)
        else:
            # Fallback to Django settings
            return getattr(settings, 'SIMPLE_JWT', {}).get('ACCESS_TOKEN_LIFETIME', timedelta(days=1))
    
    @classmethod
    def get_refresh_token_lifetime(cls, user=None):
        """
        Get refresh token lifetime from database or fallback to settings.
        If user is provided, uses user-specific settings.
        """
        if user:
            return UserDynamicJWTSettings.get_refresh_token_lifetime(user)
        else:
            # Fallback to Django settings
            return getattr(settings, 'SIMPLE_JWT', {}).get('REFRESH_TOKEN_LIFETIME', timedelta(days=1))
    
    @classmethod
    def get_all_jwt_settings(cls, user=None):
        """
        Get all JWT settings from database with fallback to Django settings.
        If user is provided, uses user-specific settings.
        """
        if user:
            return UserDynamicJWTSettings.get_all_jwt_settings(user)
        else:
            # Fallback to Django settings
            fallback_settings = {
                'ACCESS_TOKEN_LIFETIME': getattr(settings, 'SIMPLE_JWT', {}).get('ACCESS_TOKEN_LIFETIME', timedelta(days=1)),
                'REFRESH_TOKEN_LIFETIME': getattr(settings, 'SIMPLE_JWT', {}).get('REFRESH_TOKEN_LIFETIME', timedelta(days=1)),
            }
            return fallback_settings
    
    @classmethod
    def clear_jwt_cache(cls):
        """
        Clear JWT settings cache.
        """
        cache.delete(cls.CACHE_KEY)


def get_dynamic_jwt_settings(user=None):
    """
    Function to get dynamic JWT settings.
    This can be used in Django settings or other parts of the application.
    """
    return DynamicJWTSettings.get_all_jwt_settings(user)


# Create a custom JWT token class that uses dynamic settings
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.settings import api_settings
from django.utils import timezone


class DynamicRefreshToken(RefreshToken):
    """
    Custom RefreshToken that uses user-specific dynamic lifetime settings.
    """
    
    @classmethod
    def for_user(cls, user):
        """
        Create a refresh token for a user with dynamic lifetime.
        """
        token = cls()
        token['user_id'] = str(user.user_id)
        token['primary_email'] = user.primary_email
        
        # Set dynamic lifetime using timestamp
        lifetime = DynamicJWTSettings.get_refresh_token_lifetime(user)
        exp_timestamp = int((timezone.now() + lifetime).timestamp())
        token["exp"] = exp_timestamp
        
        return token


class DynamicAccessToken(AccessToken):
    """
    Custom AccessToken that uses user-specific dynamic lifetime settings.
    """
    
    @classmethod
    def for_user(cls, user):
        """
        Create an access token for a user with dynamic lifetime.
        """
        token = cls()
        token['user_id'] = str(user.user_id)
        token['primary_email'] = user.primary_email
        
        # Set dynamic lifetime using timestamp
        lifetime = DynamicJWTSettings.get_access_token_lifetime(user)
        exp_timestamp = int((timezone.now() + lifetime).timestamp())
        token["exp"] = exp_timestamp
        
        return token
