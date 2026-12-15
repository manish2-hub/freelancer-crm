"""
FreelancerCRM - Professional Business Management System
Settings Configuration
"""

from urllib.parse import unquote, urlparse
from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-this-in-production-xyz123')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=lambda v: [s.strip() for s in v.split(',') if s.strip()])

DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
]

THIRD_PARTY_APPS = [
    'crispy_forms',
    'crispy_bootstrap5',
    'widget_tweaks',
    'django_extensions',
    'simple_history',
    'import_export',
    'rest_framework',
    'corsheaders',
    'django_filters',
    'rest_framework_simplejwt',
]

LOCAL_APPS = [
    'apps.authentication',
    'apps.dashboard',
    'apps.clients',
    'apps.leads',
    'apps.projects',
    'apps.payments',
    'apps.maintenance',
    'apps.expenses',
    'apps.tasks',
    'apps.documents',
    'apps.notes',
    'apps.reports',
    'apps.infra',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.dashboard.context_processors.global_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

_db_engine = config('DB_ENGINE', default='').strip().lower()
_db_url = config('DATABASE_URL', default='').strip()
_db_name = config('DB_NAME', default='').strip()

if _db_engine == 'mysql' or (_db_engine == '' and _db_url.startswith('mysql')):
    if _db_url.startswith('mysql'):
        _parsed = urlparse(_db_url)
        _name = unquote(_parsed.path.lstrip('/')) or (_db_name or 'freelancer_crm_db')
        _user = unquote(_parsed.username or config('DB_USER', default=''))
        _password = unquote(_parsed.password or config('DB_PASSWORD', default=''))
        _host = _parsed.hostname or config('DB_HOST', default='127.0.0.1')
        _port = str(_parsed.port or config('DB_PORT', default='3306'))
    else:
        _name = _db_name or 'freelancer_crm_db'
        _user = config('DB_USER', default='crm_user')
        _password = config('DB_PASSWORD', default='')
        _host = config('DB_HOST', default='127.0.0.1')
        _port = str(config('DB_PORT', default='3306'))

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': _name,
            'USER': _user,
            'PASSWORD': _password,
            'HOST': _host,
            'PORT': _port,
            'OPTIONS': {
                'charset': 'utf8mb4',
                'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Auth
LOGIN_URL = '/auth/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/auth/login/'

# Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'

# Email
EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='FreelancerCRM <noreply@example.com>')

# Session
SESSION_COOKIE_AGE = 86400 * 7  # 7 days
SESSION_SAVE_EVERY_REQUEST = True

# File Upload
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# ───────── Vault / Alerts / Celery / Drive (all configured via .env) ─────────
VAULT_KEYS = config('VAULT_KEYS', default='', cast=lambda v: [k.strip() for k in v.split(',') if k.strip()])
ALERT_EMAILS = config('ALERT_EMAILS', default='', cast=lambda v: [e.strip() for e in v.split(',') if e.strip()])
WHATSAPP_TOKEN = config('WHATSAPP_TOKEN', default='')
WHATSAPP_PHONE_ID = config('WHATSAPP_PHONE_ID', default='')
WHATSAPP_TO = config('WHATSAPP_TO', default='')          # e.g. 919876543210
GDRIVE_SERVICE_ACCOUNT_FILE = config('GDRIVE_SERVICE_ACCOUNT_FILE', default='')
GDRIVE_FOLDER_ID = config('GDRIVE_FOLDER_ID', default='')

CELERY_BROKER_URL = config('CELERY_BROKER_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default=CELERY_BROKER_URL)
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_ALWAYS_EAGER = config('CELERY_TASK_ALWAYS_EAGER', default=False, cast=bool)
from celery.schedules import crontab  # noqa: E402
CELERY_BEAT_SCHEDULE = {
    'check-all-sites-every-15-min': {'task': 'apps.infra.tasks.check_all_sites', 'schedule': crontab(minute='*/15')},
    'expiry-alerts-daily-9am': {'task': 'apps.infra.tasks.expiry_alerts', 'schedule': crontab(hour=9, minute=0)},
}

# Currency
CURRENCY_SYMBOL = '₹'
CURRENCY_CODE = 'INR'

# Business Info (customize in .env)
BUSINESS_NAME = config('BUSINESS_NAME', default='Your Freelance Business')
BUSINESS_EMAIL = config('BUSINESS_EMAIL', default='admin@example.com')
BUSINESS_PHONE = config('BUSINESS_PHONE', default='+91 9999999999')
BUSINESS_ADDRESS = config('BUSINESS_ADDRESS', default='India')