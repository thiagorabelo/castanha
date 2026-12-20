"""Every cell of the visibility matrix in contracts/api.md (T014, FR-060)."""

import pytest

from apps.accounts.policies import has_emergency_access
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


def test_emergency_access_does_not_change_the_policy(settings):
    user = UserFactory.build()
    settings.EMERGENCY_ADMIN_USERS = [user.email]
    target = idea(S.IN_REVIEW)
    assert has_emergency_access(user)
    assert not can_see_author(user, target)
    assert not can_see_original_filename(user, target)
    assert not can_see_ai_evaluation(user, target)
    assert not can_view_idea(user, idea(S.DRAFT))


def test_emergency_access_comes_only_from_the_configuration(settings):
    user = UserFactory.build(is_lab=True, is_management=True)
    assert not has_emergency_access(user)
    assert not (user.is_staff or user.has_perm("ideas.change_idea") or user.has_module_perms("x"))
    settings.EMERGENCY_ADMIN_USERS = [user.email]
    assert user.is_staff and user.has_perm("ideas.change_idea") and user.has_module_perms("ideas")
    user.is_active = False
    assert not has_emergency_access(user)
    assert not user.has_perm("ideas.change_idea")
