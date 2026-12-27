"""
Django settings for the Student Smart Budget Manager project.

Values that change between a laptop and a real server are read from environment
variables. The defaults are meant for local development only.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


def env_list(name):
    """Read a comma-separated environment variable as a list."""
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]


BASE_DIR = Path(__file__).resolve().parent.parent


# --- Core -------------------------------------------------------------------

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

# This key is public because it is part of the code, so it is only for local
# development. A real server must have its own key in DJANGO_SECRET_KEY.
LOCAL_KEY = "django-insecure-$0b#4a&c8*kn8dc5i-yx97h9ob3eca2hf+6ln_kapxi+uuhpm^"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", LOCAL_KEY)
if not DEBUG and SECRET_KEY == LOCAL_KEY:
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY to a new secret value.")

# Addresses of the real server, for example "name.pythonanywhere.com".
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")

# Addresses that may send forms, for example "https://site.netlify.app". This is
# needed when visitors reach the server through another address.
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_TRUSTED_ORIGINS")


# --- Applications -----------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Project apps
    "accounts",
    "transactions",
    "budgets",
    "dashboard",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Stops browsers and other servers from keeping copies of pages
    "config.middleware.PrivatePagesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# --- Database (SQLite, used only through the Django ORM) --------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Authentication ---------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:home"
LOGOUT_REDIRECT_URL = "accounts:login"


# --- Language and time ------------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Nairobi"  # change this to your own time zone if needed
USE_I18N = True
USE_TZ = True


# --- Static files (CSS) -----------------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# The command "collectstatic" copies all CSS here for a real server.
STATIC_ROOT = BASE_DIR / "staticfiles"


# --- Security for a real server (HTTPS) -------------------------------------
# The hosting service redirects http:// to https:// (see docs/DEPLOYMENT.md).

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# --- Student Smart Budget Manager options -----------------------------------

# Shown in front of every amount, for example "$", "KSh " or "£".
CURRENCY_SYMBOL = "$"

# A budget shows a warning once this percentage of it has been spent.
BUDGET_WARNING_PERCENT = 80
