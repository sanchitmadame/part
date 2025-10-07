"""
Django Admin configuration for Permissions app.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe


# Admin configurations will be added here as models are migrated
class PermissionsAdminMixin:
    """Common admin functionality for permission-related models."""
    
    def get_readonly_fields(self, request, obj=None):
        """Make audit fields readonly."""
        readonly = list(super().get_readonly_fields(request, obj))
        audit_fields = ['created_at', 'updated_at', 'created_by', 'updated_by']
        for field in audit_fields:
            if hasattr(self.model, field) and field not in readonly:
                readonly.append(field)
        return readonly
    
    def save_model(self, request, obj, form, change):
        """Auto-populate audit fields."""
        if not change:  # Creating new object
            if hasattr(obj, 'created_by'):
                obj.created_by = request.user
        if hasattr(obj, 'updated_by'):
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)


# Placeholder for future admin classes
# @admin.register(UserRole)
# class UserRoleAdmin(PermissionsAdminMixin, admin.ModelAdmin):
#     pass

# @admin.register(Relationship)
# class RelationshipAdmin(PermissionsAdminMixin, admin.ModelAdmin):
#     pass
