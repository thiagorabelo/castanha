"""Rules of each provider, with signed ID tokens and simulated HTTP (T152)."""

import time

import pytest
import requests

from apps.accounts.models import AccessRefusal, User
from tests.support.oidc import OTHER_KEY

pytestmark = pytest.mark.django_db


def assert_refused(client, response, reason):
    assert response.status_code == 302
    assert response["Location"] == f"/acesso-recusado?motivo={reason}"
    assert "_auth_user_id" not in client.session
    assert not User.objects.exists()


def test_google_accepts_an_institutional_account(client, google):
    assert google.login(client)["Location"] == "/"
    assert User.objects.get().username == "maria.silva@tre-pi.example"


def test_google_accepts_the_issuer_without_scheme(client, google):
    assert google.login(client, iss="accounts.google.com")["Location"] == "/"


@pytest.mark.parametrize(
    "claims",
    [
        {"hd": None},
        {"hd": "fora.example"},
        {"email": "maria@fora.example"},
        {"email": "maria@sub.tre-pi.example"},
        {"hd": "sub.tre-pi.example"},
        {"email": "maria@fora.example", "email_verified": False},
        {"hd": None, "email_verified": False},
    ],
)
def test_google_refuses_and_records_accounts_from_outside(client, google, claims):
    assert_refused(client, google.login(client, **claims), "dominio")
    refusal = AccessRefusal.objects.get()
    assert refusal.email == claims.get("email", "maria.silva@tre-pi.example")


@pytest.mark.parametrize("verified", [False, None, "false", "true"])
def test_google_requires_a_verified_email(client, google, verified):
    assert_refused(client, google.login(client, email_verified=verified), "falha")
    assert not AccessRefusal.objects.exists()


def test_keycloak_does_not_require_hd_or_verified_email(client, keycloak):
    assert keycloak.login(client, email_verified=False)["Location"] == "/"


@pytest.mark.parametrize(
    "email", ["Externo@Fora.example", "x@sub.tre-pi.example", "x@mytre-pi.example"]
)
def test_keycloak_refuses_by_the_whole_email_domain(client, keycloak, email):
    response = keycloak.login(client, email=email)
    assert_refused(client, response, "dominio")
    assert AccessRefusal.objects.get().email == email.lower()
    assert "fora" not in response["Location"].lower()


@pytest.mark.parametrize("provider", ["google", "keycloak"])
@pytest.mark.parametrize(
    "claims",
    [
        {"iss": "https://evil.test"},
        {"iss": None},
        {"aud": "another-client"},
        {"aud": None},
        {"exp": int(time.time()) - 3600},
        {"exp": None},
        {"nonce": "replayed"},
        {"sub": None},
        {"email": None},
        {"email": ""},
        {"email": "not-an-address"},
    ],
)
def test_invalid_tokens_and_accounts_without_email_fail(client, request, provider, claims):
    fake = request.getfixturevalue(provider)
    assert_refused(client, fake.login(client, **claims), "falha")
    assert not AccessRefusal.objects.exists()


@pytest.mark.parametrize("provider", ["google", "keycloak"])
def test_invalid_signature_fails(client, request, provider):
    fake = request.getfixturevalue(provider)
    assert_refused(client, fake.login(client, key=OTHER_KEY), "falha")


def test_username_falls_back_to_the_email(client, keycloak):
    keycloak.login(client, preferred_username=None)
    assert User.objects.get().username == "maria.silva@tre-pi.example"


@pytest.mark.parametrize("error", [requests.ConnectionError(), requests.Timeout(), 503])
def test_token_endpoint_down(client, keycloak, error):
    keycloak.token_error = error
    assert_refused(client, keycloak.login(client), "falha")


def test_jwks_endpoint_down(client, keycloak):
    keycloak.jwks_error = requests.Timeout()
    assert_refused(client, keycloak.login(client), "falha")


@pytest.mark.parametrize(
    "query", ["", "?error=access_denied&state=x", "?code=x&state=unknown", "?code=x"]
)
def test_broken_callbacks_fail(client, keycloak, query):
    assert_refused(client, client.get(f"/oidc/callback/{query}"), "falha")


def test_provider_calls_have_a_timeout(settings, keycloak):
    assert 0 < settings.OIDC_TIMEOUT <= 30
