"""The `seed_ideas` command (T097; quickstart 4.6)."""

import pytest
from django.core.management import CommandError, call_command

from apps.accounts.models import User
from apps.ideas.models import Idea, IdeaStatus

pytestmark = pytest.mark.django_db


def test_creates_the_count_asked_for():
    call_command("seed_ideas", count=40)
    assert Idea.objects.count() == 40


def test_ideas_are_published_with_a_mix_of_statuses_and_votes():
    call_command("seed_ideas", count=200)
    ideas = Idea.objects.all()
    assert not ideas.filter(status=IdeaStatus.DRAFT).exists()
    assert ideas.filter(published_at__isnull=True).count() == 0
    assert ideas.values("status").distinct().count() >= 3
    assert ideas.filter(vote_count=0).exists()
    assert ideas.filter(vote_count__gt=0).exists()


def test_text_is_searchable_in_portuguese():
    call_command("seed_ideas", count=100)
    assert Idea.objects.filter(search_vector__isnull=False).count() == 100


def test_authors_are_fake_users_only():
    call_command("seed_ideas", count=20)
    assert User.objects.count() >= 1
    assert not User.objects.filter(is_lab=True).exists()
    assert all(user.email.endswith(".example") for user in User.objects.all())


def test_running_again_adds_more():
    call_command("seed_ideas", count=10)
    call_command("seed_ideas", count=10)
    assert Idea.objects.count() == 20


@pytest.mark.parametrize("count", [0, -5])
def test_refuses_a_count_that_is_not_positive(count):
    with pytest.raises(CommandError):
        call_command("seed_ideas", count=count)
    assert Idea.objects.count() == 0
