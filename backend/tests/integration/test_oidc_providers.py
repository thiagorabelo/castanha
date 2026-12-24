"""Rules of the Keycloak login, with signed ID tokens and simulated HTTP (T152)."""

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


@pytest.mark.parametrize("verified", [True, False, None])
def test_verified_email_is_not_required(client, keycloak, verified):
    assert keycloak.login(client, email_verified=verified)["Location"] == "/ideias"


@pytest.mark.parametrize("hd", [None, "", "fora.example", "tre-pi.example"])
def test_hd_claim_does_not_keep_an_institutional_account_out(client, keycloak, hd):
    assert keycloak.login(client, hd=hd)["Location"] == "/ideias"


def test_hd_claim_does_not_let_an_outside_account_in(client, keycloak):
    response = keycloak.login(client, email="maria@fora.example", hd="tre-pi.example")
    assert_refused(client, response, "dominio")
    assert AccessRefusal.objects.get().email == "maria@fora.example"


@pytest.mark.parametrize(
    "email", ["Externo@Fora.example", "x@sub.tre-pi.example", "x@mytre-pi.example"]
)
def test_refuses_by_the_whole_email_domain(client, keycloak, email):
    response = keycloak.login(client, email=email)
    assert_refused(client, response, "dominio")
    assert AccessRefusal.objects.get().email == email.lower()
    assert "fora" not in response["Location"].lower()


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
def test_invalid_tokens_and_accounts_without_email_fail(client, keycloak, claims):
    assert_refused(client, keycloak.login(client, **claims), "falha")
    assert not AccessRefusal.objects.exists()


def test_invalid_signature_fails(client, keycloak):
    assert_refused(client, keycloak.login(client, key=OTHER_KEY), "falha")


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
