"""First access and later logins (T011), and the recovery of an empty Laboratório (T523, T524)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connection
from django.test import Client

from apps.accounts import services
from apps.accounts.models import RoleGrant, User
from tests.factories import UserFactory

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
    UserFactory(lab=True)
    keycloak.login(client)
    settings.LAB_INITIAL_MEMBERS = ["maria.silva@tre-pi.example"]
    keycloak.login(Client())
    assert not User.objects.get(oidc_sub="sub-maria").is_lab
    assert not RoleGrant.objects.exists()


def test_next_url_is_followed_only_inside_the_catalog(keycloak):
    for target, expected in (("/ideias/42", "/ideias/42"), ("https://evil.test/", "/ideias")):
        client = Client()
        params = keycloak.begin(client, f"/oidc/authenticate/?next={target}")
        assert keycloak.callback(client, params)["Location"] == expected


# --- Laboratório without an active member (FR-306, research R302) --------------------------------

LISTED = "maria.silva@tre-pi.example"


@pytest.fixture
def maria(db, settings):
    """Already registered, without the role, and now in the list."""
    settings.LAB_INITIAL_MEMBERS = [LISTED]
    return UserFactory(oidc_sub="sub-maria", username="maria.silva", email=LISTED)


@pytest.mark.parametrize("inactive_members", [0, 2])
def test_listed_person_recovers_a_lab_without_active_members(
    client, keycloak, maria, inactive_members
):
    UserFactory.create_batch(inactive_members, lab=True, is_active=False)
    assert keycloak.login(client)["Location"] == "/ideias"
    maria.refresh_from_db()
    assert maria.is_lab
    grant = RoleGrant.objects.get()
    assert (grant.subject, grant.role, grant.action, grant.actor) == (maria, "LAB", "GRANT", None)
    assert client.get("/admin/").status_code == 200


def test_inactive_listed_person_is_still_refused(client, keycloak, maria):
    User.objects.update(is_active=False)
    assert keycloak.login(client)["Location"] == "/acesso-recusado?motivo=desativado"
    maria.refresh_from_db()
    assert not (maria.is_lab or maria.is_active)
    assert not RoleGrant.objects.exists()


def test_person_out_of_the_list_does_not_recover_the_lab(client, keycloak, maria, settings):
    settings.LAB_INITIAL_MEMBERS = ["outra@tre-pi.example"]
    keycloak.login(client)
    maria.refresh_from_db()
    assert not maria.is_lab
    assert not RoleGrant.objects.exists()


def test_recovery_uses_the_email_of_this_login(client, keycloak, maria):
    User.objects.update(email="maria.antiga@tre-pi.example")
    keycloak.login(client, email="Maria.Silva@TRE-PI.example")
    maria.refresh_from_db()
    assert (maria.is_lab, maria.email) == (True, LISTED)


def test_recovery_ignores_the_email_stored_before_this_login(client, keycloak, maria):
    keycloak.login(client, email="maria.nova@tre-pi.example")
    maria.refresh_from_db()
    assert not maria.is_lab
    assert not RoleGrant.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_simultaneous_logins_recover_the_lab_only_once(monkeypatch, keycloak, settings):
    names = ["ana", "bia"]
    people = [
        UserFactory(oidc_sub=f"sub-{name}", username=name, email=f"{name}@tre-pi.example")
        for name in names
    ]
    settings.LAB_INITIAL_MEMBERS = [person.email for person in people]

    # Both must find the Laboratório empty, with no row to lock, before either goes on.
    barrier = Barrier(len(people), timeout=10)
    original = services._lock_lab_members

    def wait_after_lock():
        members = original()
        barrier.wait()
        return members

    monkeypatch.setattr(services, "_lock_lab_members", wait_after_lock)
    clients = [Client() for _ in people]
    params = [keycloak.begin(client) for client in clients]

    def finish(index):
        person = people[index]
        try:
            return keycloak.callback(
                clients[index],
                params[index],
                sub=person.oidc_sub,
                email=person.email,
                preferred_username=person.username,
            )["Location"]
        finally:
            connection.close()

    with ThreadPoolExecutor(len(people)) as pool:
        locations = list(pool.map(finish, range(len(people))))

    assert locations == ["/ideias", "/ideias"]
    assert User.objects.filter(is_lab=True).count() == 1
    assert RoleGrant.objects.get().subject.is_lab
