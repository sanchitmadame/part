"""
Admin service for staff operations including user management, role management, and impersonation.
"""

from django.db import transaction
from django.contrib.auth import get_user_model
from django.utils import timezone
from typing import Dict, List, Optional

from apps.common.services.base_service import DomainService
from apps.common.helpers.custom_exception import CustomAPIException
from apps.accounts.models import User, UserRole, AuthenticationMethod
from apps.accounts.models.user_activity import UserActivity
from apps.profiles.models import AccountRole
from apps.audit.constants.audit_events import AuditEvent


class AdminService(DomainService):
    """
    Admin service for staff operations on user accounts and roles.
    """
    
    def __init__(self, request=None, user=None):
        super().__init__(request, user, model_class=User)
        
        # Verify staff permissions
        if user and not user.is_staff:
            raise CustomAPIException("Staff access required", status_code=403)
    
    def get_user_details(self, user_id: str) -> Dict:
        """
        Get detailed user information for admin view.
        
        Args:
            user_id: UUID of the user
            
        Returns:
            Dictionary with user details
        """
        try:
            user = self.get_object_or_404(User, user_id=user_id)
            
            # Get user roles
            user_roles = UserRole.objects.filter(user=user).select_related('profile')
            roles_data = [
                {
                    'role_id': str(role.user_role_id),
                    'profile_name': role.profile.profile_name,
                    'profile_type': role.profile.profile_type,
                    'status': role.status,
                    'granted_at': role.granted_at.isoformat(),
                    'metadata': role.metadata
                }
                for role in user_roles
            ]
            
            # Get authentication methods
            auth_methods = AuthenticationMethod.objects.filter(user=user)
            auth_data = [
                {
                    'method_type': method.method_type,
                    'is_active': method.is_active,
                    'created_at': method.created_at.isoformat(),
                    'last_used': method.last_used.isoformat() if method.last_used else None
                }
                for method in auth_methods
            ]
            
            # Get recent activity
            recent_activity = UserActivity.objects.filter(
                user=user
            ).order_by('-created_at')[:10]
            
            activity_data = [
                {
                    'activity_type': activity.activity_type,
                    'description': activity.description,
                    'ip_address': activity.ip_address,
                    'user_agent': activity.user_agent,
                    'created_at': activity.created_at.isoformat()
                }
                for activity in recent_activity
            ]
            
            self.audit_log(
                event_type="ADMIN_USER_VIEWED",
                details={
                    "target_user_id": str(user_id),
                    "admin_user_id": str(self.user.user_id)
                }
            )
            
            return self.success_response(
                data={
                    'user': {
                        'user_id': str(user.user_id),
                        'primary_email': user.primary_email,
                        'email_verified': user.email_verified,
                        'primary_phone': user.primary_phone,
                        'phone_verified': user.phone_verified,
                        'is_active': user.is_active,
                        'is_staff': user.is_staff,
                        'is_2fa_globally_enabled': user.is_2fa_globally_enabled,
                        'date_joined': user.date_joined.isoformat(),
                        'last_login': user.last_login.isoformat() if user.last_login else None
                    },
                    'roles': roles_data,
                    'authentication_methods': auth_data,
                    'recent_activity': activity_data
                }
            )
            
        except Exception as e:
            return self.handle_exception(e, "admin user details retrieval")
    
    def list_users(self, page: int = 1, page_size: int = 20, search: str = None, 
                   is_active: bool = None, is_staff: bool = None) -> Dict:
        """
        List users with filtering and pagination for admin view.
        
        Args:
            page: Page number
            page_size: Items per page
            search: Search term for email/phone
            is_active: Filter by active status
            is_staff: Filter by staff status
            
        Returns:
            Dictionary with paginated user list
        """
        try:
            queryset = User.objects.all().order_by('-date_joined')
            
            # Apply filters
            if search:
                queryset = queryset.filter(
                    models.Q(primary_email__icontains=search) |
                    models.Q(primary_phone__icontains=search)
                )
            
            if is_active is not None:
                queryset = queryset.filter(is_active=is_active)
                
            if is_staff is not None:
                queryset = queryset.filter(is_staff=is_staff)
            
            # Pagination
            total_count = queryset.count()
            start = (page - 1) * page_size
            end = start + page_size
            users = queryset[start:end]
            
            users_data = [
                {
                    'user_id': str(user.user_id),
                    'primary_email': user.primary_email,
                    'primary_phone': user.primary_phone,
                    'is_active': user.is_active,
                    'is_staff': user.is_staff,
                    'email_verified': user.email_verified,
                    'phone_verified': user.phone_verified,
                    'date_joined': user.date_joined.isoformat(),
                    'last_login': user.last_login.isoformat() if user.last_login else None
                }
                for user in users
            ]
            
            self.audit_log(
                event_type="ADMIN_USERS_LISTED",
                details={
                    "admin_user_id": str(self.user.user_id),
                    "filters": {
                        "search": search,
                        "is_active": is_active,
                        "is_staff": is_staff
                    }
                }
            )
            
            return self.success_response(
                data={
                    'users': users_data,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total_count': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size
                    }
                }
            )
            
        except Exception as e:
            return self.handle_exception(e, "admin user list")
    
    @transaction.atomic
    def update_user_status(self, user_id: str, is_active: bool = None, 
                          is_staff: bool = None) -> Dict:
        """
        Update user status flags.
        
        Args:
            user_id: UUID of the user
            is_active: New active status
            is_staff: New staff status
            
        Returns:
            Dictionary with update result
        """
        try:
            user = self.get_object_or_404(User, user_id=user_id)
            
            # Prevent self-deactivation
            if str(user.user_id) == str(self.user.user_id) and is_active is False:
                raise CustomAPIException("Cannot deactivate your own account")
            
            # Prevent removing own staff status
            if str(user.user_id) == str(self.user.user_id) and is_staff is False:
                raise CustomAPIException("Cannot remove your own staff status")
            
            changes = {}
            if is_active is not None and user.is_active != is_active:
                user.is_active = is_active
                changes['is_active'] = is_active
                
            if is_staff is not None and user.is_staff != is_staff:
                user.is_staff = is_staff
                changes['is_staff'] = is_staff
            
            if changes:
                user.save(update_fields=list(changes.keys()))
                
                self.audit_log(
                    event_type="ADMIN_USER_STATUS_UPDATED",
                    details={
                        "target_user_id": str(user_id),
                        "admin_user_id": str(self.user.user_id),
                        "changes": changes
                    }
                )
            
            return self.success_response(
                data={'user_id': str(user_id), 'changes': changes},
                message="User status updated successfully"
            )
            
        except Exception as e:
            return self.handle_exception(e, "admin user status update")
    
    @transaction.atomic
    def assign_user_role(self, user_id: str, profile_id: str, metadata: Dict = None) -> Dict:
        """
        Assign a role to a user.
        
        Args:
            user_id: UUID of the user
            profile_id: UUID of the account role/profile
            metadata: Optional metadata for the role assignment
            
        Returns:
            Dictionary with assignment result
        """
        try:
            user = self.get_object_or_404(User, user_id=user_id)
            profile = self.get_object_or_404(AccountRole, profile_id=profile_id)
            
            # Check if role already exists
            existing_role = UserRole.objects.filter(user=user, profile=profile).first()
            if existing_role:
                if existing_role.status == "ACTIVE":
                    raise CustomAPIException("User already has this role")
                else:
                    # Reactivate existing role
                    existing_role.status = "ACTIVE"
                    existing_role.granted_at = timezone.now()
                    existing_role.metadata = metadata or {}
                    existing_role.save()
                    role_id = existing_role.user_role_id
            else:
                # Create new role assignment
                user_role = UserRole.objects.create(
                    user=user,
                    profile=profile,
                    status="ACTIVE",
                    metadata=metadata or {}
                )
                role_id = user_role.user_role_id
            
            self.audit_log(
                event_type="ADMIN_USER_ROLE_ASSIGNED",
                details={
                    "target_user_id": str(user_id),
                    "admin_user_id": str(self.user.user_id),
                    "profile_id": str(profile_id),
                    "profile_name": profile.profile_name,
                    "role_id": str(role_id)
                }
            )
            
            return self.success_response(
                data={
                    'user_id': str(user_id),
                    'role_id': str(role_id),
                    'profile_name': profile.profile_name
                },
                message="Role assigned successfully"
            )
            
        except Exception as e:
            return self.handle_exception(e, "admin role assignment")
    
    @transaction.atomic
    def revoke_user_role(self, user_id: str, role_id: str) -> Dict:
        """
        Revoke a role from a user.
        
        Args:
            user_id: UUID of the user
            role_id: UUID of the user role to revoke
            
        Returns:
            Dictionary with revocation result
        """
        try:
            user = self.get_object_or_404(User, user_id=user_id)
            user_role = self.get_object_or_404(
                UserRole, 
                user_role_id=role_id, 
                user=user
            )
            
            # Prevent removing own admin roles if user is staff
            if (str(user.user_id) == str(self.user.user_id) and 
                user_role.profile.profile_type in ['ADMIN', 'SUPER_ADMIN']):
                raise CustomAPIException("Cannot revoke your own admin role")
            
            user_role.status = "REVOKED"
            user_role.save(update_fields=['status', 'updated_at'])
            
            self.audit_log(
                event_type="ADMIN_USER_ROLE_REVOKED",
                details={
                    "target_user_id": str(user_id),
                    "admin_user_id": str(self.user.user_id),
                    "role_id": str(role_id),
                    "profile_name": user_role.profile.profile_name
                }
            )
            
            return self.success_response(
                data={
                    'user_id': str(user_id),
                    'role_id': str(role_id)
                },
                message="Role revoked successfully"
            )
            
        except Exception as e:
            return self.handle_exception(e, "admin role revocation")
    
    def get_available_roles(self) -> Dict:
        """
        Get list of available roles that can be assigned.
        
        Returns:
            Dictionary with available roles
        """
        try:
            roles = AccountRole.objects.filter(is_active=True).order_by('profile_name')
            
            roles_data = [
                {
                    'profile_id': str(role.profile_id),
                    'profile_name': role.profile_name,
                    'profile_type': role.profile_type,
                    'description': role.description,
                    'permissions': role.permissions
                }
                for role in roles
            ]
            
            return self.success_response(
                data={'roles': roles_data}
            )
            
        except Exception as e:
            return self.handle_exception(e, "available roles retrieval")
    
    @transaction.atomic
    def start_impersonation(self, target_user_id: str) -> Dict:
        """
        Start impersonating another user.
        
        Args:
            target_user_id: UUID of the user to impersonate
            
        Returns:
            Dictionary with impersonation session details
        """
        try:
            target_user = self.get_object_or_404(User, user_id=target_user_id)
            
            # Prevent impersonating other staff users
            if target_user.is_staff:
                raise CustomAPIException("Cannot impersonate staff users")
            
            # Prevent self-impersonation
            if str(target_user.user_id) == str(self.user.user_id):
                raise CustomAPIException("Cannot impersonate yourself")
            
            # Create impersonation session
            from apps.accounts.models.user_activity import UserActivity
            
            session = UserActivity.objects.create(
                user=target_user,
                activity_type="IMPERSONATION_STARTED",
                description=f"Impersonation started by {self.user.primary_email}",
                ip_address=self.get_client_ip(),
                user_agent=self.get_user_agent(),
                metadata={
                    'impersonator_id': str(self.user.user_id),
                    'impersonator_email': self.user.primary_email,
                    'session_type': 'impersonation'
                }
            )
            
            self.audit_log(
                event_type="ADMIN_IMPERSONATION_STARTED",
                details={
                    "target_user_id": str(target_user_id),
                    "admin_user_id": str(self.user.user_id),
                    "session_id": str(session.activity_id)
                }
            )
            
            return self.success_response(
                data={
                    'session_id': str(session.activity_id),
                    'target_user_id': str(target_user_id),
                    'target_email': target_user.primary_email,
                    'started_at': session.created_at.isoformat()
                },
                message="Impersonation session started"
            )
            
        except Exception as e:
            return self.handle_exception(e, "impersonation start")
    
    @transaction.atomic
    def stop_impersonation(self, session_id: str) -> Dict:
        """
        Stop an impersonation session.
        
        Args:
            session_id: UUID of the impersonation session
            
        Returns:
            Dictionary with session termination result
        """
        try:
            from apps.accounts.models.user_activity import UserActivity
            
            session = self.get_object_or_404(
                UserActivity, 
                activity_id=session_id,
                activity_type="IMPERSONATION_STARTED"
            )
            
            # Verify the session belongs to current admin
            if session.metadata.get('impersonator_id') != str(self.user.user_id):
                raise CustomAPIException("Unauthorized to stop this session")
            
            # Create session end record
            UserActivity.objects.create(
                user=session.user,
                activity_type="IMPERSONATION_ENDED",
                description=f"Impersonation ended by {self.user.primary_email}",
                ip_address=self.get_client_ip(),
                user_agent=self.get_user_agent(),
                metadata={
                    'impersonator_id': str(self.user.user_id),
                    'impersonator_email': self.user.primary_email,
                    'original_session_id': str(session_id),
                    'duration_seconds': (timezone.now() - session.created_at).total_seconds()
                }
            )
            
            self.audit_log(
                event_type="ADMIN_IMPERSONATION_ENDED",
                details={
                    "target_user_id": str(session.user.user_id),
                    "admin_user_id": str(self.user.user_id),
                    "session_id": str(session_id),
                    "duration_seconds": (timezone.now() - session.created_at).total_seconds()
                }
            )
            
            return self.success_response(
                data={
                    'session_id': str(session_id),
                    'ended_at': timezone.now().isoformat()
                },
                message="Impersonation session ended"
            )
            
        except Exception as e:
            return self.handle_exception(e, "impersonation stop")
