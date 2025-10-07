"""
Admin Permission Service for managing staff/admin user permissions.

This service provides functionality to:
1. Create admin users with specific permissions
2. Assign/revoke admin roles
3. Check admin permissions
4. Manage admin permission inheritance
"""

from typing import List, Dict, Optional
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.accounts.models.user_role import UserRole
from apps.profiles.models import UserProfileDetail
from apps.reference.models import AccountRole, Persona
from apps.accounts.services.permission_service import PermissionService
from apps.common.helpers.CloudWatch.formatters import CustomLogger


class AdminPermissionService:
    """Service for managing admin user permissions."""
    
    logger = CustomLogger()
    
    @staticmethod
    @transaction.atomic
    def create_admin_user(
        email: str,
        first_name: str,
        last_name: str,
        admin_roles: List[str],
        phone_number: str = None,
        created_by: User = None
    ) -> Dict:
        """
        Create a new admin user with specified roles.
        
        Args:
            email: Admin user email
            first_name: First name
            last_name: Last name
            admin_roles: List of admin role names to assign
            phone_number: Optional phone number
            created_by: User who created this admin
            
        Returns:
            Dict with user info and assigned roles
        """
        try:
            # Check if user already exists
            if User.objects.filter(email=email.lower()).exists():
                raise ValidationError("User already exists with this email address")
            
            # Create admin user
            admin_user = User.objects.create_user(
                email=email.lower(),
                is_staff=True,
                is_active=True
            )
            
            # Create admin profile
            admin_profile = UserProfileDetail.objects.create(
                user=admin_user,
                first_name=first_name,
                last_name=last_name,
                phone_number=phone_number,
                is_verified=True
            )
            
            # Assign admin roles
            assigned_roles = []
            for role_name in admin_roles:
                try:
                    role_info = AdminPermissionService._assign_admin_role(
                        admin_user, role_name, created_by
                    )
                    assigned_roles.append(role_info)
                except Exception as e:
                    AdminPermissionService.logger.error(
                        f"Failed to assign role {role_name} to admin {email}: {str(e)}"
                    )
            
            AdminPermissionService.logger.info(
                f"Created admin user {email} with roles: {admin_roles}",
                extra={'created_by': created_by.user_id if created_by else None}
            )
            
            return {
                'user_id': str(admin_user.user_id),
                'email': admin_user.email,
                'full_name': f"{first_name} {last_name}",
                'assigned_roles': assigned_roles,
                'is_staff': True,
                'is_active': True
            }
            
        except Exception as e:
            AdminPermissionService.logger.error(f"Failed to create admin user {email}: {str(e)}")
            raise
    
    @staticmethod
    def _assign_admin_role(user: User, role_name: str, granted_by: User = None) -> Dict:
        """
        Assign an admin role to a user.
        
        Args:
            user: User to assign role to
            role_name: Name of the admin role
            granted_by: User who granted this role
            
        Returns:
            Dict with role assignment info
        """
        # Get admin persona
        admin_persona = Persona.objects.filter(display_name="Admin").first()
        if not admin_persona:
            raise ValidationError("Admin persona not found")
        
        # Get or create admin account role
        account_role = AdminPermissionService._get_or_create_admin_role(role_name, admin_persona)
        
        # Create user role
        user_role = UserRole.objects.create(
            user=user,
            profile=account_role,
            status="ACTIVE",
            granted_by=granted_by,
            metadata={
                'role_type': 'admin',
                'role_name': role_name,
                'permissions': AdminPermissionService._get_admin_role_permissions(role_name)
            }
        )
        
        return {
            'user_role_id': str(user_role.user_role_id),
            'role_name': role_name,
            'permissions': AdminPermissionService._get_admin_role_permissions(role_name),
            'granted_at': user_role.granted_at.isoformat()
        }
    
    @staticmethod
    def _get_or_create_admin_role(role_name: str, admin_persona: Persona) -> AccountRole:
        """Get or create an admin account role."""
        account_role, created = AccountRole.objects.get_or_create(
            display_name=f"Admin - {role_name}",
            persona=admin_persona,
            defaults={
                'description': f"Admin role for {role_name}",
                'metadata': {
                    'role_type': 'admin',
                    'permissions': AdminPermissionService._get_admin_role_permissions(role_name)
                }
            }
        )
        return account_role
    
    @staticmethod
    def _get_admin_role_permissions(role_name: str) -> List[Dict]:
        """
        Get permissions for a specific admin role.
        
        Args:
            role_name: Name of the admin role
            
        Returns:
            List of permission dictionaries
        """
        admin_role_permissions = {
            'Super Admin': [
                {'name': 'user_management', 'description': 'Manage all users', 'actions': ['view', 'create', 'edit', 'delete', 'suspend']},
                {'name': 'admin_management', 'description': 'Manage admin users', 'actions': ['view', 'create', 'edit', 'delete', 'assign_roles']},
                {'name': 'property_management', 'description': 'Manage all properties', 'actions': ['view', 'create', 'edit', 'delete', 'approve']},
                {'name': 'booking_management', 'description': 'Manage all bookings', 'actions': ['view', 'create', 'edit', 'delete', 'cancel']},
                {'name': 'payment_management', 'description': 'Manage payments', 'actions': ['view', 'create', 'edit', 'refund']},
                {'name': 'system_settings', 'description': 'Manage system settings', 'actions': ['view', 'edit']},
                {'name': 'audit_logs', 'description': 'View audit logs', 'actions': ['view', 'export']},
                {'name': 'analytics', 'description': 'View system analytics', 'actions': ['view', 'export']},
            ],
            'User Manager': [
                {'name': 'user_management', 'description': 'Manage users', 'actions': ['view', 'create', 'edit', 'suspend']},
                {'name': 'profile_management', 'description': 'Manage user profiles', 'actions': ['view', 'edit']},
                {'name': 'user_analytics', 'description': 'View user analytics', 'actions': ['view']},
            ],
            'Property Manager': [
                {'name': 'property_management', 'description': 'Manage properties', 'actions': ['view', 'create', 'edit', 'approve']},
                {'name': 'property_analytics', 'description': 'View property analytics', 'actions': ['view']},
                {'name': 'landlord_management', 'description': 'Manage landlords', 'actions': ['view', 'edit']},
            ],
            'Booking Manager': [
                {'name': 'booking_management', 'description': 'Manage bookings', 'actions': ['view', 'edit', 'cancel']},
                {'name': 'booking_analytics', 'description': 'View booking analytics', 'actions': ['view']},
                {'name': 'customer_support', 'description': 'Handle customer support', 'actions': ['view', 'respond']},
            ],
            'Finance Manager': [
                {'name': 'payment_management', 'description': 'Manage payments', 'actions': ['view', 'create', 'edit', 'refund']},
                {'name': 'financial_reports', 'description': 'View financial reports', 'actions': ['view', 'export']},
                {'name': 'invoice_management', 'description': 'Manage invoices', 'actions': ['view', 'create', 'edit']},
            ],
            'Support Agent': [
                {'name': 'customer_support', 'description': 'Handle customer support', 'actions': ['view', 'respond']},
                {'name': 'user_assistance', 'description': 'Assist users', 'actions': ['view', 'edit']},
                {'name': 'ticket_management', 'description': 'Manage support tickets', 'actions': ['view', 'create', 'edit', 'close']},
            ],
            'Content Manager': [
                {'name': 'content_management', 'description': 'Manage content', 'actions': ['view', 'create', 'edit', 'delete', 'publish']},
                {'name': 'media_management', 'description': 'Manage media files', 'actions': ['view', 'upload', 'delete']},
                {'name': 'template_management', 'description': 'Manage templates', 'actions': ['view', 'edit']},
            ],
        }
        
        return admin_role_permissions.get(role_name, [])
    
    @staticmethod
    def get_admin_permissions(user: User) -> Dict:
        """
        Get all admin permissions for a user.
        
        Args:
            user: Admin user
            
        Returns:
            Dict with user info and permissions
        """
        if not user.is_staff:
            return {'error': 'User is not an admin'}
        
        user_permissions = PermissionService.get_user_permissions(user)
        user_profiles = PermissionService.get_user_profiles(user)
        
        # Filter admin-specific permissions
        admin_permissions = [
            perm for perm in user_permissions 
            if perm.get('metadata', {}).get('role_type') == 'admin'
        ]
        
        return {
            'user_id': str(user.user_id),
            'email': user.email,
            'is_staff': user.is_staff,
            'is_active': user.is_active,
            'admin_roles': [
                profile for profile in user_profiles 
                if 'Admin' in profile.get('profile_name', '')
            ],
            'admin_permissions': admin_permissions,
            'permission_summary': AdminPermissionService._summarize_permissions(admin_permissions)
        }
    
    @staticmethod
    def _summarize_permissions(permissions: List[Dict]) -> Dict:
        """Summarize permissions by category."""
        summary = {}
        for perm in permissions:
            category = perm['name']
            actions = perm.get('actions', [])
            summary[category] = {
                'description': perm.get('description', ''),
                'actions': actions,
                'action_count': len(actions)
            }
        return summary
    
    @staticmethod
    @transaction.atomic
    def update_admin_roles(
        user: User, 
        new_role_names: List[str], 
        updated_by: User = None
    ) -> Dict:
        """
        Update admin roles for a user.
        
        Args:
            user: Admin user to update
            new_role_names: New list of role names
            updated_by: User making the update
            
        Returns:
            Dict with updated role info
        """
        try:
            # Deactivate existing admin roles
            UserRole.objects.filter(
                user=user,
                status="ACTIVE",
                metadata__role_type="admin"
            ).update(status="INACTIVE")
            
            # Assign new roles
            assigned_roles = []
            for role_name in new_role_names:
                role_info = AdminPermissionService._assign_admin_role(
                    user, role_name, updated_by
                )
                assigned_roles.append(role_info)
            
            AdminPermissionService.logger.info(
                f"Updated admin roles for {user.email}: {new_role_names}",
                extra={'updated_by': updated_by.user_id if updated_by else None}
            )
            
            return {
                'user_id': str(user.user_id),
                'email': user.email,
                'updated_roles': assigned_roles,
                'updated_at': assigned_roles[0]['granted_at'] if assigned_roles else None
            }
            
        except Exception as e:
            AdminPermissionService.logger.error(
                f"Failed to update admin roles for {user.email}: {str(e)}"
            )
            raise
    
    @staticmethod
    def suspend_admin(user: User, suspended_by: User = None) -> Dict:
        """
        Suspend an admin user.
        
        Args:
            user: Admin user to suspend
            suspended_by: User performing the suspension
            
        Returns:
            Dict with suspension info
        """
        user.is_active = not user.is_active
        user.save()
        
        AdminPermissionService.logger.info(
            f"Admin user {user.email} {'suspended' if not user.is_active else 'reactivated'}",
            extra={'suspended_by': suspended_by.user_id if suspended_by else None}
        )
        
        return {
            'user_id': str(user.user_id),
            'email': user.email,
            'is_active': user.is_active,
            'status': 'suspended' if not user.is_active else 'active'
        }
    
    @staticmethod
    def get_available_admin_roles() -> List[Dict]:
        """Get list of available admin roles."""
        return [
            {
                'role_name': 'Super Admin',
                'description': 'Full system access with all permissions',
                'permission_count': len(AdminPermissionService._get_admin_role_permissions('Super Admin'))
            },
            {
                'role_name': 'User Manager',
                'description': 'Manage user accounts and profiles',
                'permission_count': len(AdminPermissionService._get_admin_role_permissions('User Manager'))
            },
            {
                'role_name': 'Property Manager',
                'description': 'Manage properties and landlords',
                'permission_count': len(AdminPermissionService._get_admin_role_permissions('Property Manager'))
            },
            {
                'role_name': 'Booking Manager',
                'description': 'Manage bookings and customer support',
                'permission_count': len(AdminPermissionService._get_admin_role_permissions('Booking Manager'))
            },
            {
                'role_name': 'Finance Manager',
                'description': 'Manage payments and financial reports',
                'permission_count': len(AdminPermissionService._get_admin_role_permissions('Finance Manager'))
            },
            {
                'role_name': 'Support Agent',
                'description': 'Handle customer support and tickets',
                'permission_count': len(AdminPermissionService._get_admin_role_permissions('Support Agent'))
            },
            {
                'role_name': 'Content Manager',
                'description': 'Manage content and media',
                'permission_count': len(AdminPermissionService._get_admin_role_permissions('Content Manager'))
            },
        ]
