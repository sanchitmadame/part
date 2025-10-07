# =============================================
# Django Staging Environment Configuration
# =============================================

from .base import *
from .secret import secret
from corsheaders.defaults import default_headers

# Environment Setup
SET_ENV = 'stag'
secret_data = secret(SET_ENV)
DEBUG = True
ALLOWED_HOSTS = ['*']

# =====================
# SECURITY SETTINGS
# =====================
SECRET_KEY = secret_data['SECRET_KEY_STG']
CORS_ORIGIN_ALLOW_ALL = True
CORS_ALLOW_HEADERS = list(default_headers) + ['x-lat', 'x-long', 'x-device', 'x-browser', 'x-os']
USE_X_FORWARDED_HOST = True
CSRF_TRUSTED_ORIGINS = [
    "https://devapi.partment.co",
    "https://stagingapi.partment.co",
]

# =====================
# URL CONFIGURATION
# =====================
ADMIN_URL = "https://stagingadmin.partment.co"
SITE_URL = "https://stagingfront.partment.co"
USER_URL = "https://stagingfront.partment.co"

# =====================
# DATABASE CONFIG
# =====================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql_psycopg2',
        'NAME': secret_data['DATABASE_NAME_STG'],
        'USER': secret_data['DATABASE_USER_STG'],
        'PASSWORD': secret_data['DATABASE_PASSWORD_STG'],
        'HOST': secret_data['HOST_STG'],
        'PORT': secret_data['PORT_STG']
    }
}

# =====================
# REST FRAMEWORK
# =====================
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "oauth2_provider.contrib.rest_framework.OAuth2Authentication",
        # 'rest_framework_simplejwt.authentication.JWTAuthentication',
        "apps.accounts.authentication.CustomJWTAuthentication",
    ),
}

# =====================
# ENCRYPTION & API KEYS
# =====================
FERNET_KEY = secret_data['FERNET_KEY_STG']
API_SECRET = secret_data['API_SECRET_STG']
SITE_ID = secret_data['SITE_ID_STG']

# =====================
# EMAIL CONFIGURATION
# =====================
EMAIL_BACKEND = secret_data['EMAIL_BACKEND_STG']
EMAIL_HOST = secret_data['EMAIL_HOST_STG']
EMAIL_HOST_USER = secret_data['EMAIL_HOST_USER_STG']
EMAIL_HOST_PASSWORD = secret_data['EMAIL_HOST_PASSWORD_STG']
EMAIL_PORT = secret_data['EMAIL_PORT_STG']
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = secret_data['DEFAULT_FROM_EMAIL_STG']
ADMIN_EMAIL = secret_data['ADMIN_EMAIL']

# =====================
# AWS CONFIGURATION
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
# AUTHENTICATION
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
# APPLICATION ASSETS
# =====================
ICONS = {
    'bedroom': 'Bedroom_icon_zqmTXRH.png',
    'bathroom': 'Bathroom_icon_vkY5fH1.png'
}

# =====================
# HOSTFULLY INTEGRATION
# =====================
HOSTFULLY_CONFIG = {
    'api_base_url': secret_data['HOSTFULLY_BASE_URL'],
    'api_key': secret_data['HOSTFULLY_API_KEY'],
    'agency_uid': secret_data['HOSTFULLY_AGENCY_UID'],
}

# =====================
# CACHING
# =====================
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': secret_data['REDIS_URL'],
        'TIMEOUT': 3600
    }
}
