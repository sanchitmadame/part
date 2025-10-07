"""
Test Migration Settings

This settings file is used for testing data migration with dev server backup.
It configures a separate test database and disables token blacklist for testing.
"""

import os
from .base import *

# Test database configuration
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('TEST_DB_NAME', 'test_migration_db'),
        'USER': os.getenv('DJANGO_DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DJANGO_DB_PASSWORD', ''),
        'HOST': os.getenv('DJANGO_DB_HOST', 'localhost'),
        'PORT': os.getenv('DJANGO_DB_PORT', '5432'),
    }
}

# Disable token blacklist for testing
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'rest_framework_simplejwt.token_blacklist']

# Set environment for testing
ENVIRONMENT = 'testing'
DEBUG = True

# Disable some features for testing
CELERY_TASK_ALWAYS_EAGER = True  # Run tasks synchronously
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Logging for testing
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': 'migration_test.log',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
} 