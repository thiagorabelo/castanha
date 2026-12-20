"""Transitions, revert, history and moderation routes (T108; contracts/api.md, "Curadoria")."""

import pytest
from django.test import Client

from apps.curation.models import ModerationAction
from apps.ideas.lifecycle import transition
from apps.ideas.models import ActorRole, IdeaStatus
from tests.conftest import logged_in
from tests.factories import CommentFactory, IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
JSON = "application/json"
S = IdeaStatus


def code(response):
    return response.status_code, response.json()["code"]


@pytest.fixture
def idea():
    idea = IdeaFactory()
    transition(idea, S.IN_REVIEW, idea.author, ActorRole.AUTHOR)
    return idea


def move(client, idea, to_status):
    return client.post(f"/api/v1/ideas/{idea.pk}/transitions", {"to_status": to_status}, JSON)


def undo(client, idea, justification="Engano"):
    body = {} if justification is None else {"justification": justification}
    return client.post(f"/api/v1/ideas/{idea.pk}/transitions/revert", body, JSON)


def history(client, idea):
    return client.get(f"/api/v1/ideas/{idea.pk}/status-history")


@pytest.fixture(params=["server", "management", "author"])
def not_lab(request, idea):
    if request.param == "author":
        return logged_in(idea.author)
    return logged_in(UserFactory(management=request.param == "management"))


# --- POST /ideas/{id}/transitions ---------------------------------------------------------------


def test_transition_answers_with_the_detail(lab_client, idea):
    response = move(lab_client, idea, S.REVIEW_CLOSED)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "REVIEW_CLOSED" and body["voting_open"] is False
    assert body["author"] == {"id": str(idea.author.pk), "name": idea.author.full_name}
    assert sorted(body["allowed_transitions"]) == ["ARCHIVED", "SENT_TO_MANAGEMENT"]
    assert body["can_revert"] is True


def test_transition_outside_the_cycle(lab_client, idea):
    assert code(move(lab_client, idea, S.IMPLEMENTED)) == (409, "invalid_transition")
    assert code(move(lab_client, idea, S.IN_REVIEW)) == (409, "invalid_transition")


def test_transition_back_to_draft_is_refused(lab_client, idea):
    assert move(lab_client, idea, S.DRAFT).status_code in (403, 409)
    idea.refresh_from_db()
    assert idea.status == S.IN_REVIEW


def test_transition_of_a_hidden_idea(lab_client):
    hidden = IdeaFactory(status=S.REVIEW_CLOSED, is_hidden=True)
    assert code(move(lab_client, hidden, S.SENT_TO_MANAGEMENT)) == (409, "idea_hidden")


def test_transition_is_for_the_lab(not_lab, idea):
    assert code(move(not_lab, idea, S.REVIEW_CLOSED)) == (403, "forbidden")
    idea.refresh_from_db()
    assert idea.status == S.IN_REVIEW


@pytest.mark.parametrize("body", [{}, {"to_status": "SOMEWHERE"}, {"to_status": None}])
def test_transition_validates_the_body(lab_client, idea, body):
    response = lab_client.post(f"/api/v1/ideas/{idea.pk}/transitions", body, JSON)
    assert code(response) == (422, "validation_error")


def test_transition_of_a_draft_or_missing_idea_is_not_found(lab_client):
    draft = IdeaFactory()
    assert code(move(lab_client, draft, S.IN_REVIEW)) == (404, "not_found")
    missing = IdeaFactory.build(status=S.IN_REVIEW)
    assert code(move(lab_client, missing, S.REVIEW_CLOSED)) == (404, "not_found")


def test_curation_needs_a_session(idea):
    anonymous = Client()
    assert move(anonymous, idea, S.REVIEW_CLOSED).status_code == 401
    assert undo(anonymous, idea).status_code == 401
    assert history(anonymous, idea).status_code == 401


# --- POST /ideas/{id}/transitions/revert --------------------------------------------------------


def test_revert_answers_with_the_detail(lab_client, idea):
    move(lab_client, idea, S.REVIEW_CLOSED)
    response = undo(lab_client, idea, "A votação foi encerrada por engano.")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "IN_REVIEW" and body["voting_open"] is True
    assert body["author"] is not None and body["can_revert"] is False


@pytest.mark.parametrize("justification", [None, "", "   "])
def test_revert_needs_a_justification(lab_client, idea, justification):
    move(lab_client, idea, S.REVIEW_CLOSED)
    assert code(undo(lab_client, idea, justification)) == (422, "validation_error")


def test_nothing_to_revert(lab_client, idea):
    assert code(undo(lab_client, idea)) == (409, "nothing_to_revert")


def test_revert_of_a_hidden_idea(lab_client, idea):
    move(lab_client, idea, S.REVIEW_CLOSED)
    type(idea).objects.filter(pk=idea.pk).update(is_hidden=True)
    assert code(undo(lab_client, idea)) == (409, "idea_hidden")


def test_revert_is_for_the_lab(lab_client, not_lab, idea):
    move(lab_client, idea, S.REVIEW_CLOSED)
    assert code(undo(not_lab, idea)) == (403, "forbidden")


# --- GET /ideas/{id}/status-history -------------------------------------------------------------


def test_history_lists_every_change(lab_client, idea):
    move(lab_client, idea, S.REVIEW_CLOSED)
    undo(lab_client, idea, "Engano")
    response = history(lab_client, idea)
    assert response.status_code == 200
    changes = response.json()
    assert [(c["from_status"], c["to_status"], c["is_revert"]) for c in changes] == [
        ("DRAFT", "IN_REVIEW", False),
        ("IN_REVIEW", "REVIEW_CLOSED", False),
        ("REVIEW_CLOSED", "IN_REVIEW", True),
    ]
    publication, closing, reverted = changes
    assert set(publication) == {
        "from_status",
        "to_status",
        "actor",
        "actor_role",
        "actor_is_author",
        "is_revert",
        "justification",
        "created_at",
    }
    assert publication["actor"] == {"id": str(idea.author.pk), "name": idea.author.full_name}
    assert (publication["actor_role"], publication["actor_is_author"]) == ("AUTHOR", True)
    assert closing["actor"]["id"] == str(lab_client.user.pk)
    assert (closing["actor_role"], closing["actor_is_author"]) == ("LAB", False)
    assert (closing["justification"], reverted["justification"]) == (None, "Engano")


def test_history_is_for_the_lab(not_lab, idea):
    assert code(history(not_lab, idea)) == (403, "forbidden")


def test_history_of_a_draft_is_not_found(lab_client):
    assert code(history(lab_client, IdeaFactory())) == (404, "not_found")


# --- Fields of the detail ----------------------------------------------------------------------


def test_curation_fields_are_empty_for_everyone_else(lab_client, not_lab, idea):
    move(lab_client, idea, S.REVIEW_CLOSED)
    body = not_lab.get(f"/api/v1/ideas/{idea.pk}").json()
    assert (body["allowed_transitions"], body["can_revert"]) == ([], False)


def test_curation_fields_for_the_lab(lab_client, idea):
    body = lab_client.get(f"/api/v1/ideas/{idea.pk}").json()
    assert sorted(body["allowed_transitions"]) == ["REVIEW_CLOSED", "SENT_TO_MANAGEMENT"]
    assert body["can_revert"] is False


# --- Hide and restore ----------------------------------------------------------------------------


def hide(client, target, kind="ideas", justification="Fora do tema."):
    body = {} if justification is None else {"justification": justification}
    return client.post(f"/api/v1/{kind}/{target.pk}/hide", body, JSON)


def restore(client, target, kind="ideas", body=None):
    return client.post(f"/api/v1/{kind}/{target.pk}/restore", body or {}, JSON)


def test_hide_and_restore_an_idea(lab_client, idea):
    response = hide(lab_client, idea)
    assert response.status_code == 200
    assert response.json()["is_hidden"] is True
    assert response.json()["allowed_transitions"] == []
    assert code(hide(lab_client, idea)) == (409, "already_hidden")
    assert code(move(lab_client, idea, S.REVIEW_CLOSED)) == (409, "idea_hidden")

    response = restore(lab_client, idea, body={"justification": "Revisto."})
    assert response.status_code == 200 and response.json()["is_hidden"] is False
    assert code(restore(lab_client, idea)) == (409, "not_hidden")
    assert list(ModerationAction.objects.values_list("action", "justification")) == [
        ("HIDE", "Fora do tema."),
        ("RESTORE", "Revisto."),
    ]


def test_restore_without_a_body(lab_client, idea):
    hide(lab_client, idea)
    response = lab_client.post(f"/api/v1/ideas/{idea.pk}/restore", content_type=JSON)
    assert response.status_code == 200


@pytest.mark.parametrize("justification", [None, "", "   "])
def test_hide_needs_a_justification(lab_client, idea, justification):
    comment = CommentFactory(idea=idea)
    assert code(hide(lab_client, idea, justification=justification))[0] == 422
    assert code(hide(lab_client, comment, "comments", justification))[0] == 422
    assert not ModerationAction.objects.exists()


def test_hide_and_restore_a_comment(lab_client, idea):
    comment = CommentFactory(idea=idea, text="Texto ofensivo")
    CommentFactory(idea=idea, parent=comment, text="Resposta")
    response = hide(lab_client, comment, "comments")
    assert response.status_code == 200
    body = response.json()
    assert (body["id"], body["hidden"], body["text"]) == (str(comment.pk), True, "Texto ofensivo")

    reader = logged_in(UserFactory()).get(f"/api/v1/ideas/{idea.pk}/comments").json()
    assert (reader[0]["hidden"], reader[0]["text"], reader[0]["author"]) == (True, None, None)
    assert reader[0]["replies"][0]["text"] == "Resposta"

    response = restore(lab_client, comment, "comments")
    assert response.status_code == 200 and response.json()["hidden"] is False


def test_moderation_is_for_the_lab(not_lab, idea):
    comment = CommentFactory(idea=idea)
    for kind, target in (("ideas", idea), ("comments", comment)):
        assert code(hide(not_lab, target, kind)) == (403, "forbidden")
        assert code(restore(not_lab, target, kind)) == (403, "forbidden")
    assert not ModerationAction.objects.exists()


def test_moderation_of_missing_targets(lab_client):
    assert code(hide(lab_client, IdeaFactory.build())) == (404, "not_found")
    assert code(hide(lab_client, CommentFactory.build(), "comments")) == (404, "not_found")
    assert code(hide(lab_client, IdeaFactory())) == (404, "not_found")  # someone's draft
