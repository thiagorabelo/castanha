"""Every cell of the visibility matrix in contracts/api.md (T014, FR-060)."""

import pytest

from apps.accounts.policies import can_use_admin
from apps.ideas.models import IdeaStatus
from apps.ideas.policies import (
    can_see_ai_evaluation,
    can_see_author,
    can_see_original_filename,
    can_view_idea,
)
from tests.factories import IdeaFactory, UserFactory

S = IdeaStatus
PUBLISHED = [status for status in S if status != S.DRAFT]
AFTER_REVIEW = [status for status in PUBLISHED if status != S.IN_REVIEW]
READERS = {
    "management": {"is_management": True},
    "staff": {},
}
LAB = {
    "lab": {"is_lab": True},
    "lab+management": {"is_lab": True, "is_management": True},
}


def idea(status, **kwargs):
    return IdeaFactory.build(status=status, **kwargs)


@pytest.mark.parametrize("flags", READERS.values(), ids=READERS)
def test_author_is_hidden_from_readers_until_revealed(flags):
    user = UserFactory.build(**flags)
    assert not can_see_author(user, idea(S.IN_REVIEW))
    assert can_see_author(user, idea(S.IN_REVIEW, author_revealed=True))
    for status in AFTER_REVIEW:
        assert can_see_author(user, idea(status))


@pytest.mark.parametrize("flags", LAB.values(), ids=LAB)
def test_lab_always_sees_the_author(flags):
    user = UserFactory.build(**flags)
    for status in PUBLISHED:
        assert can_see_author(user, idea(status))


def test_author_always_sees_itself():
    for status in S:
        own = idea(status)
        assert can_see_author(own.author, own)


def test_visibility():
    author, staff, management, lab = (
        UserFactory.build(),
        UserFactory.build(),
        UserFactory.build(is_management=True),
        UserFactory.build(is_lab=True),
    )

    def viewers(target):
        people = {"author": author, "staff": staff, "management": management, "lab": lab}
        return {name for name, person in people.items() if can_view_idea(person, target)}

    assert viewers(idea(S.DRAFT, author=author)) == {"author"}
    for status in PUBLISHED:
        assert viewers(idea(status, author=author)) == {"author", "staff", "management", "lab"}
        assert viewers(idea(status, author=author, is_hidden=True)) == {"author", "lab"}


@pytest.mark.parametrize("policy", [can_see_original_filename, can_see_ai_evaluation])
def test_author_and_lab_only(policy):
    for status in PUBLISHED:
        target = idea(status)
        assert policy(target.author, target)
        for flags in LAB.values():
            assert policy(UserFactory.build(**flags), target)
        for flags in READERS.values():  # even after the author is revealed
            assert not policy(UserFactory.build(**flags), target)
    draft = idea(S.DRAFT)
    assert policy(draft.author, draft)
    assert not policy(UserFactory.build(is_lab=True), draft)


def test_the_admin_does_not_change_the_policy():
    """The API never asks who may use the admin: the role alone decides (plan.md, FR-326)."""
    member = UserFactory.build(is_lab=True)
    assert can_use_admin(member)
    draft = idea(S.DRAFT)
    assert not can_view_idea(member, draft)
    assert not can_see_ai_evaluation(member, draft)

    it = UserFactory.build(email="ti1@tre-pi.example")
    target = idea(S.IN_REVIEW)
    assert not can_use_admin(it)
    assert not can_see_author(it, target)
    assert not can_see_original_filename(it, target)
    assert not can_see_ai_evaluation(it, target)


@pytest.mark.parametrize("is_active", [True, False])
@pytest.mark.parametrize("is_lab", [True, False])
@pytest.mark.parametrize("is_management", [True, False])
def test_the_admin_is_for_active_lab_members(is_active, is_lab, is_management):
    user = UserFactory.build(is_active=is_active, is_lab=is_lab, is_management=is_management)
    expected = is_active and is_lab
    assert can_use_admin(user) is expected
    assert user.is_staff is expected
    assert user.has_perm("ideas.change_idea") is expected
    assert user.has_module_perms("ideas") is expected
