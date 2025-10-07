"""
Profile service for user profiles, roles, and personas business logic.
"""
import logging

logger = logging.getLogger(__name__)


class ProfileService:
    """
    Service class for handling profile management business logic.
    """
    
    @staticmethod
    def assign_user_role(user, account_role_id, metadata=None):
        """
        Assign a role to a user.
        
        Args:
            user: User object
            account_role_id: UUID of the AccountRole to assign
            metadata: Optional metadata for the role assignment
            
        Returns:
            Dictionary with assignment result
        """
        try:
            from django.shortcuts import get_object_or_404
            from apps.reference.models import AccountRole
            from apps.accounts.models.user_role import UserRole
            from django.utils import timezone
            
            account_role = get_object_or_404(AccountRole, account_role_id=account_role_id)
            
            # Check if user already has this role
            existing_role = UserRole.objects.filter(user=user, profile=account_role)
            
            if existing_role.exists():
                # Reactivate existing role
                user_role = existing_role.first()
                user_role.status = "ACTIVE"
                user_role.last_active = timezone.now()
                if metadata:
                    user_role.metadata = metadata
                user_role.save()
            else:
                # Create new role assignment
                user_role = UserRole.objects.create(
                    user=user,
                    profile=account_role,
                    status="ACTIVE",
                    last_active=timezone.now(),
                    metadata=metadata or {}
                )
            
            return {
                "success": True,
                "message": "Role assigned successfully",
                "profile_id": str(account_role.account_role_id),
                "profile_name": account_role.display_name,
                "persona_name": account_role.persona.display_name,
                "user_role_id": str(user_role.user_role_id)
            }
            
        except Exception as e:
            logger.error(f"Error assigning role to user {user.user_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
 