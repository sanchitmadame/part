"""
Permissions App Configuration.

This app consolidates all permission-related functionality including:
- Admin permissions and role management
- User relationships (family members, etc.)
- Permission decorators and middleware
- Data migrations from legacy permission system
"""

from django.apps import AppConfig


class PermissionsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.permissions'
    verbose_name = 'Permissions'
    
    def ready(self):
        """Initialize app when Django starts."""
        # Import signal handlers if needed
        pass
