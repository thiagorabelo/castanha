"""Configuration from the environment (T010)."""

from pathlib import Path

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from config.celery import app
from tests.support.settings import load_settings

REQUIRED_FOR_LOGIN = (
    "OIDC_ALLOWED_DOMAINS",
    "OIDC_RP_CLIENT_ID",
    "OIDC_RP_CLIENT_SECRET",
    "OIDC_ISSUER",
    "OIDC_OP_AUTHORIZATION_ENDPOINT",
    "OIDC_OP_TOKEN_ENDPOINT",
    "OIDC_OP_JWKS_ENDPOINT",
    "OIDC_OP_END_SESSION_ENDPOINT",
)


def test_safe_defaults():
    settings = load_settings()
    assert settings["AI_ENABLED"] is False
    assert settings["EMERGENCY_ADMIN_USERS"] == []
    assert settings["ACCESS_REFUSAL_RETENTION_DAYS"] == 90
    assert settings["EMAIL_RETENTION_DAYS"] == 90
    assert settings["EMAIL_MAX_ATTEMPTS"] == 10
    assert settings["AI_MAX_TIMEOUT_CYCLES"] == 3
    assert settings["SESSION_MAX_HOURS"] == 8


def test_ai_provider_notice_is_required_only_with_ai_enabled():
    with pytest.raises(ImproperlyConfigured, match="AI_PROVIDER_NOTICE"):
        load_settings(AI_ENABLED="true")
    assert load_settings(AI_ENABLED="true", AI_PROVIDER_NOTICE="Provedor X")["AI_ENABLED"] is True


def test_privacy_contact_is_required_outside_development():
    production = {"DJANGO_DEBUG": "false", "APP_BASE_URL": "https://ideias.tre-pi.example"}
    with pytest.raises(ImproperlyConfigured, match="PRIVACY_CONTACT"):
        load_settings(**production)
    settings = load_settings(**production, PRIVACY_CONTACT="dpo@tre-pi.example")
    assert settings["SESSION_COOKIE_SECURE"] and settings["CSRF_COOKIE_SECURE"]


def test_session_cookie_is_protected():
    settings = load_settings()
    assert settings["SESSION_COOKIE_HTTPONLY"] is True
    assert settings["SESSION_COOKIE_SAMESITE"] == "Lax"


@pytest.mark.parametrize("name", REQUIRED_FOR_LOGIN)
@pytest.mark.parametrize("value", [None, "", " "])
def test_login_requires_domains_credentials_and_every_address(name, value):
    with pytest.raises(ImproperlyConfigured, match=name):
        load_settings(**{name: value})


@pytest.mark.parametrize("name", REQUIRED_FOR_LOGIN)
def test_a_leftover_provider_variable_does_not_replace_the_addresses(name):
    """OIDC_PROVIDER no longer exists; an old environment may still define it (ADR 0007)."""
    with pytest.raises(ImproperlyConfigured, match=name):
        load_settings(**{"OIDC_PROVIDER": "google", name: None})


def test_a_leftover_provider_variable_is_ignored():
    settings = load_settings(OIDC_PROVIDER="google")
    assert settings["OIDC_ISSUER"] == "https://sso.test/realms/TRE-PI"
    assert settings["OIDC_OP_AUTHORIZATION_ENDPOINT"] == "https://sso.test/auth"
    assert settings["OIDC_OP_TOKEN_ENDPOINT"] == "https://sso.test/token"
    assert settings["OIDC_OP_JWKS_ENDPOINT"] == "https://sso.test/certs"
    assert settings["OIDC_OP_END_SESSION_ENDPOINT"] == "https://sso.test/logout"


def test_emails_and_domains_are_lowercased():
    settings = load_settings(
        OIDC_ALLOWED_DOMAINS="TRE-PI.example, Outro.example",
        EMERGENCY_ADMIN_USERS="TI1@tre-pi.example",
        LAB_INITIAL_MEMBERS=" Lab1@TRE-PI.example ",
    )
    assert settings["OIDC_ALLOWED_DOMAINS"] == ["tre-pi.example", "outro.example"]
    assert settings["EMERGENCY_ADMIN_USERS"] == ["ti1@tre-pi.example"]
    assert settings["LAB_INITIAL_MEMBERS"] == ["lab1@tre-pi.example"]


@pytest.mark.parametrize(
    "env",
    [
        {"AI_STALE_MINUTES": "2", "AI_TIMEOUT_SECONDS": "120"},
        {"AI_STALE_MINUTES": "5", "AI_RETRY_BACKOFF_MAX_SECONDS": "300"},
    ],
)
def test_stale_window_must_exceed_timeout_and_backoff(env):
    with pytest.raises(ImproperlyConfigured, match="AI_STALE_MINUTES"):
        load_settings(**env)


def test_ai_tasks_go_to_their_own_queue():
    def queue_of(task):
        return app.amqp.router.route({}, task)["queue"].name

    assert queue_of("apps.ai_evaluation.tasks.evaluate_idea") == "ai"
    assert queue_of("apps.notifications.tasks.send_notification") == "celery"


def test_resend_job_runs_every_minute():
    entry = app.conf.beat_schedule["resend-notifications"]
    assert entry["task"] == "apps.notifications.tasks.resend_pending_notifications"
    assert entry["schedule"] == 60


def test_beat_does_not_write_into_the_code_directory():
    path = Path(app.conf.beat_schedule_filename)
    assert path.is_absolute() and not path.is_relative_to(settings.BASE_DIR)
