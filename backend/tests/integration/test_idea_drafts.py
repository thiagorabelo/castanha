"""Draft services (T039; FR-011, FR-019 to FR-024, SC-003)."""

import pytest
from kombu.exceptions import OperationalError

from apps.ai_evaluation.models import AIEvaluation
from apps.ai_evaluation.services import request_evaluation
from apps.ideas import services
from apps.ideas.models import Idea, IdeaStatus, StatusChange
from apps.notifications.models import Notification
from apps.notifications.services import notify
from config.errors import DomainError
from tests.factories import AIEvaluationFactory, IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_saved_at_once_without_asking_the_ai():
    author = UserFactory()
    idea = services.create_idea(author, title="Filas", description="Texto")
    idea.refresh_from_db()
    assert (idea.status, idea.content_version, idea.author) == ("DRAFT", 1, author)
    assert not AIEvaluation.objects.exists()


def test_content_version_grows_at_each_change_only():
    idea = IdeaFactory(title="A", description="B")
    for fields, version in (
        ({"title": "C"}, 2),
        ({"title": "C", "description": "B"}, 2),
        ({"description": "D"}, 3),
        ({}, 3),
    ):
        services.update_idea(idea.author, idea, **fields)
        idea.refresh_from_db()
        assert idea.content_version == version


@pytest.mark.parametrize("enabled", [True, False])
@pytest.mark.parametrize("status", [None, "PENDING", "RUNNING", "FAILED"])
def test_publishing_never_depends_on_the_ai(settings, enabled, status):
    settings.AI_ENABLED = enabled
    idea = IdeaFactory()
    if status:
        AIEvaluationFactory(idea=idea, status=status)
    services.publish_idea(idea.author, idea)
    assert idea.status == IdeaStatus.IN_REVIEW and idea.published_at
    assert StatusChange.objects.get().actor_role == "AUTHOR"
    assert AIEvaluation.objects.count() == bool(status)  # still there, and goes on


@pytest.mark.django_db(transaction=True)
def test_asking_works_with_the_queue_down(monkeypatch):
    def down(*args, **kwargs):
        raise OperationalError("redis")

    monkeypatch.setattr("apps.ai_evaluation.tasks.evaluate_idea.apply_async", down)
    idea = IdeaFactory()
    evaluation, created = request_evaluation(idea.author, idea)
    assert created and evaluation.status == "PENDING"


def test_deleting_a_draft_that_already_sent_an_email():
    idea = IdeaFactory()
    AIEvaluationFactory(idea=idea, done=True)
    notify(recipient=idea.author, reason=Notification.Reason.AI_EVALUATION_READY, idea=idea)
    services.delete_idea(idea.author, idea)
    assert not Idea.objects.exists()
    assert not Notification.objects.exists() and not AIEvaluation.objects.exists()


def test_stale_instance_does_not_allow_a_late_edit():
    """The status is checked on the locked row, not on what the caller read before."""
    idea = IdeaFactory()
    services.publish_idea(idea.author, Idea.objects.get(pk=idea.pk))
    for action in (
        lambda: services.update_idea(idea.author, idea, title="x"),
        lambda: services.delete_idea(idea.author, idea),
    ):
        with pytest.raises(DomainError) as error:
            action()
        assert error.value.code == "not_editable"


def test_the_ai_never_changes_the_order(user_client):
    ideas = [IdeaFactory(status=IdeaStatus.IN_REVIEW) for _ in range(3)]
    expected = [str(idea.pk) for idea in reversed(ideas)]

    def listed():
        return [item["id"] for item in user_client.get("/api/v1/ideas").json()["items"]]

    assert listed() == expected
    AIEvaluationFactory(idea=ideas[0], done=True, cost_score=5, feasibility_score=5)
    AIEvaluationFactory(idea=ideas[1], status="FAILED")
    assert listed() == expected
