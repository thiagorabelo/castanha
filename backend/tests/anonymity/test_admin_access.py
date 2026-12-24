"""Who enters the emergency panel (T137; FR-007, FR-009, research R11).

Access comes only from the configuration (EMERGENCY_ADMIN_USERS) and `is_active`: the roles grant
nothing, nobody can grant it from the panel, and the API stays the same for those who have it.
"""

from urllib.parse import urlsplit

import pytest
from django.contrib import admin
from django.contrib.sessions.models import Session
from django.test import Client

from apps.accounts.models import User
from tests.conftest import logged_in
from tests.factories import IdeaFactory, UserFactory
from tests.support.oidc import FAKE_CPF, FAKE_VINCULO

pytestmark = pytest.mark.django_db

PAGES = [
    "/admin/",
    "/admin/accounts/user/",
    "/admin/ideas/idea/",
    "/admin/community/vote/",
    "/admin/admin/logentry/",
]


def _final_location(client, url):
    """Follows the redirects inside Django and returns the first address outside it."""
    response = client.get(url)
    hops = 0
    while response.status_code == 302 and hops < 5:
        location = response["Location"]
        if not location.startswith("/admin/"):
            return location
        response = client.get(location)
        hops += 1
    return response


@pytest.mark.parametrize("url", PAGES)
def test_without_a_session_goes_to_the_institutional_login(url):
    location = _final_location(Client(), url)
    parts = urlsplit(location)
    assert parts.path == "/oidc/authenticate/"
    assert f"next={url}" in parts.query.replace("%2F", "/")


def test_there_is_no_password_form():
    response = Client().get("/admin/login/")
    assert response.status_code == 302
    assert urlsplit(response["Location"]).path == "/oidc/authenticate/"
    assert b"password" not in response.content
    response = Client().post("/admin/login/", {"username": "x", "password": "y"})
    assert urlsplit(response["Location"]).path == "/oidc/authenticate/"


@pytest.mark.parametrize("role", ["server", "lab", "management", "lab_and_management"])
@pytest.mark.parametrize("url", PAGES)
def test_roles_do_not_open_the_panel(role, url):
    user = UserFactory(is_lab="lab" in role, is_management="management" in role)
    response = logged_in(user).get(url)
    assert response.status_code == 403


def test_the_e_mail_in_the_configuration_opens_it(settings):
    user = UserFactory(email="ti1@tre-pi.example")
    settings.EMERGENCY_ADMIN_USERS = ["ti1@tre-pi.example"]
    client = logged_in(user)
    for url in PAGES:
        assert client.get(url).status_code == 200, url


def test_the_comparison_ignores_case(settings):
    user = UserFactory(email="ti1@tre-pi.example")
    settings.EMERGENCY_ADMIN_USERS = ["ti1@tre-pi.example"]
    User.objects.filter(pk=user.pk).update(email="TI1@tre-pi.example")
    user.refresh_from_db()
    assert logged_in(user).get("/admin/").status_code == 200


def test_access_ends_when_the_e_mail_leaves_the_configuration(emergency_client, settings):
    assert emergency_client.get("/admin/").status_code == 200
    settings.EMERGENCY_ADMIN_USERS = []
    assert emergency_client.get("/admin/").status_code == 403


def test_access_ends_when_the_person_is_deactivated(emergency_client):
    assert emergency_client.get("/admin/").status_code == 200
    User.objects.filter(pk=emergency_client.user.pk).update(is_active=False)
    location = _final_location(emergency_client, "/admin/")
    assert urlsplit(location).path == "/oidc/authenticate/"


def test_nothing_in_the_database_grants_access(emergency_client):
    """The panel shows no field that could open it to someone else."""
    other = UserFactory()
    page = emergency_client.get(f"/admin/accounts/user/{other.pk}/change/").content.decode()
    for name in ("is_staff", "is_superuser", "user_permissions", "groups", "password"):
        assert f'name="{name}"' not in page


def test_no_password_change(emergency_client):
    assert emergency_client.get("/admin/password_change/").status_code == 404
    assert emergency_client.get("/admin/password_change/done/").status_code == 404
    assert b"password_change" not in emergency_client.get("/admin/").content


def test_sign_out_leads_to_the_confirmation_of_the_catalog(emergency_client, settings):
    """The session ends only when the person confirms there, as in the rest of the system.

    The address is the public one: the panel may be open straight on the backend (T208).
    """
    settings.APP_BASE_URL = "https://castanha.test"
    response = emergency_client.post("/admin/logout/")
    assert response.status_code == 302
    assert response["Location"] == "https://castanha.test/sair"
    assert emergency_client.get("/api/v1/me").status_code == 200
    assert emergency_client.get("/admin/").status_code == 200


def test_the_panel_links_to_the_catalog_and_shows_the_name_of_the_system(
    emergency_client, settings
):
    """The link is absolute: the panel may be open straight on the backend (T208)."""
    settings.APP_BASE_URL = "https://castanha.test"
    page = emergency_client.get("/admin/").content.decode()
    assert '<a href="https://castanha.test/ideias">Ir para o catálogo</a>' in page
    assert "Painel de emergência — Castanha</title>" in page


def test_sign_out_only_by_post(emergency_client):
    assert emergency_client.get("/admin/logout/").status_code == 405
    assert emergency_client.get("/admin/").status_code == 200


def test_the_panel_carries_its_warning(emergency_client):
    page = emergency_client.get("/admin/").content.decode()
    assert "Painel de emergência" in page
    assert "nenhum e-mail é enviado" in page


def test_the_api_does_not_change_for_who_has_access(settings, secret_author, assert_anonymous):
    """The panel is the exception of FR-007; the catalog still hides the author (FR-060)."""
    from apps.ideas.lifecycle import transition
    from apps.ideas.models import ActorRole, IdeaStatus

    idea = IdeaFactory(author=secret_author)
    transition(idea, IdeaStatus.IN_REVIEW, secret_author, ActorRole.AUTHOR)
    it = UserFactory()
    plain = logged_in(UserFactory())
    settings.EMERGENCY_ADMIN_USERS = [it.email]
    client = logged_in(it)

    me = client.get("/api/v1/me").json()
    assert set(me) == set(plain.get("/api/v1/me").json())
    assert me["is_lab"] is False
    assert me["is_management"] is False

    for url in (f"/api/v1/ideas/{idea.pk}", "/api/v1/ideas", "/api/v1/dashboard/ranking"):
        response = client.get(url)
        assert response.status_code == plain.get(url).status_code, url
        assert_anonymous(response)

    # In the panel, the author is shown.
    page = client.get(f"/admin/ideas/idea/{idea.pk}/change/").content.decode()
    assert str(secret_author.pk) in page or secret_author.full_name in page


def test_the_panel_never_shows_cpf_or_vinculo(emergency_client, keycloak):
    """FR-007, FR-111: the session keeps the ID token with them, but no page shows it."""
    keycloak.login(Client())
    person = User.objects.get(oidc_sub="sub-maria")
    pages = [
        f"/admin/accounts/user/{person.pk}/change/",
        "/admin/accounts/user/",
        "/admin/",
    ]
    for url in pages:
        response = emergency_client.get(url)
        assert response.status_code == 200, url
        body = response.content.decode()
        assert FAKE_CPF not in body and FAKE_VINCULO not in body, url


def test_sessions_are_not_in_the_panel(emergency_client):
    assert Session not in admin.site._registry
    assert emergency_client.get("/admin/sessions/session/").status_code == 404
