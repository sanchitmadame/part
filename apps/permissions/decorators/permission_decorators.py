"""
Permission decorators for the new User model and UserRole structure.

This module provides decorators that can be used as drop-in replacements
for the legacy UserAuth-based permission decorators.
"""

from functools import wraps
from django.core.exceptions import PermissionDenied

from apps.permissions.services.permission_service import PermissionService


def has_permission(permission_name: str, action: str = None):
    """
    Decorator to check if a user has a specific permission.
    
    This is a drop-in replacement for the legacy has_permission decorator.
    Works with both function-based and class-based views.
    
    Args:
        permission_name: Name of the permission to check
        action: Optional action to check (create, view, edit, delete, etc.)
        
    Returns:
        Decorator function
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(view_or_request, *args, **kwargs):
            # Handle both class-based and function-based views
            if hasattr(view_or_request, 'request'):
                # Class-based view: first argument is self, request is self.request
                request = view_or_request.request
                view_func_args = (view_or_request,) + args
            else:
                # Function-based view: first argument is request
                request = view_or_request
                view_func_args = (request,) + args
            
            if not request.user.is_authenticated:
                raise PermissionDenied("User is not authenticated")
            
            if not PermissionService.has_permission(request.user, permission_name, action):
                action_text = f" (action: {action})" if action else ""
                raise PermissionDenied(f"You do not have permission: {permission_name}{action_text}")
            
            return view_func(*view_func_args, **kwargs)
        return _wrapped_view
    return decorator


def has_any_permission(permission_names: list):
    """
    Decorator to check if a user has any of the specified permissions.
    
    Args:
        permission_names: List of permission names to check
        
    Returns:
        Decorator function
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(view_or_request, *args, **kwargs):
            # Handle both class-based and function-based views
            if hasattr(view_or_request, 'request'):
                # Class-based view: first argument is self, request is self.request
                request = view_or_request.request
                view_func_args = (view_or_request,) + args
            else:
                # Function-based view: first argument is request
                request = view_or_request
                view_func_args = (request,) + args
            
            if not request.user.is_authenticated:
                raise PermissionDenied("User is not authenticated")
            
            if not PermissionService.has_any_permission(request.user, permission_names):
                raise PermissionDenied(f"You do not have any of the required permissions: {permission_names}")
            
            return view_func(*view_func_args, **kwargs)
        return _wrapped_view
    return decorator


def has_all_permissions(permission_names: list):
    """
    Decorator to check if a user has all of the specified permissions.
    
    Args:
        permission_names: List of permission names to check
        
    Returns:
        Decorator function
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(view_or_request, *args, **kwargs):
            # Handle both class-based and function-based views
            if hasattr(view_or_request, 'request'):
                # Class-based view: first argument is self, request is self.request
                request = view_or_request.request
                view_func_args = (view_or_request,) + args
            else:
                # Function-based view: first argument is request
                request = view_or_request
                view_func_args = (request,) + args
            
            if not request.user.is_authenticated:
                raise PermissionDenied("User is not authenticated")
            
            if not PermissionService.has_all_permissions(request.user, permission_names):
                raise PermissionDenied(f"You do not have all required permissions: {permission_names}")
            
            return view_func(*view_func_args, **kwargs)
        return _wrapped_view
    return decorator


def require_persona(persona_name: str):
    """
    Decorator to check if a user has a specific persona.
    
    Args:
        persona_name: Name of the persona to check
        
    Returns:
        Decorator function
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(view_or_request, *args, **kwargs):
            # Handle both class-based and function-based views
            if hasattr(view_or_request, 'request'):
                # Class-based view: first argument is self, request is self.request
                request = view_or_request.request
                view_func_args = (view_or_request,) + args
            else:
                # Function-based view: first argument is request
                request = view_or_request
                view_func_args = (request,) + args
            
            if not request.user.is_authenticated:
                raise PermissionDenied("User is not authenticated")
            
            # Check if user has the required persona
            user_profiles = PermissionService.get_user_profiles(request.user)
            has_persona = any(
                profile.get('persona_name') == persona_name 
                for profile in user_profiles
            )
            
            if not has_persona:
                raise PermissionDenied(f"You must have the {persona_name} persona to access this resource")
            
            return view_func(*view_func_args, **kwargs)
        return _wrapped_view
    return decorator


def require_active_profile():
    """
    Decorator to check if a user has an active profile.
    
    Returns:
        Decorator function
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(view_or_request, *args, **kwargs):
            # Handle both class-based and function-based views
            if hasattr(view_or_request, 'request'):
                # Class-based view: first argument is self, request is self.request
                request = view_or_request.request
                view_func_args = (view_or_request,) + args
            else:
                # Function-based view: first argument is request
                request = view_or_request
                view_func_args = (request,) + args
            
            if not request.user.is_authenticated:
                raise PermissionDenied("User is not authenticated")
            
            # Check if user has an active profile
            user_profiles = PermissionService.get_user_profiles(request.user)
            
            if not user_profiles:
                raise PermissionDenied("You must have an active profile to access this resource")
            
            return view_func(*view_func_args, **kwargs)
        return _wrapped_view
    return decorator


# Legacy compatibility - these functions can be used as direct replacements
# for the old permission decorators
def legacy_has_permission(permission_name: str, action: str = None):
    """
    Legacy compatibility function for the old has_permission decorator.
    
    This function provides the same interface as the old decorator but
    uses the new User model and permission system.
    """
    return has_permission(permission_name, action)


# Export all decorators for easy import
__all__ = [
    'has_permission',
    'has_any_permission', 
    'has_all_permissions',
    'require_persona',
    'require_active_profile',
    'legacy_has_permission'
] 