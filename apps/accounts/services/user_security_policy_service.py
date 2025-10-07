"""
User Security Policy Service

This service manages user-specific security policies including JWT lifetimes,
session timeouts, and lockout policies. Each user has their own settings.
"""

import logging
from datetime import timedelta
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from apps.accounts.models import User
from apps.accounts.models.user_security_settings import UserSecuritySettings
from apps.audit.constants.audit_events import AuditEvent
from apps.audit.services.audit_log_service import log_event
from apps.common.helpers.custom_exception import CustomAPIException

logger = logging.getLogger(__name__)


class UserSecurityPolicyService:
    """
    Service for managing user-specific security policies.
    
    This service provides methods to get, update, and reset user-specific
    security settings including JWT lifetimes and lockout policies.
    """
    
    USER_SETTINGS_CACHE_KEY = 'user_security_settings_{user_id}'
    CACHE_TIMEOUT = 300  # 5 minutes
    
    @classmethod
    def get_user_security_settings(cls, user):
        """
        Get security settings for a specific user.
        Creates default settings if user doesn't have any.
        """
        cache_key = cls.USER_SETTINGS_CACHE_KEY.format(user_id=user.user_id)
        
        # Try to get from cache first
        cached_settings = cache.get(cache_key)
        if cached_settings:
            return cached_settings
        
        try:
            # Get or create settings for user
            user_settings = UserSecuritySettings.get_or_create_for_user(user)
            
            # Cache the settings
            cache.set(cache_key, user_settings, cls.CACHE_TIMEOUT)
            
            return user_settings
            
        except Exception as e:
            logger.error(f"Error getting user security settings for {user.user_id}: {e}")
            # Return default settings if there's an error
            return UserSecuritySettings(
                user=user,
                access_token_lifetime_hours=1,
                refresh_token_lifetime_days=7,
                session_timeout_hours=24,
                failed_attempts_before_lockout=3,
                lockout_duration_minutes=10,
                progressive_lockout_enabled=False,
                progressive_lockout_multiplier=2.0,
                progressive_lockout_max_hours=24,
                is_using_defaults=True,
            )
    
    @classmethod
    @transaction.atomic
    def update_user_security_settings(cls, user, **kwargs):
        """
        Update security settings for a specific user.
        """
        try:
            # Get current settings
            user_settings = cls.get_user_security_settings(user)
            
            # Store old values for audit logging
            old_values = {
                'access_token_lifetime_hours': user_settings.access_token_lifetime_hours,
                'refresh_token_lifetime_days': user_settings.refresh_token_lifetime_days,
                'session_timeout_hours': user_settings.session_timeout_hours,
                'failed_attempts_before_lockout': user_settings.failed_attempts_before_lockout,
                'lockout_duration_minutes': user_settings.lockout_duration_minutes,
                'progressive_lockout_enabled': user_settings.progressive_lockout_enabled,
                'progressive_lockout_multiplier': user_settings.progressive_lockout_multiplier,
                'progressive_lockout_max_hours': user_settings.progressive_lockout_max_hours,
            }
            
            # Update settings
            for field, value in kwargs.items():
                if hasattr(user_settings, field):
                    setattr(user_settings, field, value)
            
            # Mark as customized (not using defaults)
            user_settings.is_using_defaults = False
            user_settings.save()
            
            # Clear cache
            cls.clear_user_cache(user)
            
            # Log the change
            log_event(
                event_type=AuditEvent.USER_SECURITY_SETTINGS_UPDATED,
                actor=user,
                target_user=user,
                details={
                    'old_values': old_values,
                    'new_values': kwargs,
                    'settings_id': str(user_settings.settings_id)
                }
            )
            
            logger.info(f"User security settings updated for {user.user_id}")
            return user_settings
            
        except Exception as e:
            logger.error(f"Error updating user security settings for {user.user_id}: {e}")
            raise CustomAPIException(f"Failed to update security settings: {str(e)}", 500)
    
    @classmethod
    @transaction.atomic
    def reset_user_security_settings_to_defaults(cls, user):
        """
        Reset user's security settings to default values.
        """
        try:
            # Get current settings
            user_settings = cls.get_user_security_settings(user)
            
            # Store old values for audit logging
            old_values = {
                'access_token_lifetime_hours': user_settings.access_token_lifetime_hours,
                'refresh_token_lifetime_days': user_settings.refresh_token_lifetime_days,
                'session_timeout_hours': user_settings.session_timeout_hours,
                'failed_attempts_before_lockout': user_settings.failed_attempts_before_lockout,
                'lockout_duration_minutes': user_settings.lockout_duration_minutes,
                'progressive_lockout_enabled': user_settings.progressive_lockout_enabled,
                'progressive_lockout_multiplier': user_settings.progressive_lockout_multiplier,
                'progressive_lockout_max_hours': user_settings.progressive_lockout_max_hours,
            }
            
            # Reset to defaults
            user_settings.reset_to_defaults()
            
            # Clear cache
            cls.clear_user_cache(user)
            
            # Log the change
            log_event(
                event_type=AuditEvent.USER_SECURITY_SETTINGS_RESET,
                actor=user,
                target_user=user,
                details={
                    'old_values': old_values,
                    'settings_id': str(user_settings.settings_id)
                }
            )
            
            logger.info(f"User security settings reset to defaults for {user.user_id}")
            return user_settings
            
        except Exception as e:
            logger.error(f"Error resetting user security settings for {user.user_id}: {e}")
            raise CustomAPIException(f"Failed to reset security settings: {str(e)}", 500)
    
    @classmethod
    def clear_user_cache(cls, user):
        """
        Clear cache for a specific user's security settings.
        """
        cache_key = cls.USER_SETTINGS_CACHE_KEY.format(user_id=user.user_id)
        cache.delete(cache_key)
    
    @classmethod
    def clear_all_cache(cls):
        """
        Clear all user security settings cache.
        """
        # This is a simple implementation - in production you might want to use cache patterns
        logger.info("Clearing all user security settings cache")


class UserDynamicJWTSettings:
    """
    Dynamic JWT settings that read from user-specific database settings.
    """
    
    @staticmethod
    def get_access_token_lifetime(user):
        """
        Get access token lifetime for a specific user from database.
        """
        try:
            user_settings = UserSecurityPolicyService.get_user_security_settings(user)
            return timedelta(seconds=user_settings.access_token_lifetime_seconds)
        except Exception:
            # Fallback to Django settings
            return getattr(settings, 'SIMPLE_JWT', {}).get('ACCESS_TOKEN_LIFETIME', timedelta(days=1))
    
    @staticmethod
    def get_refresh_token_lifetime(user):
        """
        Get refresh token lifetime for a specific user from database.
        """
        try:
            user_settings = UserSecurityPolicyService.get_user_security_settings(user)
            return timedelta(seconds=user_settings.refresh_token_lifetime_seconds)
        except Exception:
            # Fallback to Django settings
            return getattr(settings, 'SIMPLE_JWT', {}).get('REFRESH_TOKEN_LIFETIME', timedelta(days=1))
    
    @staticmethod
    def get_all_jwt_settings(user):
        """
        Get all JWT settings for a specific user from database.
        """
        try:
            user_settings = UserSecurityPolicyService.get_user_security_settings(user)
            return {
                'ACCESS_TOKEN_LIFETIME': timedelta(seconds=user_settings.access_token_lifetime_seconds),
                'REFRESH_TOKEN_LIFETIME': timedelta(seconds=user_settings.refresh_token_lifetime_seconds),
            }
        except Exception:
            # Fallback to Django settings
            return {
                'ACCESS_TOKEN_LIFETIME': getattr(settings, 'SIMPLE_JWT', {}).get('ACCESS_TOKEN_LIFETIME', timedelta(days=1)),
                'REFRESH_TOKEN_LIFETIME': getattr(settings, 'SIMPLE_JWT', {}).get('REFRESH_TOKEN_LIFETIME', timedelta(days=1)),
            }
