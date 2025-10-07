# ======================================================
# Django Configuration Settings
# Environment: Configured via .env file + Environment Variables
# Using BOTH python-dotenv & python-decouple
# ======================================================

import os
from pathlib import Path

import redis
from corsheaders.defaults import default_headers
from decouple import Csv, config
from dotenv import load_dotenv

from .base import *

# =====================
# 1. LOAD ENV FILE FIRST
# =====================
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")  # Loads .env into os.environ (dotenv)

# =====================
# 2. ENVIRONMENT CONFIG
# =====================
ENVIRONMENT = config("SET_ENV", default="local_host")
SET_ENV = ENVIRONMENT  # Required for payment gateway modules (paymob_pixel_requests.py, paymob_requests.py)
DEBUG = config("DJANGO_DEBUG", default=False, cast=bool)
SECRET_KEY = config("DJANGO_SECRET_KEY", default=os.getenv("DJANGO_SECRET_KEY"))

# =====================
# 3. SECURITY SETTINGS
# =====================
ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", default="*", cast=Csv())
CSRF_TRUSTED_ORIGINS = config("DJANGO_CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
# CORS_ALLOWED_ORIGINS = config(
#     "DJANGO_CORS_ALLOWED_ORIGINS",
#     default="http://localhost:5000,http://127.0.0.1:5000",
#     cast=Csv(),
# )
CORS_ALLOW_ALL_ORIGINS = True 
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = list(default_headers) + ['x-lat', 'x-long', 'x-device', 'x-browser', 'x-os']

if not DEBUG:
    SECURE_HSTS_SECONDS = 31536000
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# =====================
# 4. APPLICATION URLs
# =====================
SITE_URL = config("DJANGO_SITE_URL", default="http://localhost:8000")
ADMIN_URL = config("DJANGO_ADMIN_URL", default="http://127.0.0.1:8000")
USER_URL = config("DJANGO_USER_URL", default="http://localhost:8000")

# =====================
# 5. DATABASE CONFIG
# =====================
if config("DJANGO_DB_NAME", default="") != "":
    DATABASES = {
        "default": {
            "ENGINE": config(
                "DJANGO_DB_ENGINE", default="django.db.backends.postgresql_psycopg2"
            ),
            "NAME": config("DJANGO_DB_NAME"),
            "USER": config("DJANGO_DB_USER"),
            "PASSWORD": config("DJANGO_DB_PASSWORD"),
            "HOST": config("DJANGO_DB_HOST", default="db"),
            "PORT": config("DJANGO_DB_PORT", default=5432, cast=int),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
            "OPTIONS": {"timeout": 20},
        }
    }

# =====================
# 6. REDIS CONFIGURATION
# =====================
REDIS_HOST = config("DJANGO_REDIS_HOST", default="redis")
REDIS_PORT = config("DJANGO_REDIS_PORT", default=6379, cast=int)
REDIS_DB = config("DJANGO_REDIS_DB", default=0, cast=int)
REDIS_URL = config("DJANGO_REDIS_URL", default=f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}")
REDIS_CLIENT = redis.StrictRedis.from_url(REDIS_URL)

# =====================
# 7. EMAIL CONFIGURATION
# =====================
EMAIL_BACKEND = config(
    "DJANGO_EMAIL_BACKEND", default="django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_USE_SSL = config("DJANGO_EMAIL_USE_SSL", default=False, cast=bool)
EMAIL_HOST = config("DJANGO_EMAIL_HOST", default="mailhog")
EMAIL_PORT = config("DJANGO_EMAIL_PORT", default=1025, cast=int)
EMAIL_HOST_USER = config("DJANGO_EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("DJANGO_EMAIL_HOST_PASSWORD", default="")
ADMIN_EMAIL = config("DJANGO_ADMIN_EMAIL", default="admin@admin.com")
SERVER_EMAIL = config("SERVER_EMAIL", default=ADMIN_EMAIL)

# =====================
# 8. AUTHENTICATION BACKENDS
# =====================
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",  # Django's default auth backend
    "allauth.account.auth_backends.AuthenticationBackend",  # django-allauth backend
]

# =====================
# 9. DJANGO-ALLAUTH CONFIGURATION
# =====================
# django-allauth settings (updated to use new settings format)
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'
ACCOUNT_LOGIN_METHODS = {'email'}  # Replaces ACCOUNT_AUTHENTICATION_METHOD = 'email'
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']  # Replaces ACCOUNT_EMAIL_REQUIRED = True and ACCOUNT_USERNAME_REQUIRED = False
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_CONFIRMATION_EXPIRE_DAYS = 3
ACCOUNT_EMAIL_CONFIRMATION_AUTHENTICATED_REDIRECT_URL = '/'
ACCOUNT_EMAIL_CONFIRMATION_ANONYMOUS_REDIRECT_URL = '/'

# Custom field mappings for our User model
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_USER_MODEL_EMAIL_FIELD = 'primary_email'
ACCOUNT_EMAIL_SUBJECT_PREFIX = '[Partment] '

# Social account settings
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_REQUIRED = True
SOCIALACCOUNT_EMAIL_VERIFICATION = 'mandatory'

# Google OAuth (django-allauth)
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': [
            'profile',
            'email',
        ],
        'AUTH_PARAMS': {
            'access_type': 'online',
        },
        'APP': {
            'client_id': config("DJANGO_GOOGLE_OAUTH_CLIENT_ID", default=""),
            'secret': config("DJANGO_GOOGLE_OAUTH_CLIENT_SECRET", default=""),
            'key': ''
        }
    },
    'facebook': {
        'METHOD': 'oauth2',
        'SCOPE': ['email', 'public_profile'],
        'AUTH_PARAMS': {'auth_type': 'reauthenticate'},
        'INIT_PARAMS': {'cookie': True},
        'FIELDS': [
            'id',
            'email',
            'name',
            'first_name',
            'last_name',
            'verified',
        ],
        'EXCHANGE_TOKEN': True,
        'LOCALE_FUNC': lambda request: 'en_US',
        'VERIFIED_EMAIL': False,
        'VERSION': 'v13.0',
        'APP': {
            'client_id': config("DJANGO_FACEBOOK_OAUTH_CLIENT_ID", default=""),
            'secret': config("DJANGO_FACEBOOK_OAUTH_CLIENT_SECRET", default=""),
            'key': ''
        }
    }
}

# Google OAuth Callback URL for local testing (v3 API - Backend controlled)
GOOGLE_OAUTH_CALLBACK_URL = config("GOOGLE_OAUTH_CALLBACK_URL", default="http://localhost:8000/api/v3/accounts/auth/oauth/google/callback/")

# OAuth Environment Variables (for direct access)
DJANGO_GOOGLE_OAUTH_CLIENT_ID = config("DJANGO_GOOGLE_OAUTH_CLIENT_ID", default="")
DJANGO_GOOGLE_OAUTH_CLIENT_SECRET = config("DJANGO_GOOGLE_OAUTH_CLIENT_SECRET", default="")
DJANGO_FACEBOOK_OAUTH_CLIENT_ID = config("DJANGO_FACEBOOK_OAUTH_CLIENT_ID", default="")
DJANGO_FACEBOOK_OAUTH_CLIENT_SECRET = config("DJANGO_FACEBOOK_OAUTH_CLIENT_SECRET", default="")

# =====================
# 10. ENCRYPTION & API KEYS
# =====================
FERNET_KEY = config("DJANGO_FERNET_KEY")
API_SECRET = config("DJANGO_API_SECRET", default="")
# SITE_ID is required for django-allauth
SITE_ID = 1

# =====================
# 11. THIRD-PARTY INTEGRATIONS
# =====================
# HubSpot
HUBSPOT_ACCESS_TOKEN = config("DJANGO_HUBSPOT_ACCESS_TOKEN", default="")

# Hostify
HOSTIFY_BASE_URL = config("DJANGO_HOSTIFY_BASE_URL", default="https://api-rms.hostify.com")
HOSTIFY_SITE_ID = config("DJANGO_HOSTIFY_SITE_ID", default="")

# Hostfully
HOSTFULLY_ENABLED = config("DJANGO_HOSTFULLY_ENABLED", default=True, cast=bool)
HOSTFULLY_CONFIG = {
    "enabled": HOSTFULLY_ENABLED,
    "api_key": config("DJANGO_HOSTFULLY_API_KEY", default=""),
    "agency_uid": config("DJANGO_HOSTFULLY_AGENCY_UID", default=""),
    "api_base_url": config(
        "DJANGO_HOSTFULLY_API_BASE_URL", default="https://sandbox.hostfully.com/api/v3.2/"
    ),
    "timeout": 30,
}

# =====================
# 12. CELERY CONFIGURATION
# =====================
CELERY_BROKER_URL = config(
    "DJANGO_CELERY_BROKER_URL", default=f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"
)
CELERY_RESULT_BACKEND = config(
    "DJANGO_CELERY_RESULT_BACKEND", default=f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"
)

# =====================
# 13. LOGGING OVERRIDES
# =====================
DISABLE_CLOUDWATCH_LOGGING = config(
    "DISABLE_CLOUDWATCH_LOGGING", default=False, cast=bool
)
if DISABLE_CLOUDWATCH_LOGGING:
    if "cloudwatch" in LOGGING.get("handlers", {}):
        LOGGING["handlers"].pop("cloudwatch")
    for logger in LOGGING.get("loggers", {}).values():
        if "cloudwatch" in logger.get("handlers", []):
            logger["handlers"].remove("cloudwatch")

# =====================
# 14. DRF SETTINGS
# =====================
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "oauth2_provider.contrib.rest_framework.OAuth2Authentication",
        "apps.accounts.authentication.CustomJWTAuthentication",  # Use custom JWT auth
    ),
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "1000/hour",
        "password_reset": "5/hour",  # Strict limit for password reset
        "password_reset_confirm": "10/hour",  # Slightly higher for confirm
    },
}

# =====================
# 15. FRONTEND CONFIGURATION
# =====================
# Frontend URL for OAuth and other redirects
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:5000")

# =====================
# 16. STORAGE CONFIGURATION (Local vs S3)
# =====================
# Toggle to use S3 (production/staging) or local filesystem (development)
USE_S3 = config("USE_S3", default=False, cast=bool)

# Shared file upload limits
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB default
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB

# Base AWS config (used only if USE_S3 is True)
AWS_ACCESS_KEY_ID = config("AWS_ACCESS_KEY_ID", default=None)
AWS_SECRET_ACCESS_KEY = config("AWS_SECRET_ACCESS_KEY", default=None)
AWS_S3_REGION_NAME = config("AWS_S3_REGION_NAME", default="us-east-1")
AWS_STORAGE_BUCKET_NAME = config("AWS_STORAGE_BUCKET_NAME", default=None)
AWS_S3_ENDPOINT_URL = config("AWS_S3_ENDPOINT_URL", default=None)

# =====================
# 17. ENVIRONMENT-SPECIFIC OVERRIDES
# =====================
if ENVIRONMENT == "production":
    DEBUG = False
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True
elif ENVIRONMENT == "staging":
    DEBUG = True
    CSRF_COOKIE_SECURE = True
else:
    INSTALLED_APPS += ["debug_toolbar"]
    MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]
    INTERNAL_IPS = ["127.0.0.1"]
    
    # Development storage: default to local filesystem unless USE_S3 is enabled
    if USE_S3:
        # Use django-storages S3 backend in dev only if explicitly enabled
        DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
        # Sane defaults for dev when pointing to real S3 or a custom endpoint (e.g., MinIO)
        AWS_S3_FILE_OVERWRITE = False
        AWS_DEFAULT_ACL = None
        AWS_S3_CUSTOM_DOMAIN = None
        # If a custom endpoint is provided (e.g., MinIO), allow path-style addressing
        if AWS_S3_ENDPOINT_URL:
            AWS_S3_ADDRESSING_STYLE = 'path'
            AWS_S3_SIGNATURE_VERSION = 's3v4'
            AWS_QUERYSTRING_AUTH = True
    else:
        # Local filesystem storage
        MEDIA_URL = "/media/"
        MEDIA_ROOT = BASE_DIR / "media"
