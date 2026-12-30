"""What the Laboratório may change in the admin, and how it is recorded (T138, T504, T505).

FR-005, FR-089, FR-103, FR-303, FR-305, FR-326.
"""

import json
import re
import uuid
from datetime import timedelta

import pytest
from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.utils import timezone

from apps.accounts.models import AccessRefusal, EmailChange, RoleGrant, User
from apps.ai_evaluation.models import AIEvaluation, PromptVersion
from apps.attachments.models import Attachment
from apps.community.models import Comment, Vote
from apps.community.services import cast_vote
from apps.curation.models import ModerationAction
from apps.curation.services import hide_comment
from apps.ideas.models import Idea, IdeaStatus, StatusChange
from apps.notifications.models import Notification
from tests.conftest import logged_in, sessions_of, stored_keys
from tests.factories import (
    AccessRefusalFactory,
    AIEvaluationFactory,
    CommentFactory,
    IdeaFactory,
    RoleGrantFactory,
    StatusChangeFactory,
    UserFactory,
    VoteFactory,
)
from tests.support.admin import admin_url, bulk, change, entries, form_data

pytestmark = pytest.mark.django_db
S = IdeaStatus


@pytest.fixture
def it(lab_client):
    return lab_client


def editable_fields(client, obj):
    response = client.get(admin_url(obj, "change"))
    assert response.status_code == 200
    adminform = response.context["adminform"]
    return set(adminform.form.fields) - set(adminform.readonly_fields)


def assert_cannot_add(client, model):
    assert client.get(admin_url(model, "add")).status_code == 403


def assert_cannot_delete(client, obj):
    model = type(obj)
    assert client.get(admin_url(obj, "delete")).status_code == 403
    assert client.post(admin_url(obj, "delete"), {"post": "yes"}).status_code == 403
    bulk(client, model, "delete_selected", [obj], post="yes")
    assert model._base_manager.filter(pk=obj.pk).exists()


def delete(client, obj):
    response = client.post(admin_url(obj, "delete"), {"post": "yes"})
    assert response.status_code == 302, response.content[:500]


# --- Change log --------------------------------------------------------------------------------


def test_every_change_is_logged(it):
    idea = IdeaFactory(status=S.IN_REVIEW)
    voter = UserFactory()

    response = it.post(
        admin_url(Vote, "add"), {"idea": str(idea.pk), "voter": str(voter.pk), "stars": "4"}
    )
    assert response.status_code == 302
    vote = Vote.objects.get()

    assert change(it, vote, stars=2).status_code == 302
    delete(it, vote)

    logged = entries()
    assert [entry.action_flag for entry in logged] == [ADDITION, CHANGE, DELETION]
    assert {entry.user_id for entry in logged} == {it.user.pk}
    assert {entry.object_id for entry in logged} == {str(vote.pk)}
    assert {entry.content_type.model_class() for entry in logged} == {Vote}
    assert all(entry.action_time for entry in logged)
    # The field's label, never its old or new value.
    assert json.loads(logged[1].change_message) == [{"changed": {"fields": ["estrelas"]}}]


def test_bulk_deletion_is_logged_object_by_object(it):
    drafts = IdeaFactory.create_batch(3)
    response = bulk(it, Idea, "delete_selected", drafts, post="yes")
    assert response.status_code == 302
    assert not Idea.objects.exists()
    deleted = [e for e in entries() if e.action_flag == DELETION]
    assert {e.object_id for e in deleted} == {str(d.pk) for d in drafts}


def test_the_log_is_read_only(it):
    change(it, IdeaFactory(), title="Outro título")
    entry = LogEntry.objects.get()
    assert it.get(admin_url(entry, "change")).status_code == 200  # view only
    assert editable_fields(it, entry) == set()
    response = it.post(admin_url(entry, "change"), {"change_message": "x"})
    assert response.status_code == 403
    assert_cannot_add(it, LogEntry)
    assert_cannot_delete(it, entry)


def test_the_log_keeps_no_name_e_mail_title_or_text(it):
    """FR-103: the record must not survive an erasure with the old values in it."""
    author = UserFactory(full_name="Zenobia Quaresma", email="zenobia@tre-pi.example")
    idea = IdeaFactory(
        author=author, status=S.IN_REVIEW, title="Título Secreto", description="Texto secreto"
    )
    comment = CommentFactory(idea=idea, author=author, text="Comentário secreto")
    evaluation = AIEvaluationFactory(idea=idea, done=True, suggestions="Sugestão secreta")

    change(it, idea, title="Título novo", description="Descrição nova")
    change(it, comment, text="Comentário novo")
    change(it, evaluation, suggestions="Sugestão nova")
    delete(it, IdeaFactory(author=author, title="Rascunho Secreto"))
    refusal = AccessRefusalFactory(email="fora@fora.example")
    delete(it, refusal)

    secrets = [
        "zenobia",
        "quaresma",
        "secret",
        "novo",
        "nova",
        "fora@fora.example",
        author.username,
    ]
    for entry in LogEntry.objects.all():
        text = f"{entry.object_repr} {entry.change_message}".lower()
        for secret in secrets:
            assert secret not in text, (secret, text)


# --- Audit records -------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["status_change", "moderation"])
def test_audit_records_only_take_a_new_justification(it, kind):
    if kind == "status_change":
        record = StatusChangeFactory(justification="Conversei com Fulano de Tal")
    else:
        lab = UserFactory(lab=True)
        hide_comment(lab, CommentFactory(), "Cita Fulano de Tal")
        record = ModerationAction.objects.get()
    model = type(record)

    assert editable_fields(it, record) == {"justification"}
    assert change(it, record, justification="Justificativa corrigida").status_code == 302
    record.refresh_from_db()
    assert record.justification == "Justificativa corrigida"

    entry = LogEntry.objects.get()
    assert "fulano" not in entry.change_message.lower()
    assert "corrigida" not in entry.change_message.lower()

    assert_cannot_add(it, model)
    assert_cannot_delete(it, record)


def test_role_grants_are_read_only(it):
    grant = RoleGrantFactory()
    assert editable_fields(it, grant) == set()
    assert it.post(admin_url(grant, "change"), {"role": "MANAGEMENT"}).status_code == 403
    assert_cannot_add(it, RoleGrant)
    assert_cannot_delete(it, grant)


# --- Content (FR-089) ----------------------------------------------------------------------


@pytest.mark.parametrize("status", [s for s in S if s != S.DRAFT])
def test_published_ideas_are_not_deleted(it, status):
    assert_cannot_delete(it, IdeaFactory(status=status))


def test_texts_of_a_published_idea_can_be_edited(it):
    idea = IdeaFactory(status=S.IN_REVIEW)
    response = change(it, idea, title="Sem dados pessoais", description="Texto corrigido")
    assert response.status_code == 302
    idea.refresh_from_db()
    assert (idea.title, idea.description) == ("Sem dados pessoais", "Texto corrigido")


def test_drafts_can_be_deleted(it):
    draft = IdeaFactory()
    delete(it, draft)
    assert not Idea.objects.exists()


def test_comments_are_not_deleted_but_their_text_is_edited(it):
    comment = CommentFactory()
    CommentFactory(idea=comment.idea, parent=comment)
    assert_cannot_delete(it, comment)
    assert change(it, comment, text="Texto corrigido").status_code == 302
    comment.refresh_from_db()
    assert comment.text == "Texto corrigido"


def test_ai_suggestions_can_be_edited(it):
    evaluation = AIEvaluationFactory(done=True, idea__status=S.IN_REVIEW)
    assert_cannot_add(it, AIEvaluation)
    assert editable_fields(it, evaluation) == {
        "status",
        "cost_score",
        "feasibility_score",
        "execution_score",
        "suggestions",
    }
    assert change(it, evaluation, suggestions="Sugestão corrigida").status_code == 302
    evaluation.refresh_from_db()
    assert evaluation.suggestions == "Sugestão corrigida"


def test_evaluations_show_their_state_and_the_version_of_the_prompt(it):
    """FR-319, FR-327: the detail shows the version, and nobody changes it."""
    used = AIEvaluationFactory(done=True, prompt_version_id=1)
    AIEvaluationFactory()  # never started, so it has no version
    page = it.get(admin_url(AIEvaluation, "changelist")).content.decode()
    assert "Concluída" in page and "Pendente" in page
    column = re.findall(r'<td class="field-prompt_version[^"]*">(.*?)</td>', page)
    assert sorted(re.sub("<.*?>", "", cell) for cell in column) == ["Versão 1 do prompt", "—"]

    assert "prompt_version" not in editable_fields(it, used)
    detail = it.get(admin_url(used, "change")).content.decode()
    assert "Versão 1 do prompt" in detail
    assert change(it, used, prompt_version="").status_code == 302
    used.refresh_from_db()
    assert used.prompt_version_id == 1


def test_the_state_of_an_evaluation_can_be_changed_without_a_version(it):
    """No new restriction in the admin (FR-326)."""
    evaluation = AIEvaluationFactory()
    assert change(it, evaluation, status="FAILED").status_code == 302
    evaluation.refresh_from_db()
    assert (evaluation.status, evaluation.prompt_version) == ("FAILED", None)


@pytest.mark.django_db(transaction=True)
def test_attachments_of_a_published_idea_are_deleted_with_their_file(lab_client, attach, storage):
    idea = IdeaFactory(status=S.IN_REVIEW)
    gone = attach(idea)
    kept = attach(idea)
    delete(lab_client, gone)
    assert list(Attachment.objects.all()) == [kept]
    assert stored_keys(storage) == {kept.storage_key}
    assert Idea.objects.filter(pk=idea.pk).exists()


def test_the_admin_does_not_serve_the_content_of_attachments(it):
    attachment = Attachment.objects.create(
        idea=IdeaFactory(),
        storage_key="attachments/x",
        original_name="proposta.pdf",
        display_name="anexo-1.pdf",
        mime_type="application/pdf",
        kind=Attachment.Kind.PDF,
        size_bytes=1,
        metadata_stripped=True,
    )
    page = it.get(admin_url(attachment, "change")).content.decode()
    assert "/download" not in page
    assert 'href="attachments/x"' not in page
    assert "storage_key" not in editable_fields(it, attachment)
    assert editable_fields(it, attachment) == set()
    response = it.post(admin_url(attachment, "change"), {"display_name": "outro.pdf"})
    assert response.status_code == 403
    assert_cannot_add(it, Attachment)


# --- Lists the incident guide sends people to (docs/incidentes.md) ---------------------------


@pytest.mark.parametrize(
    ("factory", "field"), [(VoteFactory, "updated_at"), (RoleGrantFactory, "created_at")]
)
def test_the_most_recent_records_come_first(it, factory, field):
    """The ids are random: without an order, the last record could be on any page."""
    model = factory._meta.model
    now = timezone.now()
    ages = {uuid.UUID(int=number): days for number, days in [(1, 1), (2, 3), (3, 0), (4, 2)]}
    for pk, days in ages.items():
        factory(pk=pk)
        model.objects.filter(pk=pk).update(**{field: now - timedelta(days=days)})

    listed = it.get(admin_url(model, "changelist")).context["cl"].result_list

    assert [record.pk for record in listed] == sorted(ages, key=ages.get)


# --- Votes (research R8) -------------------------------------------------------------------


def test_totals_stay_right_after_touching_votes(it):
    idea = IdeaFactory(status=S.IN_REVIEW)
    first, second = UserFactory(), UserFactory()
    cast_vote(first, idea, 5)
    cast_vote(second, idea, 3)
    third = UserFactory()

    it.post(admin_url(Vote, "add"), {"idea": str(idea.pk), "voter": str(third.pk), "stars": "1"})
    idea.refresh_from_db()
    assert (idea.vote_sum, idea.vote_count) == (9, 3)

    change(it, Vote.objects.get(voter=first), stars="2")
    idea.refresh_from_db()
    assert (idea.vote_sum, idea.vote_count) == (6, 3)

    delete(it, Vote.objects.get(voter=second))
    idea.refresh_from_db()
    assert (idea.vote_sum, idea.vote_count) == (3, 2)

    bulk(it, Vote, "delete_selected", Vote.objects.all(), post="yes")
    idea.refresh_from_db()
    assert (idea.vote_sum, idea.vote_count) == (0, 0)


def test_moving_a_vote_fixes_both_ideas(it):
    old, new = IdeaFactory(status=S.IN_REVIEW), IdeaFactory(status=S.IN_REVIEW)
    cast_vote(UserFactory(), old, 4)
    change(it, Vote.objects.get(), idea=str(new.pk))
    old.refresh_from_db()
    new.refresh_from_db()
    assert (old.vote_sum, old.vote_count) == (0, 0)
    assert (new.vote_sum, new.vote_count) == (4, 1)


@pytest.mark.parametrize("remove", [False, True])
def test_a_member_corrects_the_votes_of_their_own_idea(it, remove):
    """No extra restriction for the author (FR-326); the record shows who did it (FR-305)."""
    own = IdeaFactory(author=it.user, status=S.IN_REVIEW)
    voter = UserFactory()
    cast_vote(voter, own, 1)
    cast_vote(UserFactory(), own, 4)
    vote = Vote.objects.get(voter=voter)

    if remove:
        delete(it, vote)
    else:
        assert change(it, vote, stars="5").status_code == 302

    own.refresh_from_db()
    assert (own.vote_sum, own.vote_count) == ((4, 1) if remove else (9, 2))
    [entry] = entries()
    assert (entry.user_id, entry.object_id) == (it.user.pk, str(vote.pk))
    assert entry.content_type.model_class() is Vote
    assert entry.action_flag == (DELETION if remove else CHANGE)


def test_stars_out_of_range_are_a_form_error(it):
    vote = VoteFactory()
    response = change(it, vote, stars="9")
    assert response.status_code == 200
    assert response.context["adminform"].form.errors
    vote.refresh_from_db()
    assert vote.stars == 3


# --- Roles (FR-004, FR-005) ----------------------------------------------------------------


def test_granting_a_role_records_it(it):
    person = UserFactory()
    assert change(it, person, is_lab=True, is_management=True).status_code == 302
    person.refresh_from_db()
    assert person.is_lab and person.is_management
    grants = RoleGrant.objects.filter(subject=person, action=RoleGrant.Action.GRANT)
    assert {g.role for g in grants} == {RoleGrant.Role.LAB, RoleGrant.Role.MANAGEMENT}
    assert {g.actor_id for g in grants} == {it.user.pk}


def test_revoking_a_role_records_it(it):
    person = UserFactory(lab=True, management=True)
    assert change(it, person, is_lab=False, is_management=False).status_code == 302
    person.refresh_from_db()
    assert not person.is_lab and not person.is_management
    revokes = RoleGrant.objects.filter(subject=person, action=RoleGrant.Action.REVOKE)
    assert {g.role for g in revokes} == {RoleGrant.Role.LAB, RoleGrant.Role.MANAGEMENT}


def test_the_last_active_lab_member_is_protected(it):
    """Who uses the admin is a member, so the last one can only be that same person (R301)."""
    last = it.user
    UserFactory(lab=True, is_active=False)  # does not count
    response = change(it, last, is_lab=False)
    assert response.status_code == 200
    assert response.context["adminform"].form.errors
    last.refresh_from_db()
    assert last.is_lab
    assert not RoleGrant.objects.exists()
    assert not entries()
    assert it.get("/admin/").status_code == 200


def test_the_last_lab_member_may_deactivate_themselves(it):
    """Only the role removal is protected (FR-005). The session goes during the request (R301)."""
    me = it.user
    assert change(it, me, is_active=False).status_code == 302
    me.refresh_from_db()
    assert not me.is_active and me.is_lab
    assert sessions_of(me) == set()
    [entry] = entries()
    assert (entry.user_id, entry.object_id) == (me.pk, str(me.pk))

    following = it.get("/admin/")
    assert following.status_code == 302
    assert following["Location"].startswith("/admin/login/")
    assert it.get("/api/v1/me").status_code == 401


def test_a_member_may_leave_the_lab_when_there_is_another(it):
    """The next request to the admin is refused, but the session goes on in the system."""
    UserFactory(lab=True)
    me = it.user
    assert change(it, me, is_lab=False).status_code == 302
    [revoke] = RoleGrant.objects.filter(subject=me)
    assert (revoke.action, revoke.actor_id) == (RoleGrant.Action.REVOKE, me.pk)
    [entry] = entries()
    assert (entry.user_id, entry.object_id) == (me.pk, str(me.pk))

    assert it.get("/admin/").status_code == 403
    response = it.get("/api/v1/me")
    assert response.status_code == 200
    assert response.json()["is_lab"] is False


def test_an_inactive_person_gets_no_role(it):
    person = UserFactory(is_active=False)
    response = change(it, person, is_lab=True)
    assert response.status_code == 200
    person.refresh_from_db()
    assert not person.is_lab


# --- Users ---------------------------------------------------------------------------------


def test_users_are_not_deleted_nor_added(it):
    person = UserFactory()
    assert_cannot_delete(it, person)
    assert_cannot_add(it, User)
    actions = it.get(admin_url(User, "changelist")).context["action_form"].fields["action"]
    assert "delete_selected" not in dict(actions.choices)


def test_identity_fields_are_read_only(it):
    person = UserFactory()
    original = (person.oidc_sub, person.username, person.email, person.full_name)
    assert editable_fields(it, person) == {"is_lab", "is_management", "is_active"}
    response = it.get(admin_url(person, "change"))
    data = form_data(response) | {
        "oidc_sub": "outro",
        "username": "outro",
        "email": "outro@tre-pi.example",
        "full_name": "Outro",
    }
    it.post(admin_url(person, "change"), data)
    person.refresh_from_db()
    assert (person.oidc_sub, person.username, person.email, person.full_name) == original


# --- Access refusals (FR-107) --------------------------------------------------------------


def test_access_refusals_are_only_viewed_and_deleted(it):
    refusal = AccessRefusalFactory()
    assert_cannot_add(it, AccessRefusal)
    assert editable_fields(it, refusal) == set()
    assert it.post(admin_url(refusal, "change"), {"email": "x@y.example"}).status_code == 403
    delete(it, refusal)
    assert not AccessRefusal.objects.exists()


def test_notifications_are_not_added_and_only_their_text_is_edited(it):
    idea = IdeaFactory(status=S.IN_REVIEW)
    notification = Notification.objects.create(
        recipient=UserFactory(), reason="NEW_COMMENT", idea=idea, subject="s", body_text="b"
    )
    assert_cannot_add(it, Notification)
    assert editable_fields(it, notification) == {"subject", "body_text"}
    delete(it, notification)
    assert not Notification.objects.exists()


def test_every_model_is_in_the_admin(it):
    page = it.get("/admin/").content.decode()
    for model in (
        User,
        RoleGrant,
        AccessRefusal,
        Idea,
        StatusChange,
        Attachment,
        AIEvaluation,
        PromptVersion,
        Vote,
        Comment,
        ModerationAction,
        Notification,
        LogEntry,
        EmailChange,
    ):
        assert admin_url(model, "changelist") in page, model.__name__


# --- E-mail changes (T199, FR-102, FR-103) ---------------------------------------------------


def test_email_changes_are_read_only(it):
    record = EmailChange.objects.create(user=UserFactory())
    assert it.get(admin_url(EmailChange, "changelist")).status_code == 200
    assert_cannot_add(it, EmailChange)
    assert editable_fields(it, record) == set()
    assert it.post(admin_url(record, "change"), {"user": str(record.user_id)}).status_code == 403
    assert_cannot_delete(it, record)


@pytest.mark.parametrize("roles", [{}, {"management": True}])
def test_email_changes_only_for_the_lab(roles):
    EmailChange.objects.create(user=UserFactory())
    client = logged_in(UserFactory(**roles))
    assert client.get(admin_url(EmailChange, "changelist")).status_code == 403


def test_email_changes_stay_after_erasure(it):
    person = UserFactory()
    record = EmailChange.objects.create(user=person)
    assert bulk(it, User, "erase_personal_data", [person], post="yes").status_code == 302
    assert EmailChange.objects.filter(pk=record.pk, user=person).exists()


# --- Sessions end at once (T200, FR-111) -----------------------------------------------------


def test_deactivating_ends_the_sessions_of_the_person_only(it):
    person, other = UserFactory(), UserFactory()
    logged_in(person), logged_in(person), logged_in(other)
    assert len(sessions_of(person)) == 2
    assert change(it, person, is_active=False).status_code == 302
    assert sessions_of(person) == set()
    assert len(sessions_of(other)) == 1
    assert len(sessions_of(it.user)) == 1


def test_saving_without_deactivating_keeps_the_sessions(it):
    person = UserFactory()
    logged_in(person)
    assert change(it, person, is_management=True).status_code == 302
    assert len(sessions_of(person)) == 1
    inactive = UserFactory()
    logged_in(inactive)
    User.objects.filter(pk=inactive.pk).update(is_active=False)
    assert change(it, inactive, is_active=False).status_code == 302
    assert len(sessions_of(inactive)) == 1
