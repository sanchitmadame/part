"""Global/base DRF permission classes intended for subclassing.

This module provides base permission classes that can be inherited by
domain-specific permissions across different apps.
"""

from rest_framework import permissions
from rest_framework.permissions import BasePermission


class BaseHasPermission(BasePermission):
    """
    Base class for permission checking that can be inherited by domain-specific permissions.
    
    Provides common functionality for permission validation and error handling.
    """
    
    def has_permission(self, request, view):
        """Override this method in subclasses to implement specific permission logic."""
        return True
    
    def permission_denied_message(self, permission_name: str = None) -> str:
        """Generate standardized permission denied message."""
        if permission_name:
            return f"You do not have permission: {permission_name}"
        return "You do not have the required permissions to access this resource"


class IsOwnerOrReadOnly(BasePermission):
    """
    Base ownership permission that allows read access to all users
    but write access only to the owner of the object.
    
    Subclasses should override get_object_owner() method.
    """
    
    def has_object_permission(self, request, view, obj):
        # Read permissions for any request (GET, HEAD, OPTIONS)
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions only to the owner
        return self.get_object_owner(obj) == request.user
    
    def get_object_owner(self, obj):
        """Override this method to define how to get the owner of an object."""
        return getattr(obj, 'user', None) or getattr(obj, 'owner', None)


class IsAuthenticatedAndActive(BasePermission):
    """
    Base permission that requires user to be authenticated and active.
    
    Can be inherited by other permissions that need this basic check.
    """
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            getattr(request.user, 'is_active', True)
        )


class IsAdminOrStaff(BasePermission):
    """
    Permission that allows access only to admin or staff users.
    """
    
    def has_permission(self, request, view):
        return request.user and (request.user.is_staff or request.user.is_superuser)


class IsOwnerOrAdmin(BasePermission):
    """
    Base permission that allows access to object owner or admin/staff users.
    
    Subclasses should override get_object_owner() method.
    """
    
    def has_object_permission(self, request, view, obj):
        # Admin/staff can access anything
        if request.user and (request.user.is_staff or request.user.is_superuser):
            return True
        
        # Owner can access their own objects
        return self.get_object_owner(obj) == request.user
    
    def get_object_owner(self, obj):
        """Override this method to define how to get the owner of an object."""
        return getattr(obj, 'user', None) or getattr(obj, 'owner', None)


class BaseResourcePermission(BaseHasPermission):
    """
    Base class for resource-specific permissions.
    
    Provides a framework for checking permissions on specific resources
    with action-level granularity.
    """
    
    resource_name = None  # Override in subclasses
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Get the action from the view or request method
        action = self.get_action_from_request(request, view)
        
        # Check if user has permission for this resource and action
        return self.check_resource_permission(request.user, self.resource_name, action)
    
    def get_action_from_request(self, request, view):
        """Map HTTP methods to permission actions."""
        method_action_map = {
            'GET': 'view',
            'POST': 'create',
            'PUT': 'edit',
            'PATCH': 'edit',
            'DELETE': 'delete'
        }
        return method_action_map.get(request.method, 'view')
    
    def check_resource_permission(self, user, resource_name, action):
        """Override this method to implement actual permission checking logic."""
        # This would typically call the PermissionService
        # Import here to avoid circular imports
        try:
            from apps.accounts.services.permission_service import PermissionService
            return PermissionService.has_permission(user, resource_name, action)
        except ImportError:
            # Fallback if PermissionService not available
            return False 