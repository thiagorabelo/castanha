"""Who enters the admin (T137, T503; FR-009, FR-301, FR-302, FR-309, SC-301).

Access is the Laboratório role of an active person, checked on every request. No list in the
configuration grants it, and the API stays the same for those who have it.
"""

from urllib.parse import urlsplit

import pytest
from django.contrib import admin
from django.contrib.sessions.models import Session
from django.test import Client

from apps.accounts.models import RoleGrant, User
from apps.accounts.services import revoke_role
from tests.conftest import logged_in
from tests.factories import IdeaFactory, UserFactory
from tests.support.admin import admin_url, entries, form_data
from tests.support.oidc import FAKE_CPF, FAKE_VINCULO
from tests.support.settings import load_settings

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


@pytest.mark.parametrize("management", [False, True])
@pytest.mark.parametrize("url", PAGES)
def test_the_lab_enters_with_or_without_the_management_role(management, url):
    client = logged_in(UserFactory(lab=True, management=management))
    assert client.get(url).status_code == 200


@pytest.mark.parametrize("url", PAGES)
def test_nobody_else_enters(outsider, url):
    """A server, Management and IT without the role."""
    assert outsider.get(url).status_code == 403


def test_the_old_list_in_the_environment_has_no_effect(settings):
    """A forgotten variable grants nothing and does not stop the system (FR-302, SC-307)."""
    loaded = load_settings(EMERGENCY_ADMIN_USERS="ti1@tre-pi.example")
    assert "EMERGENCY_ADMIN_USERS" not in loaded
    settings.EMERGENCY_ADMIN_USERS = ["ti1@tre-pi.example"]
    client = logged_in(UserFactory(email="ti1@tre-pi.example"))
    assert client.get("/admin/").status_code == 403


def test_being_an_initial_member_without_the_role_does_not_open_it(settings):
    settings.LAB_INITIAL_MEMBERS = ["lab9@tre-pi.example"]
    client = logged_in(UserFactory(email="lab9@tre-pi.example"))
    assert client.get("/admin/").status_code == 403


# --- Losing the access (FR-301) --------------------------------------------------------------


def _lose_the_role(user):
    revoke_role(UserFactory(lab=True), user, RoleGrant.Role.LAB)


def _be_deactivated(user):
    User.objects.filter(pk=user.pk).update(is_active=False)


def test_access_ends_on_the_request_after_losing_the_role(lab_client):
    assert lab_client.get("/admin/").status_code == 200
    _lose_the_role(lab_client.user)
    assert lab_client.get("/admin/").status_code == 403


def test_access_ends_when_the_person_is_deactivated(lab_client):
    assert lab_client.get("/admin/").status_code == 200
    _be_deactivated(lab_client.user)
    location = _final_location(lab_client, "/admin/")
    assert urlsplit(location).path == "/oidc/authenticate/"


@pytest.mark.parametrize("lose", [_lose_the_role, _be_deactivated])
def test_a_form_already_open_saves_nothing(lab_client, lose):
    """The submission is the next request: refused, not saved and not logged (CHK311)."""
    idea = IdeaFactory(title="Título original")
    url = admin_url(idea, "change")
    data = form_data(lab_client.get(url), title="Título trocado")
    lose(lab_client.user)

    response = lab_client.post(url, data)

    if lose is _lose_the_role:
        assert response.status_code == 403
    else:
        assert response.status_code == 302
        location = _final_location(lab_client, response["Location"])
        assert urlsplit(location).path == "/oidc/authenticate/"
    idea.refresh_from_db()
    assert idea.title == "Título original"
    assert not entries()


def test_no_other_field_grants_access(lab_client):
    """Besides the role, the admin shows no field that could open it to someone else."""
    other = UserFactory()
    page = lab_client.get(f"/admin/accounts/user/{other.pk}/change/").content.decode()
    for name in ("is_staff", "is_superuser", "user_permissions", "groups", "password"):
        assert f'name="{name}"' not in page


def test_no_password_change(lab_client):
    assert lab_client.get("/admin/password_change/").status_code == 404
    assert lab_client.get("/admin/password_change/done/").status_code == 404
    assert b"password_change" not in lab_client.get("/admin/").content


def test_sign_out_leads_to_the_confirmation_of_the_catalog(lab_client, settings):
    """The session ends only when the person confirms there, as in the rest of the system.

    The address is the public one: the admin may be open straight on the backend (T208).
    """
    settings.APP_BASE_URL = "https://castanha.test"
    response = lab_client.post("/admin/logout/")
    assert response.status_code == 302
    assert response["Location"] == "https://castanha.test/sair"
    assert lab_client.get("/api/v1/me").status_code == 200
    assert lab_client.get("/admin/").status_code == 200


def test_the_admin_links_to_the_catalog_and_shows_the_name_of_the_system(lab_client, settings):
    """The link is absolute: the admin may be open straight on the backend (T208)."""
    settings.APP_BASE_URL = "https://castanha.test"
    page = lab_client.get("/admin/").content.decode()
    assert '<a href="https://castanha.test/ideias">Ir para o catálogo</a>' in page
    assert "| Admin — Castanha</title>" in page
    assert '<div id="site-name"><a href="/admin/">Admin</a></div>' in page


def test_sign_out_only_by_post(lab_client):
    assert lab_client.get("/admin/logout/").status_code == 405
    assert lab_client.get("/admin/").status_code == 200


def test_there_is_no_fixed_warning(lab_client):
    """The guidance is in docs/incidentes.md (FR-309)."""
    page = lab_client.get("/admin/").content.decode()
    assert 'role="note"' not in page
    assert "nenhum e-mail é enviado" not in page
    assert "emergência" not in page.lower()


def test_only_the_role_changes_what_the_api_shows(lab_client, secret_author, assert_anonymous):
    """IT sees what any server sees, and the admin gives nothing in the API (FR-301, FR-326)."""
    from apps.ideas.lifecycle import transition
    from apps.ideas.models import ActorRole, IdeaStatus

    idea = IdeaFactory(author=secret_author)
    transition(idea, IdeaStatus.IN_REVIEW, secret_author, ActorRole.AUTHOR)
    plain = logged_in(UserFactory())
    it = logged_in(UserFactory(email="ti1@tre-pi.example"))

    me = it.get("/api/v1/me").json()
    assert set(me) == set(plain.get("/api/v1/me").json())
    assert set(me) == set(lab_client.get("/api/v1/me").json())
    assert me["is_lab"] is False
    assert me["is_management"] is False

    for url in (f"/api/v1/ideas/{idea.pk}", "/api/v1/ideas", "/api/v1/dashboard/ranking"):
        response = it.get(url)
        assert response.status_code == plain.get(url).status_code, url
        assert_anonymous(response)

    # In the admin, the Laboratório sees the author; IT does not get there.
    url = f"/admin/ideas/idea/{idea.pk}/change/"
    assert str(secret_author.pk) in lab_client.get(url).content.decode()
    response = it.get(url)
    assert response.status_code == 403
    assert_anonymous(response)


def test_the_admin_never_shows_cpf_or_vinculo(lab_client, keycloak):
    """FR-111, FR-305: the session keeps the ID token with them, but no page shows it."""
    keycloak.login(Client())
    person = User.objects.get(oidc_sub="sub-maria")
    pages = [
        f"/admin/accounts/user/{person.pk}/change/",
        "/admin/accounts/user/",
        "/admin/",
    ]
    for url in pages:
        response = lab_client.get(url)
        assert response.status_code == 200, url
        body = response.content.decode()
        assert FAKE_CPF not in body and FAKE_VINCULO not in body, url


def test_sessions_are_not_in_the_admin(lab_client):
    assert Session not in admin.site._registry
    assert lab_client.get("/admin/sessions/session/").status_code == 404
