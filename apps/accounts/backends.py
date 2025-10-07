from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.hashers import check_password

from apps.accounts.models import User
from apps.accounts.models.auth_method import AuthenticationMethod


class AuthenticationUserBackend(BaseBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        email = username or kwargs.get("primary_email")
        if not email or not password:
            return None
            
        try:
            user = User.objects.get(primary_email=email)
            
            # Check password using AuthenticationMethod
            try:
                auth_method = AuthenticationMethod.objects.get(
                    user=user,
                    auth_method__auth_type='PASSWORD',
                    is_enabled=True
                )
                if check_password(password, auth_method.password_hash) and user.is_active:
                    return user
            except AuthenticationMethod.DoesNotExist:
                return None
                
        except User.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

    def user_can_authenticate(self, user):
        """
        Reject users with is_active=False. Custom user models that don't have
        that attribute are allowed.
        """
        is_active = getattr(user, 'is_active', None)
        return is_active or is_active is None
