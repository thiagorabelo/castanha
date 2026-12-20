"""`GET/POST /ideas/{id}/comments` (T085; contracts/api.md, FR-040 to FR-045)."""

import pytest

from apps.ideas.models import IdeaStatus
from tests.conftest import logged_in
from tests.factories import CommentFactory, IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
JSON = "application/json"


def post(client, idea, text="Um comentário.", **extra):
    return client.post(f"/api/v1/ideas/{idea.pk}/comments", {"text": text, **extra}, JSON)


def listing(client, idea):
    return client.get(f"/api/v1/ideas/{idea.pk}/comments")


def code(response):
    return response.status_code, response.json()["code"]


@pytest.fixture
def idea():
    return IdeaFactory(status=IdeaStatus.IN_REVIEW)


def test_post_creates_a_comment_and_answers_with_it(user_client, idea):
    response = post(user_client, idea, "  Ótima ideia.  ")
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "parent_id", "hidden", "author", "text", "created_at", "replies"}
    assert body["text"] == "Ótima ideia."
    assert (body["parent_id"], body["hidden"], body["replies"]) == (None, False, [])
    assert body["author"] == {"id": str(user_client.user.pk), "name": user_client.user.full_name}


def test_post_a_reply(user_client, idea):
    parent = CommentFactory(idea=idea)
    response = post(user_client, idea, "Resposta.", parent_id=str(parent.pk))
    assert response.status_code == 201
    assert response.json()["parent_id"] == str(parent.pk)


def test_the_list_is_a_tree_oldest_first(user_client, idea):
    first = CommentFactory(idea=idea, text="primeiro")
    reply = CommentFactory(idea=idea, parent=first, text="resposta")
    second = CommentFactory(idea=idea, text="segundo")
    body = listing(user_client, idea).json()
    assert [item["id"] for item in body] == [str(first.pk), str(second.pk)]
    assert [item["id"] for item in body[0]["replies"]] == [str(reply.pk)]
    assert body[0]["replies"][0]["parent_id"] == str(first.pk)
    assert body[0]["replies"][0]["replies"] == []


def test_a_hidden_comment_is_returned_without_text_or_author(user_client, idea):
    hidden = CommentFactory(idea=idea, is_hidden=True, text="ofensivo")
    reply = CommentFactory(idea=idea, parent=hidden, text="resposta preservada")
    [node] = listing(user_client, idea).json()
    assert node["hidden"] is True
    assert (node["author"], node["text"]) == (None, None)
    assert node["id"] == str(hidden.pk)
    assert [item["text"] for item in node["replies"]] == ["resposta preservada"]
    assert node["replies"][0]["id"] == str(reply.pk)
    assert "ofensivo" not in listing(user_client, idea).content.decode()


def test_the_lab_gets_the_hidden_comment(lab_client, idea):
    hidden = CommentFactory(idea=idea, is_hidden=True, text="ofensivo")
    [node] = listing(lab_client, idea).json()
    assert (node["hidden"], node["text"], node["author"]["name"]) == (
        True,
        "ofensivo",
        hidden.author.full_name,
    )


def test_discussion_closed(user_client):
    archived = IdeaFactory(status=IdeaStatus.ARCHIVED)
    CommentFactory(idea=archived, text="ainda visível")
    assert code(post(user_client, archived)) == (409, "discussion_closed")
    assert [item["text"] for item in listing(user_client, archived).json()] == ["ainda visível"]


@pytest.mark.parametrize("status", [IdeaStatus.IN_EXECUTION, IdeaStatus.IMPLEMENTED])
def test_a_reply_is_refused_too_when_closed(user_client, status):
    closed = IdeaFactory(status=status)
    parent = CommentFactory(idea=closed)
    assert code(post(user_client, closed, parent_id=str(parent.pk))) == (409, "discussion_closed")


@pytest.mark.parametrize("text", ["", "   ", "x" * 5001, None, 7])
def test_invalid_text(user_client, idea, text):
    assert code(post(user_client, idea, text)) == (422, "validation_error")


def test_the_text_may_be_exactly_5000_characters(user_client, idea):
    assert post(user_client, idea, "x" * 5000).status_code == 201


def test_a_reply_to_another_idea_is_refused(user_client, idea):
    elsewhere = CommentFactory(idea=IdeaFactory(status=IdeaStatus.IN_REVIEW))
    assert code(post(user_client, idea, parent_id=str(elsewhere.pk))) == (422, "validation_error")


def test_an_unknown_or_malformed_parent_is_refused(user_client, idea):
    assert post(user_client, idea, parent_id="not-an-id").status_code == 422
    assert code(post(user_client, idea, parent_id="2a3c7c3e-3b6a-4a5e-8f0a-5c1d2e3f4a5b")) == (
        422,
        "validation_error",
    )


def test_a_draft_or_hidden_idea_is_not_found_for_others(user_client):
    draft = IdeaFactory()
    hidden = IdeaFactory(status=IdeaStatus.IN_REVIEW, is_hidden=True)
    for idea in (draft, hidden):
        assert code(post(user_client, idea)) == (404, "not_found")
        assert code(listing(user_client, idea)) == (404, "not_found")


def test_the_lab_may_comment_on_a_hidden_idea_and_others_with_access_may_not(lab_client):
    hidden = IdeaFactory(status=IdeaStatus.IN_REVIEW, is_hidden=True)
    assert post(lab_client, hidden).status_code == 201
    assert code(post(logged_in(hidden.author), hidden)) == (409, "discussion_closed")


def test_a_missing_idea_is_not_found(user_client):
    assert (
        user_client.get("/api/v1/ideas/2a3c7c3e-3b6a-4a5e-8f0a-5c1d2e3f4a5b/comments").status_code
        == 404
    )


def test_both_routes_need_a_session(client, idea):
    assert post(client, idea).status_code == 401
    assert listing(client, idea).status_code == 401


def test_the_author_of_the_idea_looks_like_everyone_else(idea):
    CommentFactory(idea=idea, author=idea.author, text="do autor")
    CommentFactory(idea=idea, text="de outra pessoa")
    for node in listing(logged_in(UserFactory()), idea).json():
        assert set(node) == {"id", "parent_id", "hidden", "author", "text", "created_at", "replies"}
        assert set(node["author"]) == {"id", "name"}


def test_the_list_is_not_cached(user_client, idea):
    assert "no-cache" in listing(user_client, idea)["Cache-Control"]
