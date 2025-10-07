"""
OAuth authentication service using django-allauth for Google and Facebook.
"""

import logging
import uuid
from typing import Dict, Optional, Tuple

import requests
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialApp
from allauth.socialaccount.providers.facebook.views import FacebookOAuth2Adapter
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.managers.custom_managers import CustomUserManager
from apps.accounts.models import User
from apps.common.helpers.custom_exception import CustomAPIException
from apps.common.services.base_service import DomainService

logger = logging.getLogger(__name__)


class OAuthService(DomainService):
    """
    Service class for handling OAuth authentication business logic.
    """

    def __init__(self, request=None, user=None):
        super().__init__(request, user, User)

    def verify_oauth_token(self, provider: str, access_token: str) -> Tuple[bool, Dict]:
        """
        Verify OAuth token with the provider and return user info.

        Args:
            provider: OAuth provider ('google' or 'facebook')
            access_token: OAuth access token from provider

        Returns:
            Tuple of (is_valid: bool, user_info: dict)
        """
        try:
            if provider == "google":
                return self._verify_google_token(access_token)
            elif provider == "facebook":
                return self._verify_facebook_token(access_token)
            else:
                raise CustomAPIException(f"Unsupported OAuth provider: {provider}")

        except Exception as e:
            logger.error(f"Error verifying {provider} OAuth token: {str(e)}")
            return False, {}

    def _parse_boolean(self, value) -> bool:
        """
        Parse various boolean representations to Python boolean.
        Handles strings like 'true', 'false', '1', '0', etc.
        """
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ("true", "1", "yes", "on")
        if isinstance(value, (int, float)):
            return bool(value)
        return False

    def _verify_google_token(self, access_token: str) -> Tuple[bool, Dict]:
        """
        Verify Google OAuth token and return user info.
        """
        try:
            # Use Google's tokeninfo endpoint to verify the token
            import requests

            response = requests.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"access_token": access_token},
                timeout=10,
            )

            if response.status_code != 200:
                return False, {}

            data = response.json()

            # Extract user information
            user_info = {
                "email": data.get("email"),
                "name": data.get("name"),
                "first_name": data.get("given_name"),
                "last_name": data.get("family_name"),
                "picture": data.get("picture"),
                "provider_id": data.get("sub"),
                "email_verified": self._parse_boolean(
                    data.get("email_verified", False)
                ),
                "provider": "google",
            }

            # Check if we have essential information
            if not user_info["email"] or not user_info["provider_id"]:
                return False, {}

            return True, user_info

        except Exception as e:
            logger.error(f"Error verifying Google token: {str(e)}")
            return False, {}

    def _verify_facebook_token(self, access_token: str) -> Tuple[bool, Dict]:
        """
        Verify Facebook OAuth token and return user info.
        """
        try:
            import requests

            # Get user info from Facebook Graph API
            response = requests.get(
                "https://graph.facebook.com/me",
                params={
                    "access_token": access_token,
                    "fields": "id,name,email,first_name,last_name,picture",
                },
                timeout=10,
            )

            if response.status_code != 200:
                return False, {}

            data = response.json()

            # Extract user information
            user_info = {
                "email": data.get("email"),
                "name": data.get("name"),
                "first_name": data.get("first_name"),
                "last_name": data.get("last_name"),
                "picture": data.get("picture", {}).get("data", {}).get("url"),
                "provider_id": data.get("id"),
                "email_verified": self._parse_boolean(
                    True
                ),  # Facebook doesn't provide email verification status
                "provider": "facebook",
            }

            # Check if we have essential information
            if not user_info["email"] or not user_info["provider_id"]:
                return False, {}

            return True, user_info

        except Exception as e:
            logger.error(f"Error verifying Facebook token: {str(e)}")
            return False, {}

    def _exchange_code_for_token(self, provider: str, authorization_code: str) -> Dict:
        """
        Exchange authorization code for access token.

        Args:
            provider: OAuth provider ('google' or 'facebook')
            authorization_code: Authorization code from OAuth callback

        Returns:
            Dict with success status and access token or error
        """
        try:
            if provider == "google":
                return self._exchange_google_code_for_token(authorization_code)
            elif provider == "facebook":
                return self._exchange_facebook_code_for_token(authorization_code)
            else:
                return {"success": False, "error": f"Unsupported provider: {provider}"}

        except Exception as e:
            logger.error(f"Error exchanging code for token: {str(e)}")
            return {"success": False, "error": f"Token exchange failed: {str(e)}"}

    def _exchange_google_code_for_token(self, authorization_code: str) -> Dict:
        """Exchange Google authorization code for access token."""
        try:
            import requests

            # Get OAuth credentials from settings
            client_id = getattr(settings, "DJANGO_GOOGLE_OAUTH_CLIENT_ID", "")
            client_secret = getattr(settings, "DJANGO_GOOGLE_OAUTH_CLIENT_SECRET", "")
            redirect_uri = getattr(settings, "GOOGLE_OAUTH_CALLBACK_URL", "")

            if not client_id or not client_secret:
                return {
                    "success": False,
                    "error": "Google OAuth credentials not configured",
                }

            # Exchange authorization code for access token
            token_url = "https://oauth2.googleapis.com/token"
            token_data = {
                "code": authorization_code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            }

            response = requests.post(token_url, data=token_data, timeout=10)

            if response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Token exchange failed: {response.status_code} - {response.text}",
                }

            token_response = response.json()
            access_token = token_response.get("access_token")

            if not access_token:
                return {
                    "success": False,
                    "error": "Access token not received from Google",
                }

            return {"success": True, "access_token": access_token}

        except Exception as e:
            logger.error(f"Google token exchange error: {str(e)}")
            return {
                "success": False,
                "error": f"Google token exchange failed: {str(e)}",
            }

    def _exchange_facebook_code_for_token(self, authorization_code: str) -> Dict:
        """Exchange Facebook authorization code for access token."""
        try:
            # Get OAuth credentials from settings
            client_id = getattr(settings, "DJANGO_FACEBOOK_OAUTH_CLIENT_ID", "")
            client_secret = getattr(settings, "DJANGO_FACEBOOK_OAUTH_CLIENT_SECRET", "")
            # Use backend callback like Google
            backend_base = getattr(settings, "SITE_URL", "").rstrip("/")
            redirect_uri = (
                f"{backend_base}/api/v3/accounts/auth/oauth/facebook/callback/"
            )

            if not client_id or not client_secret:
                return {
                    "success": False,
                    "error": "Facebook OAuth credentials not configured",
                }

            # Exchange authorization code for access token
            token_url = "https://graph.facebook.com/v13.0/oauth/access_token"
            token_data = {
                "code": authorization_code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
            }

            response = requests.post(token_url, data=token_data, timeout=10)

            if response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Token exchange failed: {response.status_code} - {response.text}",
                }

            token_response = response.json()
            access_token = token_response.get("access_token")

            if not access_token:
                return {
                    "success": False,
                    "error": "Access token not received from Facebook",
                }

            return {"success": True, "access_token": access_token}

        except Exception as e:
            logger.error(f"Facebook token exchange error: {str(e)}")
            return {
                "success": False,
                "error": f"Facebook token exchange failed: {str(e)}",
            }

    @transaction.atomic
    def authenticate_oauth_user(self, provider: str, access_token: str) -> Dict:
        """
        Authenticate user with OAuth provider.

        Args:
            provider: OAuth provider ('google' or 'facebook')
            access_token: OAuth access token from provider

        Returns:
            Dictionary with authentication result and user data
        """
        try:
            # Verify the OAuth token
            is_valid, user_info = self.verify_oauth_token(provider, access_token)

            if not is_valid or not user_info:
                raise CustomAPIException("Invalid OAuth token")

            # Get or create user
            user, created = self._get_or_create_oauth_user(provider, user_info)

            if not user:
                raise CustomAPIException("Failed to create or retrieve user")

            # Create or update social account
            self._create_or_update_social_account(user, provider, user_info)

            # Update user's last login
            user.last_login = timezone.now()
            user.save()

            # Log the authentication event
            self.audit_log(
                event_type="OAUTH_LOGIN_SUCCESS"
                if not created
                else "OAUTH_SIGNUP_SUCCESS",
                details={
                    "user_id": str(user.user_id),
                    "provider": provider,
                    "email": user.primary_email,
                    "created": created,
                },
            )

            return {
                "success": True,
                "data": {
                    "user_id": str(user.user_id),
                    "email": user.primary_email,
                    "provider": provider,
                    "created": created,
                    "user_info": user_info,
                },
                "message": f"{provider.title()} OAuth authentication successful",
            }

        except Exception as e:
            logger.error(f"Error in OAuth authentication: {str(e)}")
            return {"success": False, "error": str(e)}

    def _get_or_create_oauth_user(
        self, provider: str, user_info: Dict
    ) -> Tuple[User, bool]:
        """
        Get existing user or create new user from OAuth info.

        Returns:
            Tuple of (user: User, created: bool)
        """
        email = user_info.get("email")
        if not email:
            return None, False

        # Try to find existing user
        try:
            user = User.objects.get(primary_email=email)
            return user, False
        except User.DoesNotExist:
            # Create new user
            try:
                unique_phone = f"+1{str(uuid.uuid4())[:10]}"

                user = User.objects.create(
                    primary_email=email,
                    primary_phone=unique_phone,
                    email_verified=user_info.get("email_verified", False),
                    is_active=True,
                    date_joined=timezone.now(),
                )

                logger.info(f"Created new user from {provider} OAuth: {email}")
                return user, True

            except Exception as e:
                logger.error(f"Error creating user from OAuth: {str(e)}")
                return None, False

    def _create_or_update_social_account(
        self, user: User, provider: str, user_info: Dict
    ):
        """
        Create or update social account for the user.
        """
        try:
            # Get or create social app
            social_app, created = SocialApp.objects.get_or_create(
                provider=provider,
                defaults={
                    "name": f"{provider.title()} OAuth",
                    "client_id": getattr(
                        settings,
                        f"SOCIALACCOUNT_PROVIDERS_{provider.upper()}_APP_CLIENT_ID",
                        "",
                    ),
                    "secret": getattr(
                        settings,
                        f"SOCIALACCOUNT_PROVIDERS_{provider.upper()}_APP_SECRET",
                        "",
                    ),
                },
            )

            # Get or create social account
            social_account, created = SocialAccount.objects.get_or_create(
                provider=provider,
                uid=user_info.get("provider_id"),
                defaults={"user": user, "extra_data": user_info},
            )

            if not created:
                # Update existing social account
                social_account.extra_data = user_info
                social_account.save()

            logger.info(
                f"Social account {'created' if created else 'updated'} for user {user.primary_email}"
            )

        except Exception as e:
            logger.error(f"Error creating/updating social account: {str(e)}")

    def get_user_social_accounts(self, user_id: str) -> Dict:
        """
        Get social accounts for a user.
        """
        try:
            user = User.objects.get(user_id=user_id)
            social_accounts = SocialAccount.objects.filter(user=user)

            accounts_data = []
            for account in social_accounts:
                accounts_data.append(
                    {
                        "provider": account.provider,
                        "uid": account.uid,
                        "date_joined": account.date_joined.isoformat()
                        if account.date_joined
                        else None,
                        "extra_data": account.extra_data,
                    }
                )

            return {
                "success": True,
                "data": {"social_accounts": accounts_data},
                "message": "Social accounts retrieved successfully",
            }

        except User.DoesNotExist:
            return {"success": False, "error": "User not found"}
        except Exception as e:
            logger.error(f"Error getting social accounts: {str(e)}")
            return {"success": False, "error": str(e)}

    def get_user_profile_data(self, user: User) -> Dict:
        """
        Get user profile data in the same format as regular login response.
        Returns the exact structure expected by the frontend.
        """
        try:
            from apps.accounts.models import ActiveProfile, UserRole

            # Get user roles with profiles and personas
            user_roles = (
                UserRole.objects.filter(user=user, status="ACTIVE")
                .select_related("profile__persona")
                .order_by("-updated_at")
            )

            all_profile_ids = []
            active_profile_data = {}

            if user_roles.exists():
                all_profile_ids = [str(ur.profile_id) for ur in user_roles]
                last_active = user_roles.first()

                active_profile_data = {
                    "id": str(last_active.profile_id),
                    "name": getattr(
                        last_active.profile, "display_name", "Unknown Profile"
                    ),
                    "persona": getattr(
                        last_active.profile.persona, "display_name", "Unknown Persona"
                    ),
                    "persona_id": str(
                        getattr(last_active.profile.persona, "persona_id", "")
                    )
                    or None,
                }
            else:
                # Fallback: ActiveProfile model
                active_profile = (
                    ActiveProfile.objects.filter(user=user)
                    .prefetch_related("persona", "profile")
                    .first()
                )

                if (
                    active_profile
                    and active_profile.persona.exists()
                    and active_profile.profile.exists()
                ):
                    persona = active_profile.persona.first()
                    profile = active_profile.profile.first()
                    active_profile_data = {
                        "id": str(profile.account_role_id),
                        "name": profile.display_name,
                        "persona": persona.display_name,
                        "persona_id": str(persona.persona_id),
                    }
                    all_profile_ids = [str(profile.account_role_id)]
                else:
                    active_profile_data = {
                        "id": None,
                        "name": "No Active Profile",
                        "persona": "No Persona Assigned",
                        "persona_id": None,
                    }

            return {
                "active_profiles": all_profile_ids,
                "active_profile": active_profile_data,
            }

        except Exception as e:
            logger.error(f"Error getting user profile data: {str(e)}")
            # Return default structure with null values
            return {
                "active_profiles": [],
                "active_profile": {
                    "id": None,
                    "name": "No Active Profile",
                    "persona": "No Persona Assigned",
                    "persona_id": None,
                },
            }

    def disconnect_social_account(self, user: User, provider: str) -> Dict:
        """Unlink a social account for the given user and provider.
        Safety checks:
        - provider in {google, facebook}
        - account exists for the user
        - user retains at least one authentication method after unlink
        """
        try:
            provider = (provider or "").lower()
            if provider not in {"google", "facebook"}:
                return {"success": False, "error": "Unsupported provider"}

            # Locate the social account for this user
            social = SocialAccount.objects.filter(user=user, provider=provider).first()
            if not social:
                return {
                    "success": False,
                    "error": "No linked account for this provider",
                }

            # Ensure user retains at least one way to sign in (email/password or other social)
            other_social_exists = (
                SocialAccount.objects.filter(user=user).exclude(id=social.id).exists()
            )
            has_password = bool(user.password and not user.password.startswith("!"))
            if not other_social_exists and not has_password:
                return {
                    "success": False,
                    "error": "Cannot disconnect the only authentication method",
                }

            social.delete()
            self.audit_log(
                event_type="OAUTH_DISCONNECT_SUCCESS",
                details={
                    "user_id": str(user.user_id),
                    "provider": provider,
                },
            )
            return {"success": True, "message": "Social account disconnected"}
        except Exception as e:
            logger.error(f"Error disconnecting social account: {str(e)}")
            return {"success": False, "error": str(e)}
