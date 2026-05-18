"""
Django settings for the project.

All environment-sensitive values come from environment variables, with safe
fallbacks for local development. See README.md for the full list of variables.

Reference: https://docs.djangoproject.com/en/5.2/topics/settings/
"""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MEDIA_ROOT = os.path.join(BASE_DIR, "media")
MEDIA_URL = "/media/"

os.environ["LANG"] = "en_US.UTF-8"


# --- Security --------------------------------------------------------------

# SECURITY WARNING: keep the secret key used in production secret!
# In production set DJANGO_SECRET_KEY in the environment. The fallback is only
# acceptable for local development and CI.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "dev-only-not-secret-replace-me-in-production-via-env-var",
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"

# When DEBUG is on we accept any host; in prod the operator must list them.
ALLOWED_HOSTS = (
    os.environ.get("ALLOWED_HOSTS", "*" if DEBUG else "").split(",")
    if os.environ.get("ALLOWED_HOSTS") or DEBUG
    else []
)

# Optional environment tag shown in the admin header (e.g. "(staging)").
ENVIRONMENT_LABEL = os.environ.get("ENVIRONMENT_LABEL", "")

# Django 4+ requires CSRF_TRUSTED_ORIGINS for any non-standard scheme/port.
# Provide it as a comma-separated list of full origins (with scheme).
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()
]


# --- Apps ------------------------------------------------------------------

INSTALLED_APPS = (
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "import_export",
    "rangefilter",
    "simple_history",
    "django_admin_listfilter_dropdown",
    "cadastro",
    "storages",
)

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
]

ROOT_URLCONF = "pyigreja.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, "templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "pyigreja.wsgi.application"


# --- Database --------------------------------------------------------------

# When DB_HOST is set we use Postgres (production / staging via tunnel).
# Otherwise fall back to a local SQLite file for quick experimentation.
if os.environ.get("DB_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "app"),
            "USER": os.environ.get("DB_USER"),
            "PASSWORD": os.environ.get("DB_PASSWORD"),
            "HOST": os.environ.get("DB_HOST"),
            "PORT": os.environ.get("DB_PORT", "5432"),
            "CONN_MAX_AGE": 60,
            "TEST": {
                "NAME": os.environ.get("DB_TEST_NAME", "app_test"),
            },
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.path.join(BASE_DIR, "db.sqlite3"),
        }
    }


# --- Internationalization --------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

LANGUAGE_CODE = os.environ.get("LANGUAGE_CODE", "pt-BR")
TIME_ZONE = os.environ.get("TIME_ZONE", "America/Sao_Paulo")
USE_I18N = True
USE_TZ = True


# --- Static / media --------------------------------------------------------

STATIC_URL = "/static/"
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
LOGIN_URL = "/admin/"

# Optional S3 storage for media (PDFs, uploaded files). When USE_S3_MEDIA=1 the
# project uses django-storages + boto3 with signed URLs (private bucket).
# Credentials come from the EC2 instance IAM role in production, or from
# AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY when running locally.
if os.environ.get("USE_S3_MEDIA") == "1":
    AWS_STORAGE_BUCKET_NAME = os.environ["AWS_STORAGE_BUCKET_NAME"]
    AWS_S3_REGION_NAME = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
    AWS_S3_SIGNATURE_VERSION = "s3v4"
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = True     # signed URLs (private bucket)
    AWS_QUERYSTRING_EXPIRE = 3600   # 1 hour
    AWS_S3_ENDPOINT_URL = f"https://s3.{AWS_S3_REGION_NAME}.amazonaws.com"
    AWS_S3_ADDRESSING_STYLE = "virtual"
    MEDIA_URL = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.{AWS_S3_REGION_NAME}.amazonaws.com/"
    # Django 4.2+ requires the STORAGES dict (the old DEFAULT_FILE_STORAGE
    # setting is silently ignored on Dj5).
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }
