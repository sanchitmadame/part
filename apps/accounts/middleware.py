import logging

logger = logging.getLogger(__name__)

class PersonaActivityMiddleware:
    """
    Middleware to automatically update the last_active timestamp
    for the current user's active profile/role.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        
    def __call__(self, request):
        # Process the request first
        response = self.get_response(request)
        
        # After response is generated, update activity timestamp
        # Only do this for authenticated users
        try:
            if hasattr(request, 'user') and request.user.is_authenticated:
                # Import here to avoid circular imports
                from apps.accounts.services.activity_service import ActivityTrackingService
                ActivityTrackingService.update_role_activity(request.user)
        except Exception as e:
            # Log error but don't interrupt response flow
            logger.error(f"Error in PersonaActivityMiddleware: {str(e)}", exc_info=True)
                
        return response 