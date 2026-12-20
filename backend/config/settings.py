"""Django settings. Everything comes from environment variables (see .env.example).

The application refuses to start when the login is not fully configured, so that an omission never
opens the catalog to any account (research R2).
"""

from pathlib import Path

import environ
from celery.schedules import crontab
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()


def _required(name):
    value = env.str(name, default="").strip()
    if not value:
        raise ImproperlyConfigured(f"Defina a variável de ambiente {name}.")
    return value


def _lowercase_list(name):
    return [item.strip().lower() for item in env.list(name, default=[]) if item.strip()]


# --- Core -----------------------------------------------------------------------------------

DEBUG = env.bool("DJANGO_DEBUG", default=False)
SECRET_KEY = _required("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])
# Public address: absolute links in e-mails, OIDC redirect and CSRF origin.
APP_BASE_URL = _required("APP_BASE_URL").rstrip("/")

INSTALLED_APPS = [
    "config.apps.EmergencyAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "apps.accounts",
    "apps.ideas",
    "apps.attachments",
    "apps.ai_evaluation",
    "apps.community",
    "apps.curation",
    "apps.dashboard",
    "apps.notifications",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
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

DATABASES = {"default": env.db("DATABASE_URL")}

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Fortaleza"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

# --- Privacy --------------------------------------------------------------------------------

PRIVACY_CONTACT = env.str("PRIVACY_CONTACT", default="").strip()
if not DEBUG and not PRIVACY_CONTACT:
    raise ImproperlyConfigured("Defina a variável de ambiente PRIVACY_CONTACT.")
ACCESS_REFUSAL_RETENTION_DAYS = env.int("ACCESS_REFUSAL_RETENTION_DAYS", default=90)

# --- Login (OIDC, research R2) --------------------------------------------------------------

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["apps.accounts.oidc.InstitutionalAccountBackend"]

OIDC_PROVIDER = env.str("OIDC_PROVIDER", default="").strip().lower()
OIDC_ALLOWED_DOMAINS = _lowercase_list("OIDC_ALLOWED_DOMAINS")
if not OIDC_ALLOWED_DOMAINS:
    raise ImproperlyConfigured("Defina a variável de ambiente OIDC_ALLOWED_DOMAINS.")
OIDC_RP_CLIENT_ID = _required("OIDC_RP_CLIENT_ID")
OIDC_RP_CLIENT_SECRET = _required("OIDC_RP_CLIENT_SECRET")

if OIDC_PROVIDER == "keycloak":
    OIDC_ISSUERS = [_required("OIDC_ISSUER")]
    OIDC_OP_AUTHORIZATION_ENDPOINT = _required("OIDC_OP_AUTHORIZATION_ENDPOINT")
    OIDC_OP_TOKEN_ENDPOINT = _required("OIDC_OP_TOKEN_ENDPOINT")
    OIDC_OP_JWKS_ENDPOINT = _required("OIDC_OP_JWKS_ENDPOINT")
elif OIDC_PROVIDER == "google":
    # Fixed on purpose: Google addresses must never be combined with the Keycloak rules.
    OIDC_ISSUERS = ["https://accounts.google.com", "accounts.google.com"]
    OIDC_OP_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
    OIDC_OP_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"  # noqa: S105 - an address
    OIDC_OP_JWKS_ENDPOINT = "https://www.googleapis.com/oauth2/v3/certs"
else:
    raise ImproperlyConfigured(
        "Defina a variável de ambiente OIDC_PROVIDER como 'keycloak' ou 'google'."
    )

OIDC_OP_USER_ENDPOINT = ""  # demanded by the library; claims come from the ID token only
OIDC_RP_SIGN_ALGO = "RS256"
OIDC_RP_SCOPES = "openid email profile"
OIDC_USE_PKCE = True
OIDC_TIMEOUT = 10
LOGIN_REDIRECT_URL = "/"
LOGIN_URL = "/oidc/authenticate/"

LAB_INITIAL_MEMBERS = _lowercase_list("LAB_INITIAL_MEMBERS")
EMERGENCY_ADMIN_USERS = _lowercase_list("EMERGENCY_ADMIN_USERS")

# --- Session, cookies and CSRF (FR-009) -----------------------------------------------------

SESSION_MAX_HOURS = env.int("SESSION_MAX_HOURS", default=8)
SESSION_COOKIE_AGE = SESSION_MAX_HOURS * 3600
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
CSRF_TRUSTED_ORIGINS = [APP_BASE_URL]

# --- API ------------------------------------------------------------------------------------

NINJA_PAGINATION_PER_PAGE = 20
NINJA_PAGINATION_MAX_LIMIT = 100

# --- Attachments ----------------------------------------------------------------------------

ATTACHMENT_MAX_COUNT = env.int("ATTACHMENT_MAX_COUNT", default=5)
ATTACHMENT_MAX_MB = env.int("ATTACHMENT_MAX_MB", default=20)
ATTACHMENT_MAX_VIDEO_MB = env.int("ATTACHMENT_MAX_VIDEO_MB", default=200)
ATTACHMENT_ACCEPTED_TYPES = [
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
    "video/mp4",
    "video/webm",
    "video/quicktime",
]
DATA_UPLOAD_MAX_MEMORY_SIZE = env.int("DATA_UPLOAD_MAX_MEMORY_SIZE", default=10 * 1024 * 1024)
FILE_UPLOAD_MAX_MEMORY_SIZE = env.int("FILE_UPLOAD_MAX_MEMORY_SIZE", default=10 * 1024 * 1024)

STORAGES = {
    "default": {"BACKEND": "storages.backends.s3.S3Storage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
AWS_S3_ENDPOINT_URL = env.str("AWS_S3_ENDPOINT_URL", default=None)
AWS_ACCESS_KEY_ID = env.str("AWS_ACCESS_KEY_ID", default=None)
AWS_SECRET_ACCESS_KEY = env.str("AWS_SECRET_ACCESS_KEY", default=None)
AWS_STORAGE_BUCKET_NAME = env.str("AWS_STORAGE_BUCKET_NAME", default=None)
AWS_DEFAULT_ACL = None

# --- E-mail ---------------------------------------------------------------------------------

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": env.str("EMAIL_HOST", default="localhost"),
            "port": env.int("EMAIL_PORT", default=25),
            "username": env.str("EMAIL_HOST_USER", default=""),
            "password": env.str("EMAIL_HOST_PASSWORD", default=""),
            "use_tls": env.bool("EMAIL_USE_TLS", default=False),
            "timeout": 10,
        },
    },
}
EMAIL_FROM = env.str("EMAIL_FROM", default="catalogo-inovacao@localhost")
DEFAULT_FROM_EMAIL = EMAIL_FROM
EMAIL_MAX_ATTEMPTS = env.int("EMAIL_MAX_ATTEMPTS", default=10)
EMAIL_RETENTION_DAYS = env.int("EMAIL_RETENTION_DAYS", default=90)

# --- AI (only through the LiteLLM, research R4) ---------------------------------------------

AI_ENABLED = env.bool("AI_ENABLED", default=False)
AI_PROVIDER_NOTICE = env.str("AI_PROVIDER_NOTICE", default="").strip()
if AI_ENABLED and not AI_PROVIDER_NOTICE:
    raise ImproperlyConfigured("Com AI_ENABLED=true, defina a variável AI_PROVIDER_NOTICE.")
LITELLM_BASE_URL = env.str("LITELLM_BASE_URL", default="")
LITELLM_API_KEY = env.str("LITELLM_API_KEY", default="")
AI_MODEL = env.str("AI_MODEL", default="")
AI_STRUCTURED_OUTPUTS = env.bool("AI_STRUCTURED_OUTPUTS", default=True)
AI_SUPPORTS_VISION = env.bool("AI_SUPPORTS_VISION", default=False)
AI_TEMPERATURE = env.float("AI_TEMPERATURE", default=0.2)
AI_TIMEOUT_SECONDS = env.int("AI_TIMEOUT_SECONDS", default=120)
AI_MAX_ATTEMPTS = env.int("AI_MAX_ATTEMPTS", default=5)
AI_MAX_TIMEOUT_CYCLES = env.int("AI_MAX_TIMEOUT_CYCLES", default=3)
AI_RETRY_BACKOFF_MAX_SECONDS = env.int("AI_RETRY_BACKOFF_MAX_SECONDS", default=300)
AI_STALE_MINUTES = env.int("AI_STALE_MINUTES", default=10)
AI_PDF_MAX_CHARS = env.int("AI_PDF_MAX_CHARS", default=20000)
if AI_STALE_MINUTES * 60 <= max(AI_TIMEOUT_SECONDS, AI_RETRY_BACKOFF_MAX_SECONDS):
    raise ImproperlyConfigured(
        "AI_STALE_MINUTES deve ser maior que AI_TIMEOUT_SECONDS e AI_RETRY_BACKOFF_MAX_SECONDS."
    )

# --- Celery (research R3) -------------------------------------------------------------------

CELERY_BROKER_URL = env.str("REDIS_URL", default="redis://localhost:6379/0")
CELERY_TASK_IGNORE_RESULT = True
CELERY_TASK_ACKS_LATE = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
# A dead broker must not hold the user's request: the outbox job recovers what is not queued.
CELERY_BROKER_TRANSPORT_OPTIONS = {"socket_connect_timeout": 2, "socket_timeout": 5}
CELERY_TASK_ROUTES = {"apps.ai_evaluation.tasks.*": {"queue": "ai"}}
# The code directory is read-only for the container user; losing this file is harmless.
CELERY_BEAT_SCHEDULE_FILENAME = "/tmp/celerybeat-schedule"  # noqa: S108
CELERY_BEAT_SCHEDULE = {
    "resend-notifications": {
        "task": "apps.notifications.tasks.resend_pending_notifications",
        "schedule": 60,
    },
    "resume-ai-evaluations": {
        "task": "apps.ai_evaluation.tasks.resume_stalled_evaluations",
        "schedule": 60,
    },
    "apply-retention": {
        "task": "apps.notifications.tasks.apply_retention",
        "schedule": crontab(hour=3, minute=0),
    },
    "delete-orphan-files": {
        "task": "apps.attachments.tasks.delete_orphan_files",
        "schedule": crontab(hour=3, minute=30),
    },
}

# --- Logging (FR-104): see config/logging.py ------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"privacy": {"()": "config.logging.PrivacyFilter"}},
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["privacy"],
            "formatter": "plain",
        },
        "null": {"class": "logging.NullHandler"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    # Replace Django's own handlers, so that every record goes through the filter above.
    "loggers": {
        "django": {"handlers": [], "level": "INFO", "propagate": True},
        "django.server": {"handlers": [], "level": "INFO", "propagate": True},
        "django.db.backends": {"level": "WARNING"},  # never SQL with its parameters
        # Its messages quote the answers of the AI, already formatted, so no filter can clean them.
        "agno": {"handlers": ["null"], "level": "WARNING", "propagate": False},
    },
}
