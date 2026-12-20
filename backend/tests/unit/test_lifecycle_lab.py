"""The Laboratório in the state machine and the revert (T104; FR-070, FR-071, FR-088, R6)."""

import pytest

from apps.community.services import cast_vote
from apps.ideas import lifecycle
from apps.ideas.lifecycle import (
    IdeaHidden,
    InvalidTransition,
    RoleNotAllowed,
    allowed_transitions,
    can_revert,
    revert,
    transition,
)
from apps.ideas.models import ActorRole, Idea, IdeaStatus, StatusChange
from config.errors import DomainError
from tests.factories import IdeaFactory, StatusChangeFactory, UserFactory, VoteFactory

pytestmark = pytest.mark.django_db
S = IdeaStatus
R = ActorRole

# FR-071, written here independently of the code.
LAB_PAIRS = {
    (S.IN_REVIEW, S.REVIEW_CLOSED),
    (S.IN_REVIEW, S.SENT_TO_MANAGEMENT),
    (S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT),
    (S.SENT_TO_MANAGEMENT, S.PRIORITIZED),
    (S.PRIORITIZED, S.IN_EXECUTION),
    (S.IN_EXECUTION, S.IMPLEMENTED),
    (S.REVIEW_CLOSED, S.ARCHIVED),
    (S.SENT_TO_MANAGEMENT, S.ARCHIVED),
}


@pytest.fixture
def lab():
    return UserFactory(lab=True)


def published(**fields):
    """An idea in review with the record of its publication, as the real flow leaves it."""
    idea = IdeaFactory(**fields)
    transition(idea, S.IN_REVIEW, idea.author, R.AUTHOR)
    return idea


def test_the_lab_table_is_the_one_of_fr_071():
    assert lifecycle.TRANSITIONS[R.LAB] == LAB_PAIRS


@pytest.mark.parametrize("origin", S)
@pytest.mark.parametrize("target", S)
def test_every_status_pair_for_the_lab(origin, target, lab):
    idea = IdeaFactory(status=origin)
    if (origin, target) in LAB_PAIRS:
        change = transition(idea, target, lab, R.LAB)
        assert idea.status == target
        assert (change.from_status, change.to_status, change.actor_role) == (origin, target, "LAB")
        return
    with pytest.raises((InvalidTransition, RoleNotAllowed)):
        transition(idea, target, lab, R.LAB)
    idea.refresh_from_db()
    assert idea.status == origin
    assert not StatusChange.objects.exists()


@pytest.mark.parametrize("target", [S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT])
def test_leaving_review_reveals_the_author(target, lab):
    idea = IdeaFactory(status=S.IN_REVIEW)
    assert not idea.author_revealed
    transition(idea, target, lab, R.LAB)
    assert idea.author_revealed and idea.revealed_at
    assert not idea.voting_open


@pytest.mark.parametrize("role", [R.AUTHOR, R.MANAGEMENT])
def test_lab_pairs_are_refused_to_other_roles(role):
    idea = IdeaFactory(status=S.IN_REVIEW, author__is_management=True)
    with pytest.raises(RoleNotAllowed):
        transition(idea, S.REVIEW_CLOSED, idea.author, role)


def test_hidden_ideas_do_not_move(lab):
    idea = IdeaFactory(status=S.REVIEW_CLOSED, is_hidden=True)
    with pytest.raises(IdeaHidden):
        transition(idea, S.SENT_TO_MANAGEMENT, lab, R.LAB)


# --- Revert (FR-088) ----------------------------------------------------------------------------


def test_revert_goes_back_one_status_at_a_time_but_never_to_draft(lab):
    idea = published()
    forward = [
        transition(idea, target, lab, R.LAB)
        for target in (S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT, S.PRIORITIZED)
    ]
    for undone, expected in zip(
        reversed(forward), [S.SENT_TO_MANAGEMENT, S.REVIEW_CLOSED, S.IN_REVIEW], strict=True
    ):
        change = revert(idea, lab, "Engano")
        assert idea.status == expected
        assert change.is_revert and change.reverts == undone
        assert (change.from_status, change.to_status) == (undone.to_status, undone.from_status)
        assert (change.actor, change.actor_role, change.justification) == (lab, "LAB", "Engano")
    with pytest.raises(DomainError) as refused:
        revert(idea, lab, "De novo")
    assert (refused.value.status, refused.value.code) == (409, "nothing_to_revert")
    idea.refresh_from_db()
    assert idea.status == S.IN_REVIEW
    assert StatusChange.objects.filter(is_revert=True).count() == 3


def test_the_publication_cannot_be_reverted(lab):
    idea = published()
    with pytest.raises(DomainError) as refused:
        revert(idea, lab, "Despublicar")
    assert refused.value.code == "nothing_to_revert"
    assert not can_revert(lab, idea)


def test_an_idea_without_records_has_nothing_to_revert(lab):
    with pytest.raises(DomainError) as refused:
        revert(IdeaFactory(status=S.REVIEW_CLOSED), lab, "Engano")
    assert refused.value.code == "nothing_to_revert"


def test_reopening_keeps_votes_and_the_author_revealed(lab):
    idea = published()
    for stars in (5, 3):
        cast_vote(UserFactory(), idea, stars)
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    revealed_at, published_at = idea.revealed_at, idea.published_at

    revert(idea, lab, "Encerrada por engano")
    assert idea.status == S.IN_REVIEW and idea.voting_open
    assert (idea.vote_count, idea.vote_sum) == (2, 8)
    assert idea.votes.count() == 2
    assert (idea.author_revealed, idea.revealed_at, idea.published_at) == (
        True,
        revealed_at,
        published_at,
    )
    assert cast_vote(UserFactory(), idea, 1).vote_count == 3


def test_closing_again_after_reopening_can_be_reverted(lab):
    idea = published()
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    revert(idea, lab, "Engano")
    again = transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    change = revert(idea, lab, "Engano de novo")
    assert change.reverts == again and idea.status == S.IN_REVIEW


def test_a_change_made_by_management_is_reverted_by_the_lab(lab):
    """Scenario 5 of US5: back to the status before the prioritization."""
    idea = IdeaFactory(status=S.PRIORITIZED)
    StatusChangeFactory(idea=idea, from_status=S.DRAFT, to_status=S.IN_REVIEW)
    prioritized = StatusChangeFactory(
        idea=idea,
        from_status=S.REVIEW_CLOSED,
        to_status=S.PRIORITIZED,
        actor=UserFactory(management=True),
        actor_role=R.MANAGEMENT,
    )
    change = revert(idea, lab, "Prioridade revista")
    assert change.reverts == prioritized
    assert idea.status == S.REVIEW_CLOSED


@pytest.mark.parametrize("justification", ["", "   ", None])
def test_the_justification_is_required(lab, justification):
    idea = published()
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    with pytest.raises(DomainError) as refused:
        revert(idea, lab, justification)
    assert (refused.value.status, refused.value.code) == (422, "validation_error")
    idea.refresh_from_db()
    assert idea.status == S.REVIEW_CLOSED
    assert not StatusChange.objects.filter(is_revert=True).exists()


def test_the_justification_is_stored_without_surrounding_spaces(lab):
    idea = published()
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    assert revert(idea, lab, "  Engano  ").justification == "Engano"


def test_revert_is_refused_while_the_idea_is_hidden(lab):
    idea = published()
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    Idea.objects.filter(pk=idea.pk).update(is_hidden=True)
    with pytest.raises(IdeaHidden):
        revert(idea, lab, "Engano")
    assert not can_revert(lab, Idea.objects.get(pk=idea.pk))


@pytest.mark.parametrize("who", ["author", "management", "server"])
def test_only_the_lab_reverts(lab, who):
    idea = published()
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    actor = {
        "author": idea.author,
        "management": UserFactory(management=True),
        "server": UserFactory(),
    }[who]
    with pytest.raises(RoleNotAllowed):
        revert(idea, actor, "Engano")
    assert not can_revert(actor, idea)


def test_a_lab_member_reverts_on_their_own_idea_and_it_is_recorded():
    idea = published(author__is_lab=True)
    transition(idea, S.REVIEW_CLOSED, idea.author, R.LAB)
    change = revert(idea, idea.author, "Engano")
    assert change.actor_is_author is True


def test_votes_on_the_reopened_idea_are_the_old_ones(lab):
    idea = published()
    VoteFactory(idea=idea, stars=4)
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    revert(idea, lab, "Engano")
    assert idea.votes.get().stars == 4


# --- What the page offers to the Laboratório ----------------------------------------------------


@pytest.mark.parametrize("status", S)
def test_allowed_transitions_follow_the_table(lab, status):
    idea = IdeaFactory(status=status)
    expected = {target for origin, target in LAB_PAIRS if origin == status}
    assert set(allowed_transitions(lab, idea)) == expected


def test_nothing_is_allowed_on_a_hidden_idea(lab):
    assert allowed_transitions(lab, IdeaFactory(status=S.IN_REVIEW, is_hidden=True)) == []


@pytest.mark.parametrize("who", ["server", "management"])
def test_others_are_offered_no_lab_transition(who):
    user = UserFactory(management=who == "management")
    assert allowed_transitions(user, IdeaFactory(status=S.IN_REVIEW)) == []


def test_can_revert_after_a_lab_change(lab):
    idea = published()
    assert not can_revert(lab, idea)
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    assert can_revert(lab, idea)
    revert(idea, lab, "Engano")
    assert not can_revert(lab, idea)
