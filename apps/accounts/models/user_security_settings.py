"""
User Security Settings Model

This model stores user-specific security settings including JWT lifetimes,
session timeouts, and lockout policies. Each user has their own settings
with global defaults when created.
"""

import uuid
from django.db import models
from django.conf import settings
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User


class UserSecuritySettings(TimestampedModel):
    """
    User-specific security settings for JWT tokens, sessions, and lockout policies.
    
    Each user has their own security settings that can be customized.
    Global defaults are used when a user is first created.
    """
    
    settings_id = models.UUIDField(
        primary_key=True, 
        default=uuid.uuid4, 
        editable=False,
        help_text="Unique identifier for the user security settings"
    )
    
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE,
        related_name='security_settings',
        help_text="User these settings belong to"
    )
    
    # JWT/Session Settings
    access_token_lifetime_hours = models.PositiveIntegerField(
        default=1,
        help_text="Access token lifetime in hours"
    )
    
    refresh_token_lifetime_days = models.PositiveIntegerField(
        default=7,
        help_text="Refresh token lifetime in days"
    )
    
    session_timeout_hours = models.PositiveIntegerField(
        default=24,
        help_text="Session timeout duration in hours"
    )
    
    # Lockout Settings
    failed_attempts_before_lockout = models.PositiveIntegerField(
        default=3,
        help_text="Number of failed attempts before account is locked"
    )
    
    lockout_duration_minutes = models.PositiveIntegerField(
        default=10,
        help_text="Duration of lockout in minutes"
    )
    
    progressive_lockout_enabled = models.BooleanField(
        default=False,
        help_text="Whether progressive lockout is enabled"
    )
    
    progressive_lockout_multiplier = models.FloatField(
        default=2.0,
        help_text="Multiplier for progressive lockout"
    )
    
    progressive_lockout_max_hours = models.PositiveIntegerField(
        default=24,
        help_text="Maximum lockout duration in hours for progressive lockout"
    )
    
    # Authentication & Session Settings
    require_re_auth_for_actions = models.BooleanField(
        default=False,
        help_text="Whether to require re-authentication for sensitive actions"
    )
    
    concurrent_session_limit = models.PositiveIntegerField(
        default=3,
        help_text="Maximum number of concurrent sessions allowed for this user"
    )

    # Tracking Preferences
    activity_tracking_preference = models.BooleanField(
        default=True,
        help_text="User's preference for activity tracking"
    )

    cookie_tracking_management = models.BooleanField(
        default=True,
        help_text="User's preference for cookie tracking"
    )
    
    # Settings Management
    is_using_defaults = models.BooleanField(
        default=True,
        help_text="Whether user is using default settings or has customized them"
    )
    
    class Meta:
        db_table = 'user_security_settings'
        verbose_name = 'User Security Settings'
        verbose_name_plural = 'User Security Settings'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['is_using_defaults']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Security Settings for {self.user.primary_email}"
    
    @property
    def access_token_lifetime_seconds(self):
        """Get access token lifetime in seconds."""
        return self.access_token_lifetime_hours * 3600
    
    @property
    def refresh_token_lifetime_seconds(self):
        """Get refresh token lifetime in seconds."""
        return self.refresh_token_lifetime_days * 24 * 3600
    
    def get_lockout_duration_for_attempt(self, attempt_number):
        """
        Calculate lockout duration for a specific attempt number.
        Implements progressive lockout logic.
        """
        if not self.progressive_lockout_enabled or attempt_number <= 1:
            return self.lockout_duration_minutes
        
        progressive_duration = self.lockout_duration_minutes * (self.progressive_lockout_multiplier ** (attempt_number - 1))
        max_duration_minutes = self.progressive_lockout_max_hours * 60
        return min(int(progressive_duration), max_duration_minutes)
    
    def reset_to_defaults(self):
        """
        Reset all settings to their default values.
        """
        self.access_token_lifetime_hours = 1
        self.refresh_token_lifetime_days = 7
        self.session_timeout_hours = 24
        self.failed_attempts_before_lockout = 3
        self.lockout_duration_minutes = 10
        self.progressive_lockout_enabled = False
        self.progressive_lockout_multiplier = 2.0
        self.progressive_lockout_max_hours = 24
        self.require_re_auth_for_actions = False
        self.concurrent_session_limit = 3
        self.activity_tracking_preference = True
        self.cookie_tracking_management = True
        self.is_using_defaults = True
        self.save()
    
    @classmethod
    def get_or_create_for_user(cls, user):
        """
        Get or create security settings for a user.
        If user doesn't have settings, create with defaults.
        """
        settings, created = cls.objects.get_or_create(
            user=user,
            defaults={
                'access_token_lifetime_hours': 1,
                'refresh_token_lifetime_days': 7,
                'session_timeout_hours': 24,
                'failed_attempts_before_lockout': 3,
                'lockout_duration_minutes': 10,
                'progressive_lockout_enabled': False,
                'progressive_lockout_multiplier': 2.0,
                'progressive_lockout_max_hours': 24,
                'require_re_auth_for_actions': False,
                'concurrent_session_limit': 3,
                'activity_tracking_preference': True,
                'cookie_tracking_management': True,
                'is_using_defaults': True,
            }
        )
        return settings
