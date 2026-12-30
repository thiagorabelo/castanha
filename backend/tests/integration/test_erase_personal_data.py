"""The "Eliminar dados pessoais" action of the admin (T160, T506; FR-102, FR-305)."""

import re

import pytest
from django.contrib.admin.models import LogEntry
from django.test import Client

from apps.accounts.models import RoleGrant, User
from apps.attachments.models import Attachment
from apps.community.models import Vote
from apps.ideas.models import Idea, IdeaStatus
from apps.notifications.models import Notification
from tests.conftest import logged_in, sessions_of, stored_keys
from tests.factories import CommentFactory, IdeaFactory, UserFactory, VoteFactory
from tests.support.admin import bulk, change

pytestmark = pytest.mark.django_db
ACTION = "erase_personal_data"


def neutral(user):
    return {
        "full_name": f"Usuário removido {user.pk.hex[:8]}",
        "username": f"removido-{user.pk}",
        "email": f"removido-{user.pk}@removido.invalid",
    }


def identity(user):
    user.refresh_from_db()
    return {"full_name": user.full_name, "username": user.username, "email": user.email}


def notification(recipient, status=Notification.Status.PENDING):
    return Notification.objects.create(
        recipient=recipient,
        reason=Notification.Reason.NEW_COMMENT,
        idea=IdeaFactory(status=IdeaStatus.IN_REVIEW),
        subject="Assunto",
        body_text="Texto",
        status=status,
    )


def erase(client, *users):
    return bulk(client, User, ACTION, users, post="yes")


def test_identity_becomes_neutral(lab_client):
    person = UserFactory(full_name="Maria da Silva", email="maria@tre-pi.example")
    assert erase(lab_client, person).status_code == 302
    assert identity(person) == neutral(person)
    assert not person.is_active


def test_several_people_at_once(lab_client):
    people = UserFactory.create_batch(3)
    erase(lab_client, *people)
    for person in people:
        assert identity(person) == neutral(person)
        assert not person.is_active


def test_the_person_cannot_sign_in_again(lab_client, keycloak):
    client = Client()
    keycloak.login(client)
    person = User.objects.get(oidc_sub="sub-maria")
    erase(lab_client, person)

    assert client.get("/api/v1/me").status_code == 401
    response = keycloak.login(Client())
    assert response["Location"] == "/acesso-recusado?motivo=desativado"
    assert identity(person) == neutral(person)  # the login did not bring the data back
    assert User.objects.count() == 2  # no new user either


def test_only_her_e_mails_are_deleted(lab_client):
    person, other = UserFactory(), UserFactory()
    notification(person, Notification.Status.SENT)
    notification(person, Notification.Status.FAILED)
    notification(person)
    kept = notification(other)
    erase(lab_client, person)
    assert list(Notification.objects.all()) == [kept]


@pytest.mark.django_db(transaction=True)
def test_drafts_go_with_attachments_and_files(lab_client, attach, storage):
    person = UserFactory()
    draft = IdeaFactory(author=person)
    attach(draft)
    published = IdeaFactory(author=person, status=IdeaStatus.IN_REVIEW)
    kept_file = attach(published)
    others_draft = IdeaFactory()

    erase(lab_client, person)

    assert set(Idea.objects.values_list("pk", flat=True)) == {published.pk, others_draft.pk}
    assert list(Attachment.objects.all()) == [kept_file]
    assert stored_keys(storage) == {kept_file.storage_key}


def test_sub_published_ideas_votes_and_comments_are_kept(lab_client):
    person = UserFactory(oidc_sub="sub-mantido")
    idea = IdeaFactory(author=person, status=IdeaStatus.REVIEW_CLOSED)
    VoteFactory(voter=person)
    CommentFactory(author=person)
    erase(lab_client, person)
    person.refresh_from_db()
    assert person.oidc_sub == "sub-mantido"
    assert Idea.objects.get(pk=idea.pk).author_id == person.pk
    assert Vote.objects.filter(voter=person).count() == 1
    assert person.comments.count() == 1


def test_roles_are_removed_with_their_records(lab_client):
    person = UserFactory(lab=True, management=True)
    erase(lab_client, person)
    person.refresh_from_db()
    assert not person.is_lab and not person.is_management
    revokes = RoleGrant.objects.filter(subject=person, action=RoleGrant.Action.REVOKE)
    assert {r.role for r in revokes} == {RoleGrant.Role.LAB, RoleGrant.Role.MANAGEMENT}
    assert {r.actor_id for r in revokes} == {lab_client.user.pk}


def test_also_from_the_last_active_lab_member(lab_client):
    """Who uses the admin is a member, so the last one can only be that same person (R301)."""
    last = lab_client.user
    assert erase(lab_client, last).status_code == 302
    last.refresh_from_db()
    assert not last.is_lab
    assert not User.objects.filter(is_lab=True).exists()
    [revoke] = RoleGrant.objects.filter(subject=last, action=RoleGrant.Action.REVOKE)
    assert revoke.actor_id == last.pk


def test_erasing_oneself_ends_the_session_and_keeps_the_record(lab_client):
    """The session in use goes in the middle of the request, without an error (R301)."""
    UserFactory(lab=True)
    me = lab_client.user
    assert erase(lab_client, me).status_code == 302
    assert identity(me) == neutral(me)
    assert not me.is_active
    assert sessions_of(me) == set()

    [entry] = LogEntry.objects.all()
    assert (entry.user_id, entry.object_id) == (me.pk, str(me.pk))
    assert entry.user.full_name == neutral(me)["full_name"]

    following = lab_client.get("/admin/")
    assert following.status_code == 302
    assert following["Location"].startswith("/admin/login/")
    assert lab_client.get("/api/v1/me").status_code == 401


def test_roles_do_not_come_back_on_reactivation(lab_client):
    person = UserFactory(lab=True, management=True)
    erase(lab_client, person)
    change(lab_client, User.objects.get(pk=person.pk), is_active=True)
    person.refresh_from_db()
    assert person.is_active
    assert not person.is_lab and not person.is_management


def test_nothing_changes_without_confirmation(lab_client):
    person = UserFactory(lab=True)
    notification(person)
    IdeaFactory(author=person)
    before = identity(person)

    response = bulk(lab_client, User, ACTION, [person])

    assert response.status_code == 200
    assert identity(person) == before
    assert person.is_active and person.is_lab
    assert Notification.objects.count() == 1
    assert Idea.objects.filter(author=person).exists()
    assert not LogEntry.objects.exists()


def test_the_confirmation_page_reminds_and_warns(lab_client):
    last = lab_client.user
    page = " ".join(bulk(lab_client, User, ACTION, [last]).content.decode().split())
    assert "informada" in page
    assert "LAB_INITIAL_MEMBERS" in page
    assert re.findall(r"<code>(.*?)</code>", page) == ["LAB_INITIAL_MEMBERS"]
    assert "Peça à TI" in page and "antes de confirmar" in page
    assert "até que o Laboratório o reative" in page
    assert "neste painel" not in page
    assert "último membro ativo do Laboratório" in page
    # Afterwards nobody enters the admin, so the other person comes first (FR-305).
    assert "Inclua outra pessoa no perfil Laboratório antes de confirmar" in page

    UserFactory(lab=True)
    page = bulk(lab_client, User, ACTION, [last]).content.decode()
    assert "último membro ativo do Laboratório" not in page


def test_the_warning_considers_everyone_selected(lab_client):
    other = UserFactory(lab=True)
    page = bulk(lab_client, User, ACTION, [other]).content.decode()
    assert "último membro ativo do Laboratório" not in page
    page = bulk(lab_client, User, ACTION, [lab_client.user, other]).content.decode()
    assert "último membro ativo do Laboratório" in page


def test_the_log_keeps_no_old_values(lab_client):
    person = UserFactory(full_name="Zenobia Quaresma", email="zq@tre-pi.example", username="zq")
    erase(lab_client, person)
    [entry] = LogEntry.objects.filter(object_id=str(person.pk))
    assert entry.user_id == lab_client.user.pk
    text = f"{entry.object_repr} {entry.change_message}".lower()
    for secret in ("zenobia", "quaresma", "zq@", "zq "):
        assert secret not in text
    assert "eliminar dados pessoais" in text


@pytest.mark.parametrize("role", ["server", "management"])
def test_only_who_enters_the_admin(role):
    person = UserFactory()
    outsider = logged_in(UserFactory(is_management=role == "management"))
    before = identity(person)
    response = erase(outsider, person)
    assert response.status_code == 403
    assert identity(person) == before
    assert User.objects.get(pk=person.pk).is_active


def test_ends_the_sessions_of_the_person_only(lab_client):
    """T200, FR-111: the sessions, with the ID token they keep, go at once."""
    person, other = UserFactory(), UserFactory()
    logged_in(person), logged_in(other)
    assert erase(lab_client, person).status_code == 302
    assert sessions_of(person) == set()
    assert len(sessions_of(other)) == 1
    assert len(sessions_of(lab_client.user)) == 1
