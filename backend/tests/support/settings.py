"""Evaluates config/settings.py under a given environment, without touching django.conf."""

import os
import runpy
from pathlib import Path
from unittest import mock

SETTINGS_FILE = Path(__file__).resolve().parents[2] / "config" / "settings.py"

BASE_ENV = {
    "DJANGO_DEBUG": "true",
    "DJANGO_SECRET_KEY": "test",
    "APP_BASE_URL": "http://localhost:8080",
    "DATABASE_URL": "postgres://u:p@db/castanha",
    "OIDC_ALLOWED_DOMAINS": "tre-pi.example",
    "OIDC_RP_CLIENT_ID": "castanha",
    "OIDC_RP_CLIENT_SECRET": "secret",
    "OIDC_ISSUER": "https://sso.test/realms/TRE-PI",
    "OIDC_OP_AUTHORIZATION_ENDPOINT": "https://sso.test/auth",
    "OIDC_OP_TOKEN_ENDPOINT": "https://sso.test/token",
    "OIDC_OP_JWKS_ENDPOINT": "https://sso.test/certs",
    "OIDC_OP_END_SESSION_ENDPOINT": "https://sso.test/logout",
}


def load_settings(**env):
    """Overrides on top of BASE_ENV; a None value removes the variable."""
    merged = {k: v for k, v in (BASE_ENV | env).items() if v is not None}
    with mock.patch.dict(os.environ, merged, clear=True):
        return runpy.run_path(str(SETTINGS_FILE))
