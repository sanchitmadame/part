from django.utils import timezone
from apps.accounts.models.user_role import UserRole
import logging

logger = logging.getLogger(__name__)

class ActivityTrackingService:
    @staticmethod
    def update_role_activity(user, profile_id=None):
        """
        Update last_active timestamp for user role.
        
        If profile_id is None, updates the user's current active profile.
        
        Args:
            user: User object
            profile_id: Optional profile ID to update. If not provided, uses user's last_active_profile
            
        Returns:
            bool: True if update succeeded, False otherwise
        """
        try:
            if not profile_id and hasattr(user, 'last_active_profile'):
                profile_id = user.last_active_profile
                
            if profile_id and user.is_authenticated:
                updated = UserRole.objects.filter(
                    user=user,
                    profile__account_role_id=profile_id,
                    status="ACTIVE"
                ).update(last_active=timezone.now())
                
                return updated > 0
            return False
        except Exception as e:
            logger.error(f"Error updating role activity: {str(e)}", exc_info=True)
            return False 