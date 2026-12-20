"""The transition engine (T015, research R6)."""

import pytest

from apps.ideas import lifecycle
from apps.ideas.lifecycle import IdeaHidden, InvalidTransition, RoleNotAllowed, transition
from apps.ideas.models import ActorRole, IdeaStatus, StatusChange
from tests.factories import IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
S = IdeaStatus
R = ActorRole


@pytest.fixture
def lab_table(monkeypatch):
    """The Laboratory rows arrive with US5; the engine is exercised with two of them."""
    table = {
        **lifecycle.TRANSITIONS,
        R.LAB: {(S.IN_REVIEW, S.REVIEW_CLOSED), (S.REVIEW_CLOSED, S.IN_REVIEW)},
    }
    monkeypatch.setattr(lifecycle, "TRANSITIONS", table)


def test_author_publishes():
    idea = IdeaFactory()
    change = transition(idea, S.IN_REVIEW, idea.author, R.AUTHOR)
    for current in (idea, type(idea).objects.get(pk=idea.pk)):
        assert current.status == S.IN_REVIEW
        assert current.published_at is not None
        assert current.author_revealed is False
    assert StatusChange.objects.get() == change
    assert (change.from_status, change.to_status) == (S.DRAFT, S.IN_REVIEW)
    assert (change.actor, change.actor_role, change.actor_is_author) == (
        idea.author,
        "AUTHOR",
        True,
    )
    assert change.is_revert is False


def test_the_author_only_publishes():
    assert lifecycle.TRANSITIONS[R.AUTHOR] == {(S.DRAFT, S.IN_REVIEW)}


@pytest.mark.parametrize("origin", S)
@pytest.mark.parametrize("target", S)
def test_pairs_outside_the_table_are_refused(origin, target):
    if (origin, target) == (S.DRAFT, S.IN_REVIEW):
        return
    idea = IdeaFactory(status=origin)
    # A pair of another role is refused by role; one of no role, as an invalid transition.
    of_another_role = any((origin, target) in pairs for pairs in lifecycle.TRANSITIONS.values())
    with pytest.raises(RoleNotAllowed if of_another_role else InvalidTransition):
        transition(idea, target, idea.author, R.AUTHOR)
    idea.refresh_from_db()
    assert idea.status == origin
    assert not StatusChange.objects.exists()


def test_the_role_must_belong_to_the_actor(lab_table):
    with pytest.raises(RoleNotAllowed):
        transition(IdeaFactory(), S.IN_REVIEW, UserFactory(), R.AUTHOR)
    for role in (R.LAB, R.MANAGEMENT):
        idea = IdeaFactory(status=S.IN_REVIEW)
        with pytest.raises(RoleNotAllowed):
            transition(idea, S.REVIEW_CLOSED, idea.author, role)


def test_a_transition_of_another_role_is_refused(lab_table):
    idea = IdeaFactory(status=S.IN_REVIEW)
    with pytest.raises(RoleNotAllowed):
        transition(idea, S.REVIEW_CLOSED, idea.author, R.AUTHOR)
    draft = IdeaFactory(author__is_lab=True)
    with pytest.raises(RoleNotAllowed):
        transition(draft, S.IN_REVIEW, draft.author, R.LAB)


def test_hidden_ideas_do_not_move(lab_table):
    idea = IdeaFactory(status=S.IN_REVIEW, is_hidden=True)
    with pytest.raises(IdeaHidden):
        transition(idea, S.REVIEW_CLOSED, UserFactory(lab=True), R.LAB)


def test_leaving_review_reveals_the_author_for_good(lab_table):
    idea = IdeaFactory(status=S.IN_REVIEW)
    lab = UserFactory(lab=True)
    change = transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    assert idea.author_revealed and idea.revealed_at
    assert change.actor_is_author is False
    revealed_at, published_at = idea.revealed_at, idea.published_at

    transition(idea, S.IN_REVIEW, lab, R.LAB)  # reopened
    assert idea.author_revealed and idea.revealed_at == revealed_at
    transition(idea, S.REVIEW_CLOSED, lab, R.LAB)
    assert (idea.revealed_at, idea.published_at) == (revealed_at, published_at)


def test_actor_is_author_also_for_the_lab(lab_table):
    idea = IdeaFactory(status=S.IN_REVIEW, author__is_lab=True)
    change = transition(idea, S.REVIEW_CLOSED, idea.author, R.LAB)
    assert (change.actor_role, change.actor_is_author) == ("LAB", True)


def test_the_stored_state_wins_over_a_stale_object():
    idea = IdeaFactory()
    stale = type(idea).objects.get(pk=idea.pk)
    transition(idea, S.IN_REVIEW, idea.author, R.AUTHOR)
    with pytest.raises(InvalidTransition):
        transition(stale, S.IN_REVIEW, idea.author, R.AUTHOR)
    assert StatusChange.objects.count() == 1
