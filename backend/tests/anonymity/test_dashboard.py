"""The dashboard keeps the author of an idea in review unknown to Management (T128; FR-085).

FR-060, FR-061; research R7, SC-006.
"""

import pytest

from apps.ideas.lifecycle import revert, transition
from apps.ideas.models import ActorRole, IdeaStatus
from tests.conftest import logged_in
from tests.factories import (
    AIEvaluationFactory,
    CommentFactory,
    IdeaFactory,
    UserFactory,
    VoteFactory,
)

S = IdeaStatus
ROUTES = [
    "/api/v1/dashboard/ranking",
    "/api/v1/dashboard/status-counts",
    "/api/v1/dashboard/participation",
]


@pytest.fixture
def manager(db):
    """Management without the Laboratório."""
    return logged_in(UserFactory(management=True))


@pytest.fixture
def idea(secret_author):
    idea = IdeaFactory(author=secret_author)
    transition(idea, S.IN_REVIEW, secret_author, ActorRole.AUTHOR)
    AIEvaluationFactory(idea=idea, done=True)
    VoteFactory(idea=idea)
    # The author's own comment is the one legitimate place for the name (FR-041, FR-042);
    # the dashboard has no comments, so a leak would come from somewhere else.
    CommentFactory(idea=idea, author=secret_author)
    return idea


def test_the_dashboard_does_not_reveal_the_author_to_management(manager, idea, assert_anonymous):
    for url in ROUTES:
        response = manager.get(url)
        assert response.status_code == 200
        assert_anonymous(response)
    [item] = manager.get(ROUTES[0]).json()["items"]
    assert item["author"] is None


def test_the_lab_sees_the_author_in_the_dashboard(idea, secret_author):
    lab = logged_in(UserFactory(lab=True))
    [item] = lab.get(ROUTES[0]).json()["items"]
    assert item["author"]["name"] == secret_author.full_name


def test_both_roles_see_the_author_because_the_lab_prevails(idea, secret_author):
    both = logged_in(UserFactory(lab=True, management=True))
    [item] = both.get(ROUTES[0]).json()["items"]
    assert item["author"]["name"] == secret_author.full_name


def test_management_sees_its_own_idea_author(secret_author, idea):
    secret_author.is_management = True
    secret_author.save(update_fields=["is_management"])
    [item] = logged_in(secret_author).get(ROUTES[0]).json()["items"]
    assert item["author"]["name"] == secret_author.full_name


def test_after_reopening_the_author_stays_visible(manager, idea, secret_author):
    lab = UserFactory(lab=True)
    transition(idea, S.REVIEW_CLOSED, lab, ActorRole.LAB)
    revert(idea, lab, "Encerrada por engano")
    assert idea.status == S.IN_REVIEW
    [item] = manager.get(ROUTES[0]).json()["items"]
    assert item["author"]["name"] == secret_author.full_name
