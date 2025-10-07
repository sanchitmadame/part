"""
Permission service for the new User model and UserRole structure using UserRole and AccountRole.
"""

from typing import List, Dict, Set
from django.core.exceptions import PermissionDenied
from apps.accounts.models import User
from apps.accounts.models.user_role import UserRole
from apps.reference.models import AccountRole, Persona


class PermissionService:
    """
    Service for managing user permissions using the new User model and UserRole structure.
    """
    
    @staticmethod
    def get_user_permissions(user: User) -> List[Dict]:
        """
        Get all permissions for a user based on their active UserRoles.
        
        Args:
            user: The User instance
            
        Returns:
            List of permission dictionaries
        """
        if not user.is_authenticated:
            return []
        
        # Get active user roles
        user_roles = UserRole.objects.filter(
            user=user,
            status="ACTIVE"
        ).select_related('profile', 'profile__persona')
        
        permissions = []
        
        for user_role in user_roles:
            # Get permissions from the account role
            role_permissions = PermissionService._get_role_permissions(user_role.profile, user_role.metadata)
            
            # Add user-specific metadata
            for permission in role_permissions:
                permission.update({
                    'user_role_id': str(user_role.user_role_id),
                    'profile_id': str(user_role.profile.account_role_id),
                    'persona_id': str(user_role.profile.persona.persona_id),
                    'granted_at': user_role.granted_at.isoformat(),
                    'metadata': user_role.metadata
                })
                permissions.append(permission)
        
        return permissions
    
    @staticmethod
    def get_user_permission_names(user: User) -> Set[str]:
        """
        Get a set of permission names for a user.
        
        Args:
            user: The User instance
            
        Returns:
            Set of permission names
        """
        permissions = PermissionService.get_user_permissions(user)
        return {perm.get('name', '') for perm in permissions if perm.get('name')}
    
    @staticmethod
    def has_permission(user: User, permission_name: str, action: str = None) -> bool:
        """
        Check if a user has a specific permission with optional action.
        
        Args:
            user: The User instance
            permission_name: Name of the permission to check
            action: Optional specific action (view, create, edit, delete)
            
        Returns:
            True if user has the permission (and action if specified), False otherwise
        """
        if not user.is_authenticated:
            return False
        
        user_permissions = PermissionService.get_user_permissions(user)
        
        for permission in user_permissions:
            if permission['name'] == permission_name:
                # If no specific action required, return True
                if action is None:
                    return True
                # Check if user has the specific action
                allowed_actions = permission.get('actions', [])
                return action in allowed_actions
        
        return False
    
    @staticmethod
    def has_any_permission(user: User, permission_names: List[str]) -> bool:
        """
        Check if a user has any of the specified permissions.
        
        Args:
            user: The User instance
            permission_names: List of permission names to check
            
        Returns:
            True if user has any of the permissions, False otherwise
        """
        user_permissions = PermissionService.get_user_permission_names(user)
        return bool(user_permissions.intersection(set(permission_names)))
    
    @staticmethod
    def has_all_permissions(user: User, permission_names: List[str]) -> bool:
        """
        Check if a user has all of the specified permissions.
        
        Args:
            user: The User instance
            permission_names: List of permission names to check
            
        Returns:
            True if user has all permissions, False otherwise
        """
        user_permissions = PermissionService.get_user_permission_names(user)
        return set(permission_names).issubset(user_permissions)
    
    @staticmethod
    def get_user_profiles(user: User) -> List[Dict]:
        """
        Get all profiles (roles) for a user.
        
        Args:
            user: The User instance
            
        Returns:
            List of profile dictionaries
        """
        if not user.is_authenticated:
            return []
        
        user_roles = UserRole.objects.filter(
            user=user,
            status="ACTIVE"
        ).select_related('profile', 'profile__persona')
        
        profiles = []
        for user_role in user_roles:
            profiles.append({
                'user_role_id': str(user_role.user_role_id),
                'profile_id': str(user_role.profile.account_role_id),
                'profile_name': user_role.profile.display_name,
                'persona_id': str(user_role.profile.persona.persona_id),
                'persona_name': user_role.profile.persona.display_name,
                'granted_at': user_role.granted_at.isoformat(),
                'metadata': user_role.metadata
            })
        
        return profiles
    
    @staticmethod
    def _get_role_permissions(account_role: AccountRole, user_role_metadata: dict = None) -> List[Dict]:
        """
        Get permissions for a specific AccountRole with user-specific customizations.
        
        Args:
            account_role: The AccountRole instance
            user_role_metadata: Optional user-specific metadata from UserRole
            
        Returns:
            List of permission dictionaries with actions
        """
        
        permissions = []
        
        # Add persona-based permissions (base permissions)
        persona_permissions = PermissionService._get_persona_permissions(account_role.persona)
        permissions.extend(persona_permissions)
        
        # Add role-specific permissions from AccountRole metadata
        if hasattr(account_role, 'metadata') and account_role.metadata:
            role_permissions = account_role.metadata.get('permissions', [])
            permissions.extend(role_permissions)
        
        # Apply user-specific permission customizations from UserRole metadata
        if user_role_metadata:
            custom_permissions = user_role_metadata.get('custom_permissions', [])
            permission_overrides = user_role_metadata.get('permission_overrides', {})
            
            # Add custom permissions
            permissions.extend(custom_permissions)
            
            # Apply permission overrides (restrict or expand actions)
            for permission in permissions:
                permission_name = permission['name']
                if permission_name in permission_overrides:
                    override = permission_overrides[permission_name]
                    if 'actions' in override:
                        permission['actions'] = override['actions']
                    if 'description' in override:
                        permission['description'] = override['description']
        
        return permissions
    
    @staticmethod
    def _get_persona_permissions(persona: Persona) -> List[Dict]:
        """
        Get permissions based on the persona.
        
        Args:
            persona: The Persona instance
            
        Returns:
            List of permission dictionaries
        """
        # Define permissions based on persona
        persona_permissions = {
            'LANDLORD': [
                {'name': 'property_management', 'description': 'Manage properties', 'actions': ['view', 'create', 'edit', 'delete']},
                {'name': 'tenant_management', 'description': 'Manage tenants', 'actions': ['view', 'create', 'edit', 'delete']},
                {'name': 'rental_income', 'description': 'View rental income', 'actions': ['view']},
                {'name': 'property_analytics', 'description': 'View property analytics', 'actions': ['view']},
                {'name': 'booking_management', 'description': 'Manage bookings', 'actions': ['view', 'create', 'edit', 'delete']},
            ],
            'RENTER_CUSTOMER': [
                {'name': 'book_property', 'description': 'Book properties', 'actions': ['view', 'create']},
                {'name': 'view_bookings', 'description': 'View own bookings', 'actions': ['view']},
                {'name': 'manage_profile', 'description': 'Manage own profile', 'actions': ['view', 'edit']},
                {'name': 'booking_management', 'description': 'Manage own bookings', 'actions': ['view', 'edit']},
            ],
            'BROKER': [
                {'name': 'property_listing', 'description': 'List properties', 'actions': ['view', 'create', 'edit']},
                {'name': 'client_management', 'description': 'Manage clients', 'actions': ['view', 'create', 'edit', 'delete']},
                {'name': 'commission_tracking', 'description': 'Track commissions', 'actions': ['view']},
                {'name': 'booking_management', 'description': 'Manage client bookings', 'actions': ['view', 'create', 'edit']},
            ],
            'DEVELOPER': [
                {'name': 'project_management', 'description': 'Manage projects', 'actions': ['view', 'create', 'edit', 'delete']},
                {'name': 'property_development', 'description': 'Develop properties', 'actions': ['view', 'create', 'edit', 'delete']},
                {'name': 'investment_management', 'description': 'Manage investments', 'actions': ['view', 'create', 'edit']},
            ],
            'FRACTIONAL_INVESTOR': [
                {'name': 'investment_view', 'description': 'View investments', 'actions': ['view']},
                {'name': 'portfolio_management', 'description': 'Manage portfolio', 'actions': ['view', 'edit']},
                {'name': 'returns_tracking', 'description': 'Track returns', 'actions': ['view']},
            ],
            'CO_OWNER': [
                {'name': 'co_ownership_management', 'description': 'Manage co-ownership', 'actions': ['view', 'edit']},
                {'name': 'shared_property_access', 'description': 'Access shared properties', 'actions': ['view']},
                {'name': 'ownership_analytics', 'description': 'View ownership analytics', 'actions': ['view']},
                {'name': 'booking_management', 'description': 'Limited booking access', 'actions': ['view']},
            ],
        }
        
        return persona_permissions.get(persona.display_name.upper().replace(' ', '_'), [])


class PermissionDecorator:
    """
    Decorator for checking permissions in views.
    """
    
    @staticmethod
    def has_permission(permission_name: str):
        """
        Decorator to check if a user has a specific permission.
        
        Args:
            permission_name: Name of the permission to check
            
        Returns:
            Decorator function
        """
        def decorator(view_func):
            def _wrapped_view(request, *args, **kwargs):
                if not request.user.is_authenticated:
                    raise PermissionDenied("User is not authenticated")
                
                if not PermissionService.has_permission(request.user, permission_name):
                    raise PermissionDenied(f"You do not have permission: {permission_name}")
                
                return view_func(request, *args, **kwargs)
            return _wrapped_view
        return decorator
    
    @staticmethod
    def has_any_permission(permission_names: List[str]):
        """
        Decorator to check if a user has any of the specified permissions.
        
        Args:
            permission_names: List of permission names to check
            
        Returns:
            Decorator function
        """
        def decorator(view_func):
            def _wrapped_view(request, *args, **kwargs):
                if not request.user.is_authenticated:
                    raise PermissionDenied("User is not authenticated")
                
                if not PermissionService.has_any_permission(request.user, permission_names):
                    raise PermissionDenied(f"You do not have any of the required permissions: {permission_names}")
                
                return view_func(request, *args, **kwargs)
            return _wrapped_view
        return decorator
    
    @staticmethod
    def has_all_permissions(permission_names: List[str]):
        """
        Decorator to check if a user has all of the specified permissions.
        
        Args:
            permission_names: List of permission names to check
            
        Returns:
            Decorator function
        """
        def decorator(view_func):
            def _wrapped_view(request, *args, **kwargs):
                if not request.user.is_authenticated:
                    raise PermissionDenied("User is not authenticated")
                
                if not PermissionService.has_all_permissions(request.user, permission_names):
                    raise PermissionDenied(f"You do not have all required permissions: {permission_names}")
                
                return view_func(request, *args, **kwargs)
            return _wrapped_view
        return decorator


# Convenience functions for backward compatibility
def has_permission(permission_name: str):
    """Convenience function for the permission decorator."""
    return PermissionDecorator.has_permission(permission_name)


def has_any_permission(permission_names: List[str]):
    """Convenience function for the any permission decorator."""
    return PermissionDecorator.has_any_permission(permission_names)


def has_all_permissions(permission_names: List[str]):
    """Convenience function for the all permissions decorator."""
    return PermissionDecorator.has_all_permissions(permission_names) 