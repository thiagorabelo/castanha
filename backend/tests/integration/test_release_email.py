"""The "Liberar e-mail" action of the admin (T163, T507; FR-110, FR-305)."""

import re

import pytest
from django.contrib.admin.models import LogEntry
from django.test import Client

from apps.accounts.models import RoleGrant, User
from apps.community.models import Vote
from apps.ideas.models import Idea, IdeaStatus
from apps.notifications.models import Notification
from tests.conftest import logged_in, sessions_of
from tests.factories import CommentFactory, IdeaFactory, UserFactory, VoteFactory
from tests.support.admin import bulk

pytestmark = pytest.mark.django_db
ACTION = "release_email"
Status = Notification.Status


def release(client, *users):
    return bulk(client, User, ACTION, users, post="yes")


def notification(recipient, status=Status.PENDING):
    return Notification.objects.create(
        recipient=recipient,
        reason=Notification.Reason.NEW_COMMENT,
        idea=IdeaFactory(status=IdeaStatus.IN_REVIEW),
        subject="Assunto",
        body_text="Texto",
        status=status,
    )


def test_e_mail_and_login_become_neutral(lab_client):
    person = UserFactory(full_name="Maria da Silva", oidc_sub="sub-antigo")
    assert release(lab_client, person).status_code == 302
    person.refresh_from_db()
    assert person.email == f"removido-{person.pk}@removido.invalid"
    assert person.username == f"removido-{person.pk}"
    assert not person.is_active
    # Name, sub and content stay.
    assert person.full_name == "Maria da Silva"
    assert person.oidc_sub == "sub-antigo"


def test_content_and_roles_stay(lab_client):
    person = UserFactory(lab=True, management=True)
    draft = IdeaFactory(author=person)
    published = IdeaFactory(author=person, status=IdeaStatus.IN_REVIEW)
    VoteFactory(voter=person)
    CommentFactory(author=person)
    release(lab_client, person)
    person.refresh_from_db()
    assert set(Idea.objects.filter(author=person).values_list("pk", flat=True)) == {
        draft.pk,
        published.pk,
    }
    assert Vote.objects.filter(voter=person).exists()
    assert person.comments.exists()
    assert person.is_lab and person.is_management
    assert not RoleGrant.objects.exists()


def test_only_unsent_e_mails_to_her_are_deleted(lab_client):
    person, other = UserFactory(), UserFactory()
    sent = notification(person, Status.SENT)
    notification(person, Status.PENDING)
    notification(person, Status.FAILED)
    others = notification(other)
    release(lab_client, person)
    assert set(Notification.objects.values_list("pk", flat=True)) == {sent.pk, others.pk}


def test_the_log_keeps_no_old_values(lab_client):
    person = UserFactory(email="zq@tre-pi.example", username="zqlogin")
    release(lab_client, person)
    [entry] = LogEntry.objects.filter(object_id=str(person.pk))
    text = f"{entry.object_repr} {entry.change_message}".lower()
    assert "zq@" not in text and "zqlogin" not in text
    assert "liberar e-mail" in text


def test_the_refused_person_then_enters_as_a_new_user(lab_client, keycloak, settings):
    keycloak.login(Client())
    old = User.objects.get(oidc_sub="sub-maria")
    User.objects.filter(pk=old.pk).update(is_management=True)

    # The account was recreated: same e-mail, another sub.
    refused = keycloak.login(Client(), sub="sub-recriado")
    assert refused["Location"] == "/acesso-recusado?motivo=cadastro"

    release(lab_client, old)
    client = Client()
    response = keycloak.login(client, sub="sub-recriado")
    assert response.status_code == 302
    assert "acesso-recusado" not in response["Location"]

    new = User.objects.get(oidc_sub="sub-recriado")
    assert new.pk != old.pk
    assert new.email == "maria.silva@tre-pi.example"
    assert not new.is_lab and not new.is_management
    assert client.get("/api/v1/me").json()["id"] == str(new.pk)
    old.refresh_from_db()
    assert not old.is_active and old.is_management


def test_nothing_changes_without_confirmation(lab_client):
    person = UserFactory()
    notification(person)
    before = (person.email, person.username)
    response = bulk(lab_client, User, ACTION, [person])
    assert response.status_code == 200
    person.refresh_from_db()
    assert (person.email, person.username) == before
    assert person.is_active
    assert Notification.objects.count() == 1
    assert not LogEntry.objects.exists()


def test_the_confirmation_page_reminds_to_check_the_identity(lab_client):
    page = bulk(lab_client, User, ACTION, [UserFactory()]).content.decode()
    assert "identidade" in page
    assert "último membro ativo do Laboratório" not in page


def test_the_page_warns_when_the_e_mail_is_in_the_list(lab_client, settings):
    person = UserFactory(email="lista@tre-pi.example")
    page = bulk(lab_client, User, ACTION, [person]).content.decode()
    assert "está na lista" not in page

    settings.LAB_INITIAL_MEMBERS = ["lista@tre-pi.example"]
    page = bulk(lab_client, User, ACTION, [person]).content.decode()
    assert "está na lista" in page
    assert "está na lista LAB_INITIAL_MEMBERS" in page
    assert "peça à TI que o retire" in page
    assert re.findall(r"<code>(.*?)</code>", page) == ["LAB_INITIAL_MEMBERS"]


def test_the_page_warns_about_the_last_active_lab_member(lab_client):
    page = bulk(lab_client, User, ACTION, [lab_client.user]).content.decode()
    assert "último membro ativo do Laboratório" in page
    assert "Inclua outra pessoa no perfil Laboratório antes de confirmar" in page

    UserFactory(lab=True)
    page = bulk(lab_client, User, ACTION, [lab_client.user]).content.decode()
    assert "último membro ativo do Laboratório" not in page


@pytest.mark.parametrize("last", [True, False])
def test_releasing_ones_own_e_mail_ends_the_session(lab_client, last):
    """The session in use goes in the middle of the request, without an error (R301)."""
    if not last:
        UserFactory(lab=True)
    me = lab_client.user
    assert release(lab_client, me).status_code == 302
    me.refresh_from_db()
    assert me.email == f"removido-{me.pk}@removido.invalid"
    assert not me.is_active
    assert sessions_of(me) == set()

    [entry] = LogEntry.objects.all()
    assert (entry.user_id, entry.object_id) == (me.pk, str(me.pk))

    following = lab_client.get("/admin/")
    assert following.status_code == 302
    assert following["Location"].startswith("/admin/login/")
    assert lab_client.get("/api/v1/me").status_code == 401


@pytest.mark.parametrize("role", ["server", "management"])
def test_only_who_enters_the_admin(role):
    person = UserFactory()
    outsider = logged_in(UserFactory(is_management=role == "management"))
    assert release(outsider, person).status_code == 403
    person.refresh_from_db()
    assert person.is_active
    assert person.email.endswith("@tre-pi.example")


def test_ends_the_sessions_of_the_person_only(lab_client):
    """T200, FR-111: the sessions, with the ID token they keep, go at once."""
    person, other = UserFactory(), UserFactory()
    logged_in(person), logged_in(other)
    assert release(lab_client, person).status_code == 302
    assert sessions_of(person) == set()
    assert len(sessions_of(other)) == 1
    assert len(sessions_of(lab_client.user)) == 1
