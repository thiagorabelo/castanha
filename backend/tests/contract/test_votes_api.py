"""`PUT /ideas/{id}/vote` and `GET /ideas/{id}/voters` (T074; contracts/api.md, FR-030 to 037)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import RoleGrant
from apps.ideas.models import IdeaStatus
from tests.conftest import logged_in
from tests.factories import IdeaFactory, RoleGrantFactory, UserFactory, VoteFactory

pytestmark = pytest.mark.django_db
JSON = "application/json"


def vote(client, idea, stars):
    return client.put(f"/api/v1/ideas/{idea.pk}/vote", {"stars": stars}, JSON)


def code(response):
    return response.status_code, response.json()["code"]


@pytest.fixture
def idea():
    return IdeaFactory(status=IdeaStatus.IN_REVIEW)


def test_vote_answers_with_average_count_and_own_vote(user_client, idea):
    response = vote(user_client, idea, 4)
    assert response.status_code == 200
    assert response.json() == {"average": 4.0, "vote_count": 1, "my_vote": 4}


def test_voting_again_is_idempotent_and_changing_swaps(user_client, idea):
    assert vote(user_client, idea, 4).json() == vote(user_client, idea, 4).json()
    assert vote(user_client, idea, 2).json() == {"average": 2.0, "vote_count": 1, "my_vote": 2}


@pytest.mark.parametrize("stars", [0, 6, "x", None])
def test_invalid_stars(user_client, idea, stars):
    assert code(vote(user_client, idea, stars))[0] == 422


def test_voting_closed(user_client):
    closed = IdeaFactory(status=IdeaStatus.REVIEW_CLOSED)
    assert code(vote(user_client, closed, 3)) == (409, "voting_closed")


def test_author_cannot_vote(idea):
    assert code(vote(logged_in(idea.author), idea, 3)) == (403, "author_cannot_vote")


def test_lab_cannot_vote(lab_client, idea):
    assert code(vote(lab_client, idea, 3)) == (403, "lab_cannot_vote")


def test_it_without_the_role_may_vote(idea):
    """Access to the admin is no longer a reason of its own (FR-304)."""
    client = logged_in(UserFactory(email="ti1@tre-pi.example"))
    assert vote(client, idea, 3).status_code == 200
    body = client.get(f"/api/v1/ideas/{idea.pk}").json()
    assert (body["can_vote"], body["vote_block_reason"]) == (True, None)


def test_former_lab_cannot_vote_on_an_idea_published_before_leaving(idea):
    user = UserFactory()
    RoleGrantFactory(subject=user)
    RoleGrantFactory(subject=user, action=RoleGrant.Action.REVOKE)
    assert code(vote(logged_in(user), idea, 3)) == (403, "former_lab_cannot_vote")


def test_former_lab_may_vote_after_leaving():
    user = UserFactory()
    RoleGrantFactory(subject=user)
    grant = RoleGrantFactory(subject=user, action=RoleGrant.Action.REVOKE)
    RoleGrant.objects.filter(pk=grant.pk).update(created_at=timezone.now() - timedelta(days=1))
    newer = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    assert vote(logged_in(user), newer, 5).status_code == 200


def test_a_draft_or_hidden_idea_is_not_found_for_others(user_client):
    draft = IdeaFactory()
    hidden = IdeaFactory(status=IdeaStatus.IN_REVIEW, is_hidden=True)
    for idea in (draft, hidden):
        assert code(vote(user_client, idea, 3)) == (404, "not_found")
        assert user_client.get(f"/api/v1/ideas/{idea.pk}/voters").status_code == 404


def test_vote_needs_a_session(client, idea):
    assert vote(client, idea, 3).status_code == 401


def test_the_detail_carries_my_vote_and_can_vote(user_client, idea):
    before = user_client.get(f"/api/v1/ideas/{idea.pk}").json()
    assert (before["my_vote"], before["can_vote"], before["vote_block_reason"]) == (
        None,
        True,
        None,
    )
    vote(user_client, idea, 5)
    after = user_client.get(f"/api/v1/ideas/{idea.pk}").json()
    assert (after["my_vote"], after["average"], after["vote_count"]) == (5, 5.0, 1)
    assert after["can_vote"] is True


def test_the_detail_explains_why_not(lab_client, idea):
    body = lab_client.get(f"/api/v1/ideas/{idea.pk}").json()
    assert (body["can_vote"], body["vote_block_reason"], body["my_vote"]) == (False, "LAB", None)


def test_the_detail_of_a_closed_idea(user_client):
    closed = IdeaFactory(status=IdeaStatus.REVIEW_CLOSED)
    body = user_client.get(f"/api/v1/ideas/{closed.pk}").json()
    assert (body["can_vote"], body["vote_block_reason"]) == (False, "VOTING_CLOSED")


def test_voters_are_listed_by_name_without_stars(user_client, idea):
    for name, stars in (("Carla", 5), ("Ana", 1), ("Bruno", 3)):
        VoteFactory(idea=idea, voter=UserFactory(full_name=name), stars=stars)
    response = user_client.get(f"/api/v1/ideas/{idea.pk}/voters")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert [voter["name"] for voter in body["items"]] == ["Ana", "Bruno", "Carla"]
    assert all(set(voter) == {"id", "name"} for voter in body["items"])


def test_voters_are_paginated(user_client, idea):
    for _ in range(3):
        VoteFactory(idea=idea)
    body = user_client.get(f"/api/v1/ideas/{idea.pk}/voters?limit=2").json()
    assert (len(body["items"]), body["count"]) == (2, 3)


def test_nobody_gets_the_stars_of_someone_else(lab_client, management_client):
    """Not even a Laboratório member who wrote the idea and sees the votes in the admin."""
    author = UserFactory(lab=True)
    idea = IdeaFactory(author=author, status=IdeaStatus.IN_REVIEW)
    voter = UserFactory(full_name="Votante Reservado")
    VoteFactory(idea=idea, voter=voter, stars=1)
    for client in (lab_client, management_client, logged_in(author), logged_in(UserFactory())):
        detail = client.get(f"/api/v1/ideas/{idea.pk}")
        voters = client.get(f"/api/v1/ideas/{idea.pk}/voters")
        assert detail.json()["my_vote"] is None
        assert "stars" not in voters.text
        assert "Votante Reservado" in voters.text
    mine = logged_in(voter).get(f"/api/v1/ideas/{idea.pk}").json()
    assert mine["my_vote"] == 1
