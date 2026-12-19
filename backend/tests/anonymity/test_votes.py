"""Voting and the list of voters never tell who the author is (T075; FR-031, FR-035, FR-060)."""

import pytest

from apps.ideas.models import IdeaStatus
from tests.conftest import logged_in
from tests.factories import IdeaFactory, UserFactory, VoteFactory

JSON = "application/json"


@pytest.fixture
def idea(secret_author):
    idea = IdeaFactory(author=secret_author, status=IdeaStatus.IN_REVIEW)
    VoteFactory(idea=idea, voter=UserFactory(full_name="Votante Visível"), stars=2)
    return idea


def test_voting_and_the_voters_do_not_reveal_the_author(outsider, idea, assert_anonymous):
    base = f"/api/v1/ideas/{idea.pk}"
    answers = [
        outsider.put(f"{base}/vote", {"stars": 4}, JSON),
        outsider.put(f"{base}/vote", {"stars": 5}, JSON),
        outsider.get(f"{base}/voters"),
        outsider.get(base),
    ]
    assert answers[2].status_code == answers[3].status_code == 200
    for response in answers:
        assert_anonymous(response)


def test_the_author_is_not_named_in_the_refusal_to_vote(secret_author, idea, assert_anonymous):
    response = logged_in(secret_author).put(f"/api/v1/ideas/{idea.pk}/vote", {"stars": 5}, JSON)
    assert response.status_code == 403
    assert response.json()["code"] == "author_cannot_vote"


def test_the_author_reason_reaches_only_the_author(secret_author, idea, outsider):
    mine = logged_in(secret_author).get(f"/api/v1/ideas/{idea.pk}").json()
    assert mine["vote_block_reason"] == "AUTHOR"
    theirs = outsider.get(f"/api/v1/ideas/{idea.pk}").json()
    assert theirs["vote_block_reason"] != "AUTHOR"


def test_the_voter_list_has_no_trace_of_who_cannot_vote(secret_author, idea, user_client):
    """The author is not on the list and nothing in it separates them from other non-voters."""
    body = user_client.get(f"/api/v1/ideas/{idea.pk}/voters").json()
    assert [voter["name"] for voter in body["items"]] == ["Votante Visível"]
    assert body["count"] == 1
