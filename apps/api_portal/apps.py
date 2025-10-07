"""
API Portal App Configuration.

This app provides composite APIs that combine functionality across multiple domain-specific apps.
It acts as a Backend-For-Frontend (BFF) layer to simplify client interactions by providing
unified endpoints that orchestrate operations across multiple services.
"""

from django.apps import AppConfig


class ApiPortalConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.api_portal'
    verbose_name = 'API Portal'
    
    def ready(self):
        """Initialize app when Django starts."""
        # Import signal handlers if needed
        pass 