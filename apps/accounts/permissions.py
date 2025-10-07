"""
DRF permissions specific to auth actions and account management.

This module contains permission classes specific to authentication and
account-related operations, inheriting from base classes in apps.common.permissions.
"""

from apps.common.permissions import (
    BaseHasPermission, 
    BaseResourcePermission,
    IsAuthenticatedAndActive
)
from apps.accounts.services.permission_service import PermissionService


class IsStaffUser(IsAuthenticatedAndActive):
    """
    Permission class to check if user is staff.
    Inherits from IsAuthenticatedAndActive for base authentication checks.
    """
    
    def has_permission(self, request, view):
        # First check if user is authenticated and active
        if not super().has_permission(request, view):
            return False
        
        # Then check if user is staff
        return request.user.is_staff


class IsSuperUser(IsAuthenticatedAndActive):
    """
    Permission class to check if user is superuser.
    Inherits from IsAuthenticatedAndActive for base authentication checks.
    """
    
    def has_permission(self, request, view):
        # First check if user is authenticated and active
        if not super().has_permission(request, view):
            return False
        
        # Then check if user is superuser
        return request.user.is_superuser


class IsNotInImpersonating(BaseHasPermission):
    """
    Permission class to prevent actions while impersonating another user.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Check if user is currently impersonating (this would be stored in session)
        return not request.session.get('impersonating_user_id')


class HasAccountPermission(BaseResourcePermission):
    """
    Permission class for account-related operations using the new permission system.
    """
    
    def __init__(self, permission_name: str, action: str = None):
        self.permission_name = permission_name
        self.action = action
        super().__init__()
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        return PermissionService.has_permission(
            request.user, 
            self.permission_name, 
            self.action
        )


class HasUserManagementPermission(BaseResourcePermission):
    """
    Permission for user management operations (admin functions).
    """
    resource_name = 'user_management'
    
    def check_resource_permission(self, user, resource_name, action):
        # Admin users can always manage users
        if user.is_staff or user.is_superuser:
            return True
        
        # Use permission service for granular checks
        return PermissionService.has_permission(user, resource_name, action)


class HasProfileAccessPermission(BaseResourcePermission):
    """
    Permission for accessing user profiles with different access levels.
    """
    resource_name = 'profile_access'
    
    def has_object_permission(self, request, view, obj):
        # Users can always access their own profile
        if hasattr(obj, 'user') and obj.user == request.user:
            return True
        
        # Check if user has permission to access other profiles
        action = self.get_action_from_request(request, view)
        return PermissionService.has_permission(
            request.user, 
            self.resource_name, 
            action
        )