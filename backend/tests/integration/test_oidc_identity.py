"""A person is recognised only by the `sub` claim (T153)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connection
from django.test import Client

from apps.accounts import oidc
from apps.accounts.models import AccessRefusal, User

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
