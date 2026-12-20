"""Ideas, attachments and AI evaluation never tell who the author is (T049; FR-060, SC-006)."""

import pytest

from apps.ideas.models import IdeaStatus
from tests.conftest import logged_in
from tests.factories import AIEvaluationFactory, IdeaFactory

ORIGINAL_NAME = "proposta_zenobia.pdf"


@pytest.fixture
def idea(secret_author, attach):
    idea = IdeaFactory(author=secret_author, status=IdeaStatus.IN_REVIEW)
    attach(idea, original_name=ORIGINAL_NAME)
    AIEvaluationFactory(idea=idea, done=True)
    return idea


def responses(client, idea):
    base = f"/api/v1/ideas/{idea.pk}"
    download = f"/api/v1/attachments/{idea.attachments.get().pk}/download"
    json = "application/json"
    return {
        "list": client.get("/api/v1/ideas"),
        "mine": client.get("/api/v1/ideas/mine"),
        "detail": client.get(base),
        "edit": client.patch(base, {"title": "x"}, json),
        "delete": client.delete(base),
        "publish": client.post(f"{base}/publish"),
        "attach": client.post(f"{base}/attachments"),
        "detach": client.delete(f"{base}/attachments/{idea.attachments.get().pk}"),
        "download": client.get(download),
        "evaluation": client.get(f"{base}/ai-evaluation"),
        "ask": client.post(f"{base}/ai-evaluation"),
    }


def test_nothing_reveals_the_author(outsider, idea, assert_anonymous):
    answers = responses(outsider, idea)
    assert answers["list"].json()["count"] == 1
    assert answers["detail"].status_code == answers["download"].status_code == 200
    assert answers["evaluation"].status_code == 404
    for response in answers.values():
        assert_anonymous(response, ORIGINAL_NAME)


def test_nothing_distinguishes_this_idea_from_any_other(outsider, idea):
    """No flag may hint at the author: only the values that identify the idea itself differ."""
    body = outsider.get(f"/api/v1/ideas/{idea.pk}").json()
    assert (body["author"], body["editable"], body["content_version"]) == (None, False, None)
    assert outsider.get("/api/v1/ideas").json()["items"][0]["author"] is None


def test_the_author_and_the_lab_see_it(secret_author, lab_client, idea):
    for client in (logged_in(secret_author), lab_client):
        assert client.get(f"/api/v1/ideas/{idea.pk}").json()["author"]["name"] == (
            secret_author.full_name
        )


def test_visible_to_everyone_once_revealed_except_the_file_name(outsider, secret_author, idea):
    idea.author_revealed = True
    idea.save()
    response = outsider.get(f"/api/v1/ideas/{idea.pk}")
    assert response.json()["author"]["name"] == secret_author.full_name
    assert ORIGINAL_NAME not in response.text


def test_creating_an_idea_and_reading_the_configuration_tell_nothing(
    outsider, idea, assert_anonymous
):
    """The routes that never carry another person's idea are checked too (T146)."""
    created = outsider.post(
        "/api/v1/ideas", {"title": "Outra ideia", "description": "Texto."}, "application/json"
    )
    config = outsider.get("/api/v1/config")

    assert (created.status_code, config.status_code) == (201, 200)
    assert created.json()["author"]["name"] == outsider.user.full_name
    for response in (created, config):
        assert_anonymous(response)
