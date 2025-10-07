# Import registration views
from apps.accounts.views.registration_views import (
    SignUpView,
    EmailVerificationView,
)

# Import authentication views
from apps.accounts.views.auth_views import (
    CustomTokenObtainPairView,
    RevokeTokenView,
    LogoutView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    APIKeyListCreateView,
    APIKeyDetailView,
    UserPasswordView,
)

# Import profile views
from apps.accounts.views.profile_views import (
    PersonaSwitchView,
    UserPermissionsView,
    ImpersonationStatusView,
    MeView,
)

# Import session views
from apps.accounts.views.session_views import (
    SessionListView,
    SessionDeleteView,
    SessionLogoutAllView,
    UntrustDeviceView,
    TrustDeviceView,
)

# Import OAuth views
from apps.accounts.views.oauth_views import (
    SocialLoginCallbackView,
    oauth_initiate,
    oauth_providers_status,
    oauth_disconnect,
)

__all__ = [
    # Registration views
    'SignUpView',
    'EmailVerificationView',
    
    # Authentication views
    'CustomTokenObtainPairView',
    'RevokeTokenView',
    'LogoutView',
    'PasswordResetRequestView',
    'PasswordResetConfirmView',
    'APIKeyListCreateView',
    'APIKeyDetailView',
    'UserPasswordView',
    
    # Profile views
    'PersonaSwitchView',
    'UserPermissionsView',
    'ImpersonationStatusView',
    'MeView',
    
    # Session views
    'SessionListView',
    'SessionDeleteView',
    'SessionLogoutAllView',
    'UntrustDeviceView',
    'TrustDeviceView',
    
    # OAuth views
    'SocialLoginCallbackView',
    'oauth_initiate',
    'oauth_providers_status',
    'oauth_disconnect',

]