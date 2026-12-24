"""First access and later logins (T011)."""

import pytest
from django.test import Client

from apps.accounts.models import RoleGrant, User

pytestmark = pytest.mark.django_db


def test_first_login_stores_only_the_allowed_claims(client, keycloak):
    response = keycloak.login(client, phone_number="+55 86 99999-0000", groups=["x"])
    assert response.status_code == 302 and response["Location"] == "/ideias"
    user = User.objects.get()
    assert (user.oidc_sub, user.username) == ("sub-maria", "maria.silva")
    assert (user.full_name, user.email) == ("Maria da Silva", "maria.silva@tre-pi.example")
    assert not (user.is_lab or user.is_management)
    assert not user.has_usable_password()
    assert "last_login" not in {f.name for f in User._meta.get_fields()}
    stored = " ".join(str(value) for value in User.objects.values().get().values())
    assert "99999" not in stored


def test_login_updates_username_name_and_email(client, keycloak):
    keycloak.login(client)
    keycloak.login(
        Client(),
        preferred_username="maria.souza",
        name="Maria Souza",
        email="Maria.Souza@TRE-PI.example",
    )
    user = User.objects.get()
    assert user.username == "maria.souza"
    assert user.full_name == "Maria Souza"
    assert user.email == "maria.souza@tre-pi.example"


def test_missing_name_falls_back_to_the_email_local_part(client, keycloak):
    keycloak.login(client, name=None)
    assert User.objects.get().full_name == "maria.silva"


def test_inactive_user_is_refused_and_left_untouched(client, keycloak):
    keycloak.login(client)
    User.objects.update(is_active=False, full_name="Usuário removido 1234")
    other = Client()
    response = keycloak.login(other)
    assert response["Location"] == "/acesso-recusado?motivo=desativado"
    assert "_auth_user_id" not in other.session
    assert User.objects.get().full_name == "Usuário removido 1234"


def test_initial_lab_members_by_email_ignoring_case(client, keycloak, settings):
    settings.LAB_INITIAL_MEMBERS = ["maria.silva@tre-pi.example"]
    keycloak.login(client, email="Maria.Silva@tre-pi.example")
    user = User.objects.get()
    assert user.is_lab
    grant = RoleGrant.objects.get()
    assert (grant.subject, grant.role, grant.action, grant.actor) == (user, "LAB", "GRANT", None)


def test_initial_lab_membership_applies_only_on_creation(client, keycloak, settings):
    keycloak.login(client)
    settings.LAB_INITIAL_MEMBERS = ["maria.silva@tre-pi.example"]
    keycloak.login(Client())
    assert not User.objects.get().is_lab
    assert not RoleGrant.objects.exists()


def test_next_url_is_followed_only_inside_the_catalog(keycloak):
    for target, expected in (("/ideias/42", "/ideias/42"), ("https://evil.test/", "/ideias")):
        client = Client()
        params = keycloak.begin(client, f"/oidc/authenticate/?next={target}")
        assert keycloak.callback(client, params)["Location"] == expected
