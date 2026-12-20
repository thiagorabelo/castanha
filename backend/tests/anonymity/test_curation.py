"""Curation never reveals an author still in review, and keeps a revealed one visible (T110).

FR-060, FR-061, FR-074; research R7.
"""

import pytest
from django.core import mail

from apps.curation.services import hide_comment
from apps.ideas.lifecycle import revert, transition
from apps.ideas.models import ActorRole, IdeaStatus
from apps.notifications import tasks
from apps.notifications.models import Notification
from tests.factories import CommentFactory, IdeaFactory, UserFactory

JSON = "application/json"
S = IdeaStatus


@pytest.fixture(autouse=True)
def _settings(settings):
    settings.EMAIL_FROM = "catalogo@tre-pi.example"


@pytest.fixture
def lab(db):
    return UserFactory(lab=True)


@pytest.fixture
def idea(secret_author):
    idea = IdeaFactory(author=secret_author)
    transition(idea, S.IN_REVIEW, secret_author, ActorRole.AUTHOR)
    return idea


def sent_messages():
    for pk in Notification.objects.values_list("pk", flat=True):
        tasks.send_notification(str(pk))
    return [str(message.message()) for message in mail.outbox]


def test_the_hidden_comment_email_does_not_reveal_the_idea_author(lab, idea, assert_anonymous):
    commenter = UserFactory()
    hide_comment(lab, CommentFactory(idea=idea, author=commenter), "Fora do tema.")
    [message] = sent_messages()
    assert commenter.email in message
    assert_anonymous(message)


def test_restricted_routes_tell_outsiders_nothing(outsider, idea, assert_anonymous):
    comment = CommentFactory(idea=idea)
    base = f"/api/v1/ideas/{idea.pk}"
    answers = [
        outsider.get(f"{base}/status-history"),
        outsider.post(f"{base}/transitions", {"to_status": "REVIEW_CLOSED"}, JSON),
        outsider.post(f"{base}/transitions/revert", {"justification": "x"}, JSON),
        outsider.post(f"{base}/hide", {"justification": "x"}, JSON),
        outsider.post(f"{base}/restore", {}, JSON),
        outsider.post(f"/api/v1/comments/{comment.pk}/hide", {"justification": "x"}, JSON),
        outsider.post(f"/api/v1/comments/{comment.pk}/restore", {}, JSON),
        outsider.get("/api/v1/users", {"q": "Zenobia"}),
        *[
            answer
            for role in ("lab", "management")
            for answer in (
                outsider.get(f"/api/v1/roles/{role}"),
                outsider.post(f"/api/v1/roles/{role}", {"user_id": str(idea.author_id)}, JSON),
                outsider.delete(f"/api/v1/roles/{role}/{idea.author_id}"),
            )
        ],
    ]
    assert {answer.status_code for answer in answers} == {403}
    for answer in answers:
        assert_anonymous(answer)


def test_the_detail_carries_no_curation_hint(outsider, idea, assert_anonymous):
    response = outsider.get(f"/api/v1/ideas/{idea.pk}")
    body = response.json()
    assert (body["allowed_transitions"], body["can_revert"], body["author"]) == ([], False, None)
    assert_anonymous(response)


def test_the_author_stays_visible_after_closing_and_reopening(outsider, lab, idea, secret_author):
    transition(idea, S.REVIEW_CLOSED, lab, ActorRole.LAB)
    revert(idea, lab, "Encerrada por engano.")
    assert idea.status == S.IN_REVIEW

    detail = outsider.get(f"/api/v1/ideas/{idea.pk}").json()
    catalog = outsider.get("/api/v1/ideas").json()["items"]
    expected = {"id": str(secret_author.pk), "name": secret_author.full_name}
    assert detail["author"] == expected
    assert [item["author"] for item in catalog if item["id"] == str(idea.pk)] == [expected]
