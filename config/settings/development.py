from .base import *

DEBUG = True
ALLOWED_HOSTS = ['*']

# Django Debug Toolbar (optional)
INTERNAL_IPS = ['127.0.0.1']

# Simplified email in dev
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
