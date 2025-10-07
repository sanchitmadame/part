from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.accounts.models import User, AuthenticationMethod
from apps.accounts.models.twofa import TwoFactorMethod
from apps.accounts.models.pin import UserPIN
from apps.accounts.services.two_factor_service import TwoFactorService

class AuthManagementStatusView(APIView):
    """
    Get combined authentication management status for the authenticated user.
    
    This endpoint aggregates authentication information from multiple services
    to provide a unified view of the user's authentication settings.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        user = request.user
        
        # Collect status from different authentication components
        response_data = {
            "password": self._get_password_status(user),
            "authenticator_app": self._get_authenticator_app_status(user),
            "pin": self._get_pin_status(user),
            "sms_verification": self._get_sms_status(user)
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
    
    def _get_password_status(self, user):
        """Get password status information."""
        try:
            # Get the password authentication method
            auth_methods = AuthenticationMethod.objects.filter(
                user=user,
                is_enabled=True
            )
            
            # Find password auth method
            password_method = None
            for method in auth_methods:
                if method.auth_method.auth_type == 'PASSWORD':
                    password_method = method
                    break
            
            # If no password is set (e.g., user registered via Google Sign-In)
            if not password_method:
                return {
                    "is_set": False,
                    "last_changed": None,
                    "strength": None
                }
            
            # Password exists
            return {
                "is_set": True,
                "last_changed": password_method.last_used_at or password_method.created_at,
                "strength": "strong"  # TODO: Implement actual password strength calculation
            }
            
        except Exception as e:
            # Log the error but return a default response
            print(f"Error getting password status: {str(e)}")
            return {
                "is_set": False,
                "last_changed": None,
                "strength": None
            }
    
    def _get_authenticator_app_status(self, user):
        """Get authenticator app status."""
        try:
            # Instead of using TwoFAService directly, check if TOTP is enabled
            totp_enabled = TwoFactorMethod.objects.filter(
                user=user, 
                method="TOTP", 
                enabled=True
            ).exists()
            
            # Default app name as mentioned in requirements
            app_name = "Google Authenticator"
            
            return {
                "is_active": totp_enabled,
                "app_name": app_name
            }
        except Exception as e:
            # Log the error but return a default response
            print(f"Error getting authenticator app status: {str(e)}")
            return {
                "is_active": False,
                "app_name": "Google Authenticator"  # Default
            }
    
    def _get_pin_status(self, user):
        """Get PIN status information."""
        try:
            pin = UserPIN.objects.filter(user=user).first()
            
            if pin:
                return {
                    "is_set": True,
                    "set_at": pin.created_at
                }
            
            return {
                "is_set": False,
                "set_at": None
            }
        except Exception as e:
            # Log the error but return a default response
            print(f"Error getting PIN status: {str(e)}")
            return {
                "is_set": False,
                "set_at": None
            }
    
    def _get_sms_status(self, user):
        """Get SMS/WhatsApp verification status."""
        try:
            # Check if user has SMS 2FA enabled
            sms_method = TwoFactorMethod.objects.filter(
                user=user, 
                method="SMS", 
                enabled=True
            ).exists()
            
            return {
                "is_enabled": sms_method,
                "phone_number": user.primary_phone if sms_method else None
            }
        except Exception as e:
            # Log the error but return a default response
            print(f"Error getting SMS status: {str(e)}")
            return {
                "is_enabled": False,
                "phone_number": None
            } 