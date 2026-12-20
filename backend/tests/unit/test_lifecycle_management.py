"""Management in the state machine (T124; FR-086 to FR-088, data-model.md, research R6)."""

import pytest

from apps.ideas import lifecycle
from apps.ideas.lifecycle import (
    IdeaHidden,
    InvalidTransition,
    RoleNotAllowed,
    allowed_transitions,
    can_prioritize,
    resolve_role,
    revert,
    transition,
)
from apps.ideas.models import ActorRole, IdeaStatus, StatusChange
from tests.factories import IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
S = IdeaStatus
R = ActorRole

# FR-086, written here independently of the code.
MANAGEMENT_PAIRS = {
    (S.IN_REVIEW, S.PRIORITIZED),
    (S.REVIEW_CLOSED, S.PRIORITIZED),
    (S.SENT_TO_MANAGEMENT, S.PRIORITIZED),
}
PRIORITIZABLE = {origin for origin, _ in MANAGEMENT_PAIRS}


@pytest.fixture
def manager():
    return UserFactory(management=True)


@pytest.fixture
def both():
    return UserFactory(lab=True, management=True)


def published(**fields):
    idea = IdeaFactory(**fields)
    transition(idea, S.IN_REVIEW, idea.author, R.AUTHOR)
    return idea


def test_the_management_table_is_the_one_of_fr_086():
    assert lifecycle.TRANSITIONS[R.MANAGEMENT] == MANAGEMENT_PAIRS


@pytest.mark.parametrize("origin", S)
@pytest.mark.parametrize("target", S)
def test_every_status_pair_for_management(origin, target, manager):
    idea = IdeaFactory(status=origin)
    if (origin, target) in MANAGEMENT_PAIRS:
        change = transition(idea, target, manager, R.MANAGEMENT)
        assert idea.status == S.PRIORITIZED
        assert (change.from_status, change.actor_role) == (origin, "MANAGEMENT")
        return
    with pytest.raises((InvalidTransition, RoleNotAllowed)):
        transition(idea, target, manager, R.MANAGEMENT)
    idea.refresh_from_db()
    assert idea.status == origin
    assert not StatusChange.objects.exists()


def test_prioritizing_from_review_closes_the_vote_and_reveals_the_author(manager):
    idea = published()
    assert idea.voting_open and not idea.author_revealed
    transition(idea, S.PRIORITIZED, manager, R.MANAGEMENT)
    assert idea.status == S.PRIORITIZED and not idea.voting_open
    assert idea.author_revealed and idea.revealed_at


def test_management_without_the_role_is_refused():
    idea = IdeaFactory(status=S.REVIEW_CLOSED)
    with pytest.raises(RoleNotAllowed):
        transition(idea, S.PRIORITIZED, UserFactory(lab=True), R.MANAGEMENT)


@pytest.mark.parametrize("origin", sorted(PRIORITIZABLE))
def test_hidden_ideas_are_not_prioritized(origin, manager):
    idea = IdeaFactory(status=origin, is_hidden=True)
    with pytest.raises(IdeaHidden):
        transition(idea, S.PRIORITIZED, manager, R.MANAGEMENT)
    assert not can_prioritize(manager, idea)


def test_management_prioritizes_its_own_idea(manager):
    """FR-086: allowed, and the record says the author did it."""
    idea = published(author=manager)
    change = transition(idea, S.PRIORITIZED, manager, R.MANAGEMENT)
    assert change.actor_is_author and change.actor_role == R.MANAGEMENT


def test_management_cannot_revert(manager):
    idea = published()
    transition(idea, S.PRIORITIZED, manager, R.MANAGEMENT)
    with pytest.raises(RoleNotAllowed):
        revert(idea, manager, "Engano")


def test_the_lab_reverts_a_prioritization_by_management(manager):
    """FR-088: back to the exact status before it, with the vote reopened if it was in review."""
    idea = published()
    prioritized = transition(idea, S.PRIORITIZED, manager, R.MANAGEMENT)
    change = revert(idea, UserFactory(lab=True), "Prioridade revista")
    assert change.reverts == prioritized
    assert idea.status == S.IN_REVIEW and idea.voting_open
    assert idea.author_revealed


# --- can_prioritize and allowed_transitions ----------------------------------------------------


@pytest.mark.parametrize("origin", S)
def test_can_prioritize_only_from_the_three_statuses(origin, manager):
    assert can_prioritize(manager, IdeaFactory(status=origin)) == (origin in PRIORITIZABLE)


@pytest.mark.parametrize("flags", [{}, {"lab": True}])
def test_can_prioritize_is_for_management(flags):
    assert not can_prioritize(UserFactory(**flags), IdeaFactory(status=S.REVIEW_CLOSED))


def test_allowed_transitions_stay_those_of_the_lab(manager, both):
    """Management uses `can_prioritize`; the list is the curation panel of the Laboratório."""
    idea = IdeaFactory(status=S.IN_REVIEW)
    assert allowed_transitions(manager, idea) == []
    assert allowed_transitions(both, idea) == [S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT]
    assert can_prioritize(both, idea)


# --- Both roles and `as_role` (data-model.md, plan.md) -----------------------------------------


@pytest.mark.parametrize(
    ("origin", "target", "expected"),
    [
        (S.IN_REVIEW, S.REVIEW_CLOSED, R.LAB),
        (S.SENT_TO_MANAGEMENT, S.PRIORITIZED, R.LAB),
        (S.IN_REVIEW, S.PRIORITIZED, R.MANAGEMENT),
        (S.REVIEW_CLOSED, S.PRIORITIZED, R.MANAGEMENT),
    ],
)
def test_both_roles_act_as_lab_unless_only_management_may(both, origin, target, expected):
    idea = IdeaFactory(status=origin)
    assert resolve_role(both, idea, target) == expected
    assert transition(idea, target, both, resolve_role(both, idea, target)).actor_role == expected


def test_the_chosen_role_is_the_one_recorded(both):
    """FR-087: SENT_TO_MANAGEMENT → PRIORITIZED is open to both; `as_role` decides."""
    for role in (R.LAB, R.MANAGEMENT):
        idea = IdeaFactory(status=S.SENT_TO_MANAGEMENT)
        assert resolve_role(both, idea, S.PRIORITIZED, role) == role
        assert transition(idea, S.PRIORITIZED, both, role).actor_role == role


def test_both_roles_prioritizing_from_review_as_lab_is_refused(both):
    idea = IdeaFactory(status=S.IN_REVIEW)
    with pytest.raises(RoleNotAllowed):
        transition(idea, S.PRIORITIZED, both, R.LAB)


@pytest.mark.parametrize(
    ("flags", "expected"),
    [({"lab": True}, R.LAB), ({"management": True}, R.MANAGEMENT), ({}, None)],
)
def test_one_role_is_resolved_to_itself(flags, expected):
    idea = IdeaFactory(status=S.REVIEW_CLOSED)
    assert resolve_role(UserFactory(**flags), idea, S.PRIORITIZED) == expected


def test_a_role_not_held_is_refused():
    idea = IdeaFactory(status=S.REVIEW_CLOSED)
    with pytest.raises(RoleNotAllowed):
        resolve_role(UserFactory(lab=True), idea, S.PRIORITIZED, R.MANAGEMENT)
    with pytest.raises(RoleNotAllowed):
        resolve_role(UserFactory(management=True), idea, S.ARCHIVED, R.LAB)
    with pytest.raises(RoleNotAllowed):
        resolve_role(UserFactory(), idea, S.PRIORITIZED, R.AUTHOR)
