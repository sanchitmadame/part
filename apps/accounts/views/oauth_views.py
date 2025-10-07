"""
OAuth authentication views using django-allauth for Google and Facebook.
"""
import json
import base64

from django.shortcuts import redirect
from django.contrib.auth import login
from django.http import JsonResponse, HttpResponseRedirect
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.jwt_settings import DynamicRefreshToken

from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.facebook.views import FacebookOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from allauth.socialaccount.providers.oauth2.views import OAuth2LoginView, OAuth2CallbackView
from allauth.socialaccount.models import SocialAccount
from allauth.account.models import EmailAddress

from apps.accounts.models import User
from apps.accounts.services.oauth_service import OAuthService
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.custom_exception import CustomAPIException
from django.utils import timezone
import logging

# Initialize common helpers
custom_response = CustomResponse()
logger = logging.getLogger(__name__)


class SocialLoginCallbackView(View):
    """
    Handle OAuth callback directly from providers and complete user authentication.
    This view processes OAuth callbacks and returns JWT tokens directly.
    """
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)
    
    def get(self, request, *args, **kwargs):
        """
        Handle OAuth callback from provider (GET request with authorization code).
        This is the callback URL that OAuth providers redirect to.
        """
        try:
            # Get the authorization code from the callback
            code = request.GET.get('code')
            state = request.GET.get('state')
            error = request.GET.get('error')
            logger.debug("OAuth callback received: code_present=%s state_len=%s error=%s path=%s", bool(code), len(state) if state else 0, error, request.path)
            
            # If provider returned error, redirect to FE with error
            if error:
                # Attempt to extract redirect_url from state if present
                redirect_url = self._extract_redirect_url_from_state(state)
                logger.debug("OAuth error callback: redirect_url=%s", redirect_url)
                if redirect_url:
                    return HttpResponseRedirect(f"{redirect_url}?error=oauth_failed")
                return JsonResponse({
                    'success': False,
                    'error': f'OAuth error: {error}'
                }, status=400)
            
            if not code:
                redirect_url = self._extract_redirect_url_from_state(state)
                logger.warning("OAuth callback without code: redirect_url=%s", redirect_url)
                if redirect_url:
                    return HttpResponseRedirect(f"{redirect_url}?error=oauth_failed")
                return JsonResponse({
                    'success': False,
                    'error': 'Authorization code not received'
                }, status=400)
            
            # Determine provider from the callback URL or state
            provider = self._get_provider_from_request(request)
            if not provider:
                redirect_url = self._extract_redirect_url_from_state(state)
                logger.warning("OAuth provider not identified: redirect_url=%s", redirect_url)
                if redirect_url:
                    return HttpResponseRedirect(f"{redirect_url}?error=oauth_failed")
                return JsonResponse({
                    'success': False,
                    'error': 'Provider not identified'
                }, status=400)
            
            # Use OAuth service to complete authentication
            oauth_service = OAuthService(request)
            
            # Exchange authorization code for access token
            token_result = oauth_service._exchange_code_for_token(provider, code)
            if not token_result.get('success'):
                redirect_url = self._extract_redirect_url_from_state(state)
                logger.error("Token exchange failed: provider=%s redirect_url=%s error=%s", provider, redirect_url, token_result.get('error'))
                if redirect_url:
                    return HttpResponseRedirect(f"{redirect_url}?error=oauth_failed")
                return JsonResponse({
                    'success': False,
                    'error': token_result.get('error', 'Token exchange failed')
                }, status=400)
            
            access_token = token_result['access_token']
            
            # Authenticate user with the access token
            result = oauth_service.authenticate_oauth_user(provider, access_token)
            
            if not result.get('success'):
                redirect_url = self._extract_redirect_url_from_state(state)
                logger.error("OAuth user authentication failed: provider=%s redirect_url=%s error=%s", provider, redirect_url, result.get('error'))
                if redirect_url:
                    return HttpResponseRedirect(f"{redirect_url}?error=oauth_failed")
                return JsonResponse({
                    'success': False,
                    'error': result.get('error', 'OAuth authentication failed')
                }, status=400)
            
            # Get user data
            user_data = result['data']
            user = User.objects.get(user_id=user_data['user_id'])
            
            # Generate JWT tokens
            refresh = DynamicRefreshToken.for_user(user)
            refresh['user_id'] = str(user.user_id)
            refresh['primary_email'] = user.primary_email
            
            # Get user profile data in the same format as regular login
            oauth_service = OAuthService(request)
            profile_data = oauth_service.get_user_profile_data(user)
            
            #login-like response
            login_response = {
                'status': 'success',
                'code': 200,
                'message': f"{provider.title()} OAuth authentication successful",
                'data': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                    'user_id': str(user.user_id),
                    'primary_email': user.primary_email,
                    'active_profiles': profile_data.get('active_profiles', []),
                    'active_profile': profile_data.get('active_profile', {}),
                }
            }
            
            # Extract redirect_url from state and redirect with payload as query param
            redirect_url = self._extract_redirect_url_from_state(state)
            logger.debug("Final redirect to FE: redirect_url=%s", redirect_url)
            if redirect_url:
                final_url = self._build_redirect_with_payload(redirect_url, login_response)
                return HttpResponseRedirect(final_url)
            
            # Fallback: return JSON response if no redirect_url
            return JsonResponse(login_response)
            
        except Exception as e:
            # On exception, try to redirect with error to FE if possible
            state = request.GET.get('state')
            redirect_url = self._extract_redirect_url_from_state(state)
            logger.exception("OAuth callback exception: %s | redirect_url=%s", str(e), redirect_url)
            if redirect_url:
                return HttpResponseRedirect(f"{redirect_url}?error=oauth_failed")
            return JsonResponse({
                'success': False,
                'error': f'OAuth callback processing failed: {str(e)}'
            }, status=500)
    
    def _get_provider_from_request(self, request):
        """Extract provider from the request URL or parameters."""
        # Check URL path for provider indication
        path = request.path.lower()
        if 'google' in path:
            return 'google'
        elif 'facebook' in path:
            return 'facebook'
        
        # Check state parameter if available
        state = request.GET.get('state', '')
        if 'google' in state.lower():
            return 'google'
        elif 'facebook' in state.lower():
            return 'facebook'
        
        return None

    def _encode_base64url_json(self, data):
      
        json_str = json.dumps(data, separators=(',', ':'))
        b64 = base64.urlsafe_b64encode(json_str.encode()).decode().rstrip('=')
        return b64

    def _extract_redirect_url_from_state(self, state):
        """Decode base64url state JSON and return redirect_url if available."""
        if not state:
            return None
        try:
           
            # Pad base64 string if necessary
            padding = '=' * (-len(state) % 4)
            decoded = base64.urlsafe_b64decode(state + padding).decode()
            obj = json.loads(decoded)
            return obj.get('redirect_url')
        except Exception:
            return None

    def _build_redirect_with_payload(self, base_url, payload_dict):
        """Append base64url payload as a query param to the given URL safely."""
        try:
            from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
            payload = self._encode_base64url_json(payload_dict)
            parsed = urlparse(base_url)
            query = dict(parse_qsl(parsed.query, keep_blank_values=True))
            query['payload'] = payload
            new_query = urlencode(query)
            final_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))
            return final_url
        except Exception:
            # Conservative fallback
            payload = self._encode_base64url_json(payload_dict)
            sep = '&' if ('?' in base_url) else '?'
            return f"{base_url}{sep}payload={payload}"


@api_view(['POST'])
@permission_classes([AllowAny])
def oauth_initiate(request):
    """
    Initiate OAuth flow via POST.
    Expected JSON body:
      {
        "provider": "google"|"facebook",
        "redirect_url": "<frontend URL to redirect back with payload>"
      }
    Returns: { provider, state_id, auth_url, redirect_required }
    """
    try:
        provider = (request.data.get('provider') or '').lower()
        redirect_url = request.data.get('redirect_url')
        logger.debug("OAuth initiate: provider=%s redirect_url_present=%s", provider, bool(redirect_url))
        
        if provider not in ['google', 'facebook']:
            return custom_response.error_response(
                error_message="Provider must be 'google' or 'facebook'",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        if not redirect_url:
            return custom_response.error_response(
                error_message="redirect_url is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Build state as base64url JSON containing redirect_url and provider
     
        state_obj = {
            'redirect_url': redirect_url,
            'provider': provider,
            'ts': timezone.now().isoformat()
        }
        state_json = json.dumps(state_obj, separators=(',', ':'))
        state_id = base64.urlsafe_b64encode(state_json.encode()).decode().rstrip('=')
        
        # Generate OAuth authorization URL
        if provider == 'google':
            client_id = getattr(settings, 'DJANGO_GOOGLE_OAUTH_CLIENT_ID', '')
            callback_url = getattr(settings, 'GOOGLE_OAUTH_CALLBACK_URL', '')
            
            if not client_id:
                return custom_response.error_response(
                    error_message="Google OAuth client ID not configured",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            auth_url = (
                "https://accounts.google.com/o/oauth2/v2/auth"
                f"?response_type=code&client_id={client_id}"
                f"&redirect_uri={callback_url}"
                "&scope=openid%20email%20profile"
                f"&state={state_id}"
            )
            
            return custom_response.success_response(
                data={
                    'provider': provider,
                    'state_id': state_id,
                    'auth_url': auth_url,
                    'redirect_required': True,
                    'message': f"Redirecting to {provider.title()} OAuth consent screen"
                },
                message=f"{provider.title()} OAuth initiation successful"
            )
        else:  # facebook
            client_id = getattr(settings, 'DJANGO_FACEBOOK_OAUTH_CLIENT_ID', '')
            # Use backend callback like Google
            backend_base = getattr(settings, 'SITE_URL', '').rstrip('/')
            callback_url = f"{backend_base}/api/v3/accounts/auth/oauth/facebook/callback/"
            
            if not client_id:
                return custom_response.error_response(
                    error_message="Facebook OAuth client ID not configured",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            auth_url = (
                "https://www.facebook.com/v13.0/dialog/oauth"
                f"?client_id={client_id}"
                f"&redirect_uri={callback_url}"
                "&scope=email,public_profile"
                f"&state={state_id}"
            )
            
            return custom_response.success_response(
                data={
                    'provider': provider,
                    'state_id': state_id,
                    'auth_url': auth_url,
                    'redirect_required': True,
                    'message': f"Redirecting to {provider.title()} OAuth consent screen"
                },
                message=f"{provider.title()} OAuth initiation successful"
            )
    
    except Exception as e:
        return custom_response.error_response(
            error_message=f"OAuth initiation failed: {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) 


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def oauth_providers_status(request):
    """
    Get the status of OAuth providers for the authenticated user.
    Returns whether the user has successfully connected and used OAuth providers.
    """
    try:
        user = request.user
        
        # Check if user has connected OAuth providers via SocialAccount
        google_social = SocialAccount.objects.filter(
            user=user,
            provider='google'
        ).first()
        
        facebook_social = SocialAccount.objects.filter(
            user=user,
            provider='facebook'
        ).first()
        
        providers_status = {
            'google': {
                'enabled': bool(google_social),
                'email': user.primary_email if google_social else None
            },
            'facebook': {
                'enabled': bool(facebook_social),
                'email': user.primary_email if facebook_social else None
            }
        }
        
        return custom_response.success_response(
            data=providers_status,
            message="OAuth providers status retrieved successfully"
        )
        
    except Exception as e:
        return custom_response.error_response(
            error_message=f"Failed to get OAuth providers status: {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) 


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def oauth_disconnect(request):
    """
    Disconnect a linked social account for the authenticated user.
    Body: { "provider": "google"|"facebook" }
    """
    try:
        provider = (request.data.get('provider') or '').lower()
        if provider not in ['google', 'facebook']:
            return custom_response.error_response(
                error_message="Provider must be 'google' or 'facebook'",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        service = OAuthService(request=request, user=request.user)
        result = service.disconnect_social_account(request.user, provider)
        if not result.get('success'):
            return custom_response.error_response(
                error_message=result.get('error', 'Failed to disconnect'),
                status_code=status.HTTP_400_BAD_REQUEST
            )
        return custom_response.success_response(
            data={"provider": provider},
            message="Social account disconnected"
        )
    except Exception as e:
        return custom_response.error_response(
            error_message=f"Disconnect failed: {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) 


 