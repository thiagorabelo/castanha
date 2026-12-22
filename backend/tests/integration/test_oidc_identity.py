"""A person is recognised only by the `sub` claim (T153); extra claims are ignored (T198, T199)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connection
from django.test import Client

from apps.accounts import oidc
from apps.accounts.models import AccessRefusal, EmailChange, User
from tests.factories import UserFactory
from tests.support.oidc import FAKE_CPF, FAKE_VINCULO

REFUSED = "/acesso-recusado?motivo=cadastro"


@pytest.mark.django_db
def test_same_sub_is_the_same_person(client, keycloak):
    keycloak.login(client)
    keycloak.login(Client(), email="outro@tre-pi.example", preferred_username="outro")
    assert User.objects.count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize("email", ["maria.silva@tre-pi.example", "MARIA.Silva@tre-pi.example"])
def test_known_email_with_another_sub_is_refused(client, keycloak, email):
    keycloak.login(client)
    before = User.objects.values().get()
    other = Client()
    response = keycloak.login(
        other, sub="sub-new", email=email, name="Outra", preferred_username="outra"
    )
    assert response["Location"] == REFUSED
    assert "_auth_user_id" not in other.session
    assert User.objects.values().get() == before
    assert not AccessRefusal.objects.exists()


@pytest.mark.django_db
def test_email_changing_to_someone_elses_is_refused(client, keycloak):
    keycloak.login(client)
    keycloak.login(Client(), sub="sub-joao", email="joao@tre-pi.example", preferred_username="joao")
    before = list(User.objects.order_by("id").values())
    response = keycloak.login(Client(), sub="sub-joao", email="Maria.Silva@tre-pi.example")
    assert response["Location"] == REFUSED
    assert list(User.objects.order_by("id").values()) == before


@pytest.mark.django_db
def test_username_of_another_person_is_refused(client, keycloak):
    keycloak.login(client)
    response = keycloak.login(Client(), sub="sub-new", email="nova@tre-pi.example")
    assert response["Location"] == REFUSED
    assert User.objects.count() == 1


def _race(monkeypatch, keycloak, subs):
    """Runs the logins so that both pass the 'is the e-mail taken?' check before either writes."""
    barrier = Barrier(len(subs), timeout=10)
    original = oidc.is_taken_by_another

    def wait_after_check(*args):
        result = original(*args)
        barrier.wait()
        return result

    monkeypatch.setattr(oidc, "is_taken_by_another", wait_after_check)
    clients = [Client() for _ in subs]
    params = [keycloak.begin(client) for client in clients]

    def finish(index):
        try:
            return keycloak.callback(clients[index], params[index], sub=subs[index])["Location"]
        finally:
            connection.close()

    with ThreadPoolExecutor(len(subs)) as pool:
        return sorted(pool.map(finish, range(len(subs))))


@pytest.mark.django_db(transaction=True)
def test_simultaneous_first_logins_with_the_same_email(monkeypatch, keycloak):
    assert _race(monkeypatch, keycloak, ["sub-a", "sub-b"]) == [REFUSED, "/ideias"]
    assert User.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_simultaneous_first_logins_of_the_same_person(monkeypatch, keycloak):
    assert _race(monkeypatch, keycloak, ["sub-a", "sub-a"]) == ["/ideias", "/ideias"]
    assert User.objects.count() == 1


# --- Claims beyond FR-002, such as CPF and vinculoTre (T198, FR-002, FR-111) ----------------


@pytest.mark.django_db
def test_cpf_and_vinculo_are_not_kept_in_the_user(client, keycloak):
    keycloak.login(client)
    (row,) = User.objects.values()
    for value in row.values():
        assert FAKE_CPF not in str(value)
        assert FAKE_VINCULO not in str(value)


@pytest.mark.django_db
def test_cpf_and_vinculo_are_not_returned_by_me(client, keycloak):
    keycloak.login(client)
    response = client.get("/api/v1/me")
    assert response.status_code == 200
    body = response.content.decode()
    for secret in (FAKE_CPF, FAKE_VINCULO, "cpf", "vinculo"):
        assert secret.lower() not in body.lower()


# --- E-mail changes (T199, FR-102, FR-103) ---------------------------------------------------


@pytest.mark.django_db
def test_a_new_email_updates_the_user_and_is_recorded(client, keycloak):
    keycloak.login(client)
    user = User.objects.get()
    keycloak.login(Client(), email="maria.nova@tre-pi.example")
    user.refresh_from_db()
    assert user.email == "maria.nova@tre-pi.example"
    (change,) = EmailChange.objects.values()
    assert set(change) == {"id", "user_id", "created_at"}
    assert change["user_id"] == user.pk
    assert change["created_at"] is not None


@pytest.mark.django_db
def test_each_change_is_recorded(client, keycloak):
    keycloak.login(client)
    keycloak.login(Client(), email="maria.nova@tre-pi.example")
    keycloak.login(Client(), email="maria.silva@tre-pi.example")
    assert EmailChange.objects.count() == 2


@pytest.mark.django_db
def test_same_email_in_another_case_is_not_a_change(client, keycloak):
    keycloak.login(client)
    keycloak.login(Client(), email="Maria.SILVA@tre-pi.example")
    keycloak.login(Client())
    assert not EmailChange.objects.exists()


@pytest.mark.django_db
def test_first_access_is_not_a_change(client, keycloak):
    keycloak.login(client)
    assert User.objects.exists()
    assert not EmailChange.objects.exists()


@pytest.mark.django_db
def test_a_refused_login_is_not_a_change(client, keycloak):
    UserFactory(email="joao@tre-pi.example", username="joao")
    keycloak.login(client)
    response = keycloak.login(Client(), email="joao@tre-pi.example")
    assert response["Location"] == REFUSED
    assert not EmailChange.objects.exists()


@pytest.mark.django_db
def test_an_inactive_user_is_not_a_change(client, keycloak):
    keycloak.login(client)
    User.objects.update(is_active=False)
    response = keycloak.login(Client(), email="maria.nova@tre-pi.example")
    assert response["Location"] == "/acesso-recusado?motivo=desativado"
    assert not EmailChange.objects.exists()
