"""Session lifetime, logout, refusals and API conventions (T012)."""

from datetime import timedelta
from urllib.parse import parse_qsl

import pytest
import requests
from django.contrib.sessions.models import Session
from django.test import Client
from django.utils import timezone

from apps.accounts.models import User
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db
ORIGIN = "http://localhost:8080"


@pytest.fixture
def travel(monkeypatch):
    """Moves the clock used by the session store."""
    real_now = timezone.now

    def _travel(**delta):
        monkeypatch.setattr(timezone, "now", lambda: real_now() + timedelta(**delta))

    return _travel


def csrf_client(user=None):
    client = Client(enforce_csrf_checks=True)
    if user:
        client.force_login(user)
    client.get("/api/v1/config")
    return client, client.cookies["csrftoken"].value


def test_session_ends_at_a_fixed_time_even_with_use(client, keycloak, settings, travel):
    settings.SESSION_MAX_HOURS = 8
    keycloak.login(client)
    for hours in (3, 6, 7.9):
        travel(hours=hours)
        session = client.session
        session["used"] = hours  # a write must not extend the deadline
        session.save()
        assert client.get("/api/v1/me").status_code == 200
    travel(hours=8.1)
    assert client.get("/api/v1/me").status_code == 401


def test_a_new_login_starts_a_new_period(client, keycloak, travel):
    keycloak.login(client)
    first = client.session.get_expiry_date()
    travel(minutes=30)
    keycloak.login(client)
    assert client.session.get_expiry_date() > first + timedelta(minutes=29)


def test_open_session_does_not_depend_on_the_provider(client, keycloak):
    keycloak.login(client)
    keycloak.token_error = keycloak.jwks_error = requests.ConnectionError()
    calls = len(keycloak.calls)
    assert client.get("/api/v1/me").status_code == 200
    assert len(keycloak.calls) == calls


@pytest.mark.parametrize("query", ["?error=server_error", "?code=x&state=unknown"])
def test_failed_callback_does_not_close_an_open_session(client, keycloak, query):
    keycloak.login(client)
    assert client.get(f"/oidc/callback/{query}")["Location"].endswith("motivo=falha")
    assert client.get("/api/v1/me").status_code == 200


def test_deactivated_user_loses_access_on_the_next_request(user_client):
    assert user_client.get("/api/v1/me").status_code == 200
    User.objects.filter(pk=user_client.user.pk).update(is_active=False)
    response = user_client.get("/api/v1/me")
    assert response.status_code == 401
    assert response.json()["code"] == "not_authenticated"


def test_roles_are_read_on_every_request(user_client):
    assert user_client.get("/api/v1/me").json()["is_lab"] is False
    User.objects.filter(pk=user_client.user.pk).update(is_lab=True)
    assert user_client.get("/api/v1/me").json()["is_lab"] is True


# --- logout ---------------------------------------------------------------------------------


def logout_request(response):
    """The parameters sent to the end_session_endpoint of the Keycloak."""
    assert response.status_code == 302
    address, _, query = response["Location"].partition("?")
    assert address == "https://sso.test/logout"
    return dict(parse_qsl(query, strict_parsing=True))


WITHOUT_HINT = {
    "client_id": "castanha",
    "post_logout_redirect_uri": "http://localhost:8080/?saiu=1",
}


def test_logout_closes_the_session_here_and_in_the_keycloak(client, keycloak):
    keycloak.login(client)
    calls = len(keycloak.calls)
    key = client.session.session_key
    response = client.post("/oidc/logout/")
    assert logout_request(response) == WITHOUT_HINT | {"id_token_hint": keycloak.last_id_token}
    assert client.get("/api/v1/me").status_code == 401
    assert not Session.objects.filter(pk=key).exists()  # the ID token goes with it
    assert len(keycloak.calls) == calls  # the browser goes there, not the server


def test_logout_uses_the_id_token_of_whoever_signed_in_last(client, keycloak):
    keycloak.login(client)
    keycloak.login(client, sub="sub-joao", email="joao@tre-pi.example", preferred_username="joao")
    token = keycloak.last_id_token
    assert logout_request(client.post("/oidc/logout/"))["id_token_hint"] == token


def test_a_refused_login_keeps_the_id_token_of_the_open_session(client, keycloak):
    keycloak.login(client)
    token = keycloak.last_id_token
    keycloak.login(client, sub="sub-fora", email="x@fora.example")
    assert logout_request(client.post("/oidc/logout/"))["id_token_hint"] == token


def test_logout_of_a_deactivated_person_also_closes_the_keycloak(client, keycloak):
    keycloak.login(client)
    User.objects.update(is_active=False)
    token = keycloak.last_id_token
    assert logout_request(client.post("/oidc/logout/"))["id_token_hint"] == token


def test_logout_without_session_still_goes_to_the_keycloak(client, keycloak):
    assert logout_request(client.post("/oidc/logout/")) == WITHOUT_HINT


def test_logout_after_the_session_expired_has_no_id_token(client, keycloak, travel):
    keycloak.login(client)
    travel(hours=8.1)
    assert logout_request(client.post("/oidc/logout/")) == WITHOUT_HINT


def test_the_id_token_reaches_neither_the_api_nor_the_logs(client, keycloak, caplog):
    caplog.set_level("DEBUG")
    response = keycloak.login(client)
    token = keycloak.last_id_token
    assert client.session["oidc_id_token"] == token
    assert token not in str(response.serialize()) + client.get("/api/v1/me").content.decode()
    client.post("/oidc/logout/")
    assert token not in caplog.text


def test_logout_refuses_get(user_client):
    assert user_client.get("/oidc/logout/").status_code == 405
    assert user_client.get("/api/v1/me").status_code == 200


def test_logout_requires_csrf():
    client, token = csrf_client(UserFactory())
    assert client.post("/oidc/logout/", HTTP_ORIGIN=ORIGIN).status_code == 403
    assert client.get("/api/v1/me").status_code == 200
    response = client.post("/oidc/logout/", {"csrfmiddlewaretoken": token}, HTTP_ORIGIN=ORIGIN)
    assert response.status_code == 302


# --- login request --------------------------------------------------------------------------


def test_switch_account_asks_for_a_new_login(client, keycloak):
    assert "prompt" not in keycloak.begin(client)
    assert keycloak.begin(client, "/oidc/authenticate/?trocar_conta=1")["prompt"] == "login"


def test_login_request_uses_the_public_address_and_pkce(client, keycloak):
    params = keycloak.begin(client)
    assert params["redirect_uri"] == "http://localhost:8080/oidc/callback/"
    assert params["scope"] == "openid email profile"
    assert params["code_challenge_method"] == "S256"


# --- API conventions ------------------------------------------------------------------------


@pytest.mark.urls("tests.support.api_urls")
class TestApiConventions:
    def test_writes_require_csrf(self):
        client, token = csrf_client(UserFactory())
        post = {"data": {"text": "oi"}, "content_type": "application/json", "HTTP_ORIGIN": ORIGIN}
        refused = client.post("/api/v1/echo", **post)
        assert refused.status_code == 403
        assert refused.json()["code"] == "csrf_failed"
        assert client.post("/api/v1/echo", **post, HTTP_X_CSRFTOKEN=token).status_code == 200

    def test_writes_without_session_are_401_even_without_csrf(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/api/v1/echo", {"text": "oi"}, content_type="application/json")
        assert response.status_code == 401

    @pytest.mark.parametrize(
        ("path", "status", "code"),
        [
            ("/api/v1/missing", 404, "not_found"),
            ("/api/v1/unknown-route", 404, "not_found"),
            ("/api/v1/conflict", 409, "voting_closed"),
            ("/api/v1/numbers?limit=101", 422, "validation_error"),
            ("/api/v1/boom", 500, "internal_error"),
        ],
    )
    def test_error_format(self, user_client, path, status, code):
        response = user_client.get(path)
        assert response.status_code == status
        body = response.json()
        assert body.keys() == {"code", "message"}
        assert body["code"] == code
        assert "Maria" not in body["message"] and user_client.user.email not in body["message"]

    def test_pagination(self, user_client):
        body = user_client.get("/api/v1/numbers").json()
        assert body == {"items": list(range(20)), "count": 150}
        body = user_client.get("/api/v1/numbers?limit=100&offset=100").json()
        assert body["items"] == list(range(100, 150))
