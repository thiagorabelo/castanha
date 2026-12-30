"""`vote_block_reason`: the order of research R12 (T072; FR-031, FR-036, FR-304)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import RoleGrant
from apps.community.policies import VoteBlock, vote_block_reason
from apps.ideas.models import IdeaStatus
from tests.factories import IdeaFactory, RoleGrantFactory, UserFactory

pytestmark = pytest.mark.django_db
NOW = timezone.now()


def in_review(**fields):
    return IdeaFactory(status=IdeaStatus.IN_REVIEW, published_at=NOW - timedelta(days=10), **fields)


def left_lab(user, days_ago):
    """A grant followed by the revocation, `days_ago` days back."""
    RoleGrantFactory(subject=user)
    grant = RoleGrantFactory(subject=user, action=RoleGrant.Action.REVOKE)
    RoleGrant.objects.filter(pk=grant.pk).update(created_at=NOW - timedelta(days=days_ago))


def test_a_regular_server_may_vote_while_the_idea_is_in_review():
    assert vote_block_reason(UserFactory(), in_review()) is None


@pytest.mark.parametrize(
    "status", [status for status in IdeaStatus if status != IdeaStatus.IN_REVIEW]
)
def test_voting_is_closed_outside_review(status):
    idea = IdeaFactory(status=status)
    assert vote_block_reason(UserFactory(), idea) == VoteBlock.VOTING_CLOSED


def test_the_author_may_not_vote():
    idea = in_review()
    assert vote_block_reason(idea.author, idea) == VoteBlock.AUTHOR


def test_lab_members_may_not_vote_even_with_the_management_role():
    assert vote_block_reason(UserFactory(lab=True), in_review()) == VoteBlock.LAB
    assert vote_block_reason(UserFactory(lab=True, management=True), in_review()) == VoteBlock.LAB


def test_management_alone_may_vote():
    assert vote_block_reason(UserFactory(management=True), in_review()) is None


def test_it_without_the_role_may_vote():
    assert vote_block_reason(UserFactory(email="ti1@tre-pi.example"), in_review()) is None


def test_there_are_only_four_reasons_in_this_order():
    assert VoteBlock.values == ["VOTING_CLOSED", "AUTHOR", "LAB", "FORMER_LAB"]


def test_a_former_member_may_not_vote_on_ideas_published_before_leaving():
    user = UserFactory()
    left_lab(user, days_ago=1)
    assert vote_block_reason(user, in_review()) == VoteBlock.FORMER_LAB


def test_a_former_member_may_vote_on_ideas_published_after_leaving():
    user = UserFactory()
    left_lab(user, days_ago=30)
    assert vote_block_reason(user, in_review()) is None


def test_the_most_recent_exit_counts():
    user = UserFactory()
    left_lab(user, days_ago=30)
    left_lab(user, days_ago=2)
    assert vote_block_reason(user, in_review()) == VoteBlock.FORMER_LAB


def test_a_reopened_vote_keeps_the_block_because_published_at_does_not_change():
    user = UserFactory()
    left_lab(user, days_ago=1)
    idea = in_review()  # reopened: IN_REVIEW again, with the old publication date
    assert vote_block_reason(user, idea) == VoteBlock.FORMER_LAB


def test_the_reasons_follow_the_order_of_research_r12():
    closed_author_lab = UserFactory(lab=True)
    idea = IdeaFactory(author=closed_author_lab, status=IdeaStatus.REVIEW_CLOSED)
    assert vote_block_reason(closed_author_lab, idea) == VoteBlock.VOTING_CLOSED

    author_lab = UserFactory(lab=True)
    assert vote_block_reason(author_lab, in_review(author=author_lab)) == VoteBlock.AUTHOR

    back_in_lab = UserFactory(lab=True)
    left_lab(back_in_lab, days_ago=1)
    assert vote_block_reason(back_in_lab, in_review()) == VoteBlock.LAB
