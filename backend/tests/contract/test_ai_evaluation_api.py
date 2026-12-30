"""GET and POST /ideas/{id}/ai-evaluation (T048; contracts/api.md)."""

import pytest

from apps.ai_evaluation.models import AIEvaluation
from apps.ideas.models import IdeaStatus
from tests.conftest import logged_in
from tests.factories import AIEvaluationFactory, AttachmentFactory, IdeaFactory

pytestmark = pytest.mark.django_db
DISCLAIMER = "Avaliação gerada automaticamente por IA; é apenas uma orientação."


def url(idea):
    return f"/api/v1/ideas/{idea.pk}/ai-evaluation"


@pytest.fixture
def draft(user_client):
    return IdeaFactory(author=user_client.user)


def test_ask_and_ask_again(user_client, draft):
    first = user_client.post(url(draft))
    assert first.status_code == 202
    body = first.json()
    assert body == {
        "status": "PENDING",
        "cost_score": None,
        "feasibility_score": None,
        "execution_score": None,
        "suggestions": None,
        "skipped_attachments": [],
        "outdated": False,
        "requested_at": body["requested_at"],
        "completed_at": None,
        "disclaimer": DISCLAIMER,
    }
    second = user_client.post(url(draft))
    assert (second.status_code, second.json()) == (200, body)
    assert AIEvaluation.objects.count() == 1


def test_the_version_of_the_prompt_is_not_exposed(user_client, lab_client):
    idea = IdeaFactory(author=user_client.user, status=IdeaStatus.IN_REVIEW)
    AIEvaluationFactory(idea=idea, done=True, prompt_version_id=1)
    for client in (user_client, lab_client):
        response = client.get(url(idea))
        assert response.status_code == 200
        assert set(response.json()) == {
            "status", "cost_score", "feasibility_score", "execution_score", "suggestions",
            "skipped_attachments", "outdated", "requested_at", "completed_at", "disclaimer",
        }  # fmt: skip
        assert "prompt" not in response.text


def test_none_yet(user_client, draft):
    response = user_client.get(url(draft))
    assert (response.status_code, response.content) == (204, b"")


def test_the_most_recent_one_with_the_names_the_author_knows(user_client, draft):
    AttachmentFactory(idea=draft, original_name="demo.mp4", display_name="anexo-1.mp4")
    AIEvaluationFactory(idea=draft, status="FAILED")
    AIEvaluationFactory(idea=draft, done=True, skipped_attachments=["anexo-1.mp4", "anexo-2.mp4"])
    body = user_client.get(url(draft)).json()
    assert (body["status"], body["cost_score"], body["execution_score"]) == ("DONE", 4, 0)
    assert body["suggestions"] == "Detalhe os custos."
    assert body["skipped_attachments"] == ["demo.mp4", "anexo-2.mp4"]  # the second was deleted
    assert body["disclaimer"] == DISCLAIMER


def test_outdated_after_an_edit(user_client, draft):
    AIEvaluationFactory(idea=draft, done=True)
    user_client.patch(f"/api/v1/ideas/{draft.pk}", {"title": "x"}, "application/json")
    assert user_client.get(url(draft)).json()["outdated"] is True


def test_failed_is_visible_without_the_internal_reason(user_client, draft):
    AIEvaluationFactory(idea=draft, status="FAILED", failure_reason="http_400")
    response = user_client.get(url(draft))
    assert response.json()["status"] == "FAILED"
    assert "http_400" not in response.text


def test_who_sees_and_who_asks(user_client, lab_client, management_client):
    idea = IdeaFactory(status=IdeaStatus.PRIORITIZED)
    AIEvaluationFactory(idea=idea, status="FAILED")
    for client in (user_client, management_client):
        assert client.get(url(idea)).status_code == 404
        assert client.post(url(idea)).status_code == 404
    assert lab_client.get(url(idea)).status_code == 200
    assert lab_client.post(url(idea)).status_code == 403
    assert lab_client.get(url(IdeaFactory())).status_code == 404  # someone else's draft
    assert AIEvaluation.objects.count() == 1


def test_after_the_publication_only_a_failure_can_be_retried():
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    client = logged_in(idea.author)

    def ask():
        response = client.post(url(idea))
        return response.status_code, response.json().get("code")

    assert ask() == (409, "evaluation_not_allowed")
    AIEvaluationFactory(idea=idea, status="FAILED")
    assert ask() == (202, None)
    AIEvaluation.objects.filter(status="PENDING").delete()
    AIEvaluationFactory(idea=idea, done=True)
    assert ask() == (409, "evaluation_not_allowed")


def test_saving_never_asks(user_client):
    user_client.post("/api/v1/ideas", {"title": "a", "description": "b"}, "application/json")
    assert not AIEvaluation.objects.exists()
