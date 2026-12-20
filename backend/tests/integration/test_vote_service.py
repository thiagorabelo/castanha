"""The vote service: swap, concurrency, closing and the denormalized totals (T073; R8)."""

import threading
from datetime import timedelta

import pytest
from django.db import connection
from django.db.models import Sum
from django.utils import timezone

from apps.community.models import Vote
from apps.community.services import cast_vote, recalculated_totals
from apps.ideas.models import Idea, IdeaStatus
from config.errors import DomainError
from tests.factories import IdeaFactory, UserFactory, VoteFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def idea():
    return IdeaFactory(status=IdeaStatus.IN_REVIEW)


def totals(idea):
    idea.refresh_from_db()
    return idea.vote_sum, idea.vote_count


def assert_consistent(idea):
    """The fields kept on the idea match what the votes say (research R8)."""
    expected = Vote.objects.filter(idea=idea).aggregate(total=Sum("stars"))["total"] or 0
    count = Vote.objects.filter(idea=idea).count()
    assert totals(idea) == (expected, count) == recalculated_totals(idea)


def test_first_vote_counts():
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    voter = UserFactory()
    result = cast_vote(voter, idea, 4)
    assert (result.average, result.vote_count, result.my_vote) == (4.0, 1, 4)
    assert totals(idea) == (4, 1)


def test_changing_the_vote_does_not_count_twice(idea):
    voter = UserFactory()
    cast_vote(voter, idea, 5)
    result = cast_vote(voter, idea, 2)
    assert (result.average, result.vote_count, result.my_vote) == (2.0, 1, 2)
    assert Vote.objects.filter(idea=idea, voter=voter).count() == 1
    assert_consistent(idea)


def test_repeating_the_same_vote_changes_nothing(idea):
    voter = UserFactory()
    cast_vote(voter, idea, 3)
    stamp = Vote.objects.get().updated_at
    cast_vote(voter, idea, 3)
    assert Vote.objects.get().updated_at == stamp
    assert totals(idea) == (3, 1)


def test_average_has_one_decimal_place(idea):
    for stars in (5, 4, 4):
        cast_vote(UserFactory(), idea, stars)
    assert cast_vote(UserFactory(), idea, 1).average == 3.5


@pytest.mark.parametrize("stars", [0, 6, -1])
def test_stars_outside_one_to_five_are_refused(idea, stars):
    with pytest.raises(DomainError) as error:
        cast_vote(UserFactory(), idea, stars)
    assert error.value.status == 422
    assert not Vote.objects.exists()


@pytest.mark.parametrize(
    "status", [s for s in IdeaStatus if s not in (IdeaStatus.IN_REVIEW, IdeaStatus.DRAFT)]
)
def test_closed_voting_refuses_new_and_changed_votes(status):
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    voter = UserFactory()
    cast_vote(voter, idea, 5)
    Idea.objects.filter(pk=idea.pk).update(status=status)
    with pytest.raises(DomainError) as error:
        cast_vote(voter, idea, 1)
    assert (error.value.status, error.value.code) == (409, "voting_closed")
    with pytest.raises(DomainError):
        cast_vote(UserFactory(), idea, 1)
    assert totals(idea) == (5, 1)


def test_each_block_has_its_own_code(settings, idea):
    cases = {
        "author_cannot_vote": (idea.author, 403),
        "lab_cannot_vote": (UserFactory(lab=True), 403),
    }
    panel = UserFactory()
    settings.EMERGENCY_ADMIN_USERS = [panel.email]
    cases["emergency_admin_cannot_vote"] = (panel, 403)
    for code, (user, status) in cases.items():
        with pytest.raises(DomainError) as error:
            cast_vote(user, idea, 3)
        assert (error.value.status, error.value.code) == (status, code)
    assert not Vote.objects.exists()


def test_votes_given_before_joining_the_lab_stay_and_count_but_cannot_change(idea):
    voter = UserFactory()
    cast_vote(voter, idea, 5)
    voter.is_lab = True
    voter.save()
    with pytest.raises(DomainError):
        cast_vote(voter, idea, 1)
    assert totals(idea) == (5, 1)


def test_a_former_member_voting_before_leaving_is_kept(idea):
    voter = UserFactory()
    VoteFactory(idea=idea, voter=voter, stars=4)
    idea.vote_sum, idea.vote_count = 4, 1
    idea.save()
    assert_consistent(idea)


def test_consistency_after_a_sequence_of_votes_and_swaps(idea):
    voters = [UserFactory() for _ in range(6)]
    for index, voter in enumerate(voters):
        cast_vote(voter, idea, index % 5 + 1)
        assert_consistent(idea)
    for index, voter in enumerate(voters):
        cast_vote(voter, idea, (index * 2) % 5 + 1)
        assert_consistent(idea)


@pytest.mark.django_db(transaction=True)
def test_concurrent_votes_on_the_same_idea_are_all_counted():
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    voters = [UserFactory() for _ in range(8)]
    failures = []

    def vote(voter, stars):
        try:
            cast_vote(voter, idea, stars)
        except Exception as error:  # noqa: BLE001 - reported below
            failures.append(error)
        finally:
            connection.close()

    threads = [
        threading.Thread(target=vote, args=(voter, index % 5 + 1))
        for index, voter in enumerate(voters)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not failures
    assert_consistent(idea)
    assert totals(idea)[1] == 8


@pytest.mark.django_db(transaction=True)
def test_concurrent_swaps_by_the_same_voter_leave_one_vote():
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    voter = UserFactory()
    failures = []

    def vote(stars):
        try:
            cast_vote(voter, idea, stars)
        except Exception as error:  # noqa: BLE001
            failures.append(error)
        finally:
            connection.close()

    threads = [threading.Thread(target=vote, args=(stars,)) for stars in (1, 2, 3, 4, 5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not failures
    assert Vote.objects.filter(idea=idea).count() == 1
    assert_consistent(idea)


def test_a_former_member_may_vote_on_a_newer_idea():
    from apps.accounts.models import RoleGrant
    from tests.factories import RoleGrantFactory

    user = UserFactory()
    RoleGrantFactory(subject=user)
    grant = RoleGrantFactory(subject=user, action=RoleGrant.Action.REVOKE)
    RoleGrant.objects.filter(pk=grant.pk).update(created_at=timezone.now() - timedelta(days=5))
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)  # published now, after the exit
    assert cast_vote(user, idea, 5).my_vote == 5
