from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.utils.timezone import now
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from datetime import timedelta

from apps.accounts.models import User
from apps.accounts.models.auth_method import AuthenticationMethod
from apps.common.helpers.custom_exception import CustomAPIException



def custom_authenticate(user_id, password):
    try:
        from apps.accounts.models import User #Local import for circular import error fix
        user = User.objects.get(user_id=user_id)
        
        auth_method = AuthenticationMethod.objects.get(
            user=user,
            auth_method__auth_type='PASSWORD',
            is_enabled=True
        )
        if not check_password(password, auth_method.password_hash):
            raise CustomAPIException("Invalid credentials", 400)
        return auth_method
    except (User.DoesNotExist, AuthenticationMethod.DoesNotExist):
        raise CustomAPIException("User not found", 400)


class CustomJWTAuthentication(JWTAuthentication):
    """
    Enhanced JWT authentication with user-specific policy validation and account lockout checking.
    
    This authentication class:
    1. Validates tokens against user-specific database session policies
    2. Checks for account lockout using user-specific lockout policies
    3. Provides comprehensive user validation
    4. Maintains backward compatibility with existing Redis lockout checking
    """
    
    def get_user(self, validated_token):
        """
        Authenticates users using the new accounts.User model with user-specific policy validation.
        """
        try:
            user_id = validated_token.get("user_id")
            email = validated_token.get("primary_email")
            
            if not user_id or not email:
                raise AuthenticationFailed("Token missing required claims", code="invalid_token")

            # Get user from database first (needed for user-specific settings)
            try:
                user = User.objects.get(user_id=user_id, primary_email=email)
            except User.DoesNotExist:
                raise AuthenticationFailed("User not found", code="user_not_found")
            
            if not user.is_active:
                raise AuthenticationFailed("User account is disabled", code="account_disabled")

            # Check for account lockout using user-specific policies
            try:
                from apps.accounts.services.user_security_policy_service import UserSecurityPolicyService
                
                # Get user-specific lockout settings
                user_settings = UserSecurityPolicyService.get_user_security_settings(user)
                lockout_duration = user_settings.lockout_duration_minutes
                
                # Check Redis for lockout (existing logic)
                lock_key = f"login:locked:{email}"
                if settings.REDIS_CLIENT.get(lock_key):
                    raise AuthenticationFailed(
                        f"Account locked due to multiple failed login attempts. Try again in {lockout_duration} minutes.", 
                        code="Account_Disabled"
                    )
                
            except AuthenticationFailed:
                raise  # Re-raise authentication failures
            except Exception:
                # Fallback to original lockout checking if new service fails
                lock_key = f"login:locked:{email}"
                try:
                    if settings.REDIS_CLIENT.get(lock_key):
                        raise AuthenticationFailed("Account locked due to multiple failed login attempts. Try again in 10 minutes.", code="Account_Disabled")
                except Exception:
                    from apps.accounts.models import UserAccountDisable
                    locked_entry = UserAccountDisable.objects.filter(
                        user=user,
                        disable_date=now().date()
                    ).exists()

                    if locked_entry:
                        raise AuthenticationFailed("Account locked due to multiple failed login attempts. Try again in 10 minutes.", code="Account_Disabled")

            # Validate token lifetime against user-specific session policy
            try:
                from apps.accounts.services.user_security_policy_service import UserSecurityPolicyService
                
                # Get user-specific session settings
                user_settings = UserSecurityPolicyService.get_user_security_settings(user)
                
                # Check if token is still valid according to user's current policy
                token_issued_at = validated_token.get('iat')
                if token_issued_at:
                    from datetime import datetime
                    token_age = now() - datetime.fromtimestamp(token_issued_at, tz=now().tzinfo)
                    max_age = timedelta(seconds=user_settings.access_token_lifetime_seconds)
                    
                    if token_age > max_age:
                        raise AuthenticationFailed("Token expired due to policy change", code="token_expired")
                
            except AuthenticationFailed:
                raise  # Re-raise authentication failures
            except Exception:
                # If we can't get the policy, fall back to standard validation
                pass

            return user
            
        except Exception as e:
            if isinstance(e, AuthenticationFailed):
                raise
            raise AuthenticationFailed(f"Authentication error: {str(e)}", code="auth_error")
