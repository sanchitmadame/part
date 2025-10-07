# ======================================================
# Production Configuration for Partment.co
# Environment: Production (prod)
# ======================================================

from .base import *
from .secret import secret
from corsheaders.defaults import default_headers

# Load production secrets
secret_data = secret('prod')

# =====================
# 1. CORE SETTINGS
# =====================

SET_ENV = 'prod'
DEBUG = False
ALLOWED_HOSTS = ['*']
SECRET_KEY = secret_data['SECRET_KEY_PROD']

# =====================
# 2. SECURITY SETTINGS
# =====================

CORS_ORIGIN_ALLOW_ALL = False
CORS_ALLOW_HEADERS = list(default_headers) + ['x-lat', 'x-long', 'x-device', 'x-browser', 'x-os']
USE_X_FORWARDED_HOST = True
CSRF_TRUSTED_ORIGINS = [
    "https://api.partment.co",
    "https://stagingapi.partment.co",
]

# =====================
# 3. URL CONFIGURATION
# =====================

ADMIN_URL = "https://admin.partment.co"
SITE_URL = "https://partment.co"
USER_URL = "https://partment.co"

# =====================
# 4. DATABASE CONFIG
# =====================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql_psycopg2',
        'NAME': secret_data['DATABASE_NAME_PROD'], 
        'USER': secret_data['DATABASE_USER_PROD'],
        'PASSWORD': secret_data['DATABASE_PASSWORD_PROD'],
        'HOST': secret_data['HOST_PROD'],
        'PORT': secret_data['PORT_PROD']
    }
}

# =====================
# 5. REST FRAMEWORK
# =====================

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "oauth2_provider.contrib.rest_framework.OAuth2Authentication",
        # 'rest_framework_simplejwt.authentication.JWTAuthentication',
        "apps.accounts.authentication.CustomJWTAuthentication",
    ),
}

# =====================
# 6. ENCRYPTION & KEYS
# =====================

FERNET_KEY = secret_data['FERNET_KEY_PROD']
API_SECRET = secret_data['API_SECRET_PROD']
SITE_ID = secret_data['SITE_ID_PROD']

# =====================
# 7. EMAIL CONFIGURATION
# =====================

EMAIL_BACKEND = secret_data['EMAIL_BACKEND_PROD']
EMAIL_HOST = secret_data['EMAIL_HOST_PROD']
EMAIL_HOST_USER = secret_data['EMAIL_HOST_USER_PROD']
EMAIL_HOST_PASSWORD = secret_data['EMAIL_HOST_PASSWORD_PROD']
EMAIL_PORT = secret_data['EMAIL_PORT_PROD']
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = secret_data['DEFAULT_FROM_EMAIL_PROD']
ADMIN_EMAIL = secret_data['ADMIN_EMAIL']

# =====================
# 8. THIRD-PARTY INTEGRATIONS
# =====================

# HubSpot CRM
HUBSPOT_ACCESS_TOKEN = secret_data['HUBSPOT_ACCESS_TOKEN']

# Hostfully PMS
HOSTFULLY_CONFIG = {
    'api_base_url': secret_data['HOSTFULLY_BASE_URL'],
    'api_key': secret_data['HOSTFULLY_API_KEY'],
    'agency_uid': secret_data['HOSTFULLY_AGENCY_UID'],
}

# =====================
# 9. AWS CONFIGURATION
# =====================

AWS_ACCESS_KEY_ID = secret_data['AWS_ACCESS_KEY_ID']
AWS_SECRET_ACCESS_KEY = secret_data['AWS_SECRET_ACCESS_KEY']
AWS_STORAGE_BUCKET_NAME = secret_data['AWS_STORAGE_BUCKET_NAME']
AWS_S3_REGION_NAME = secret_data['AWS_S3_REGION_NAME']
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = None
AWS_S3_VERITY = True
DEFAULT_FILE_STORAGE = secret_data['DEFAULT_FILE_STORAGE']
CLOUDFRONT_DOMAIN = secret_data['CLOUDFRONT_DOMAIN']
CLOUDFRONT_ID = secret_data['CLOUDFRONT_ID']
AWS_S3_CUSTOM_DOMAIN = secret_data['AWS_S3_CUSTOM_DOMAIN']

# =====================
# 10. AUTHENTICATION
# =====================

AUTHENTICATION_BACKENDS = (
    'apps.accounts.backends.AuthenticationUserBackend',
    'social_core.backends.google.GoogleOAuth2',
    'social_core.backends.facebook.FacebookAppOAuth2',
    'social_core.backends.facebook.FacebookOAuth2',
    'drf_social_oauth2.backends.DjangoOAuth2',
    'django.contrib.auth.backends.ModelBackend',
)

# =====================
# 11. APPLICATION ASSETS
# =====================

ICONS = {
    'bedroom': 'Bedroom_icon_BipQpMn.png',
    'bathroom': 'Bathroom_icon_Yqe1mBE.png'
}

# =====================
# 12. CACHING
# =====================

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': secret_data['REDIS_URL'],
        'TIMEOUT': 3600
    }
}