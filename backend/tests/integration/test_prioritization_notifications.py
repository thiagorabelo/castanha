"""`MANAGEMENT_PRIORITIZED` and the author's e-mail (T125; FR-073, contracts/notifications.md)."""

import pytest

from apps.ideas.lifecycle import transition
from apps.ideas.models import ActorRole, IdeaStatus
from apps.notifications.models import Notification
from tests.factories import IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
S = IdeaStatus
Reason = Notification.Reason


@pytest.fixture
def lab_members():
    return [UserFactory(lab=True), UserFactory(lab=True)]


@pytest.fixture
def manager():
    return UserFactory(management=True, full_name="Gestora Priorizadora")


def published(**fields):
    idea = IdeaFactory(title="Horta no estacionamento", **fields)
    transition(idea, S.IN_REVIEW, idea.author, ActorRole.AUTHOR)
    return idea


def recipients(reason):
    return set(Notification.objects.filter(reason=reason).values_list("recipient", flat=True))


def test_the_author_and_each_lab_member_are_emailed(lab_members, manager):
    idea = published()
    transition(idea, S.PRIORITIZED, manager, ActorRole.MANAGEMENT)
    assert recipients(Reason.STATUS_CHANGED) == {idea.author.pk}
    assert recipients(Reason.MANAGEMENT_PRIORITIZED) == {member.pk for member in lab_members}


def test_the_lab_email_says_management_prioritized_and_who(lab_members, manager):
    idea = published()
    transition(idea, S.PRIORITIZED, manager, ActorRole.MANAGEMENT)
    email = Notification.objects.filter(reason=Reason.MANAGEMENT_PRIORITIZED).first()
    text = email.subject + email.body_text
    assert "Horta no estacionamento" in text
    assert "priorizada pela Gestão" in text
    assert "Gestora Priorizadora" in email.body_text
    assert f"/ideias/{idea.pk}" in email.body_text


def test_the_author_email_tells_the_change(manager):
    idea = published()
    transition(idea, S.PRIORITIZED, manager, ActorRole.MANAGEMENT)
    email = Notification.objects.get(reason=Reason.STATUS_CHANGED)
    assert "Em avaliação" in email.body_text and "Priorizada" in email.body_text


def test_nobody_is_emailed_about_their_own_prioritization(lab_members):
    """A person with both roles prioritizing their own idea gets no e-mail at all."""
    both = UserFactory(lab=True, management=True)
    idea = published(author=both)
    transition(idea, S.PRIORITIZED, both, ActorRole.MANAGEMENT)
    assert both.pk not in recipients(Reason.MANAGEMENT_PRIORITIZED)
    assert recipients(Reason.MANAGEMENT_PRIORITIZED) == {member.pk for member in lab_members}
    assert not Notification.objects.filter(reason=Reason.STATUS_CHANGED).exists()


def test_inactive_lab_members_are_not_emailed(lab_members, manager):
    UserFactory(lab=True, is_active=False)
    idea = published()
    transition(idea, S.PRIORITIZED, manager, ActorRole.MANAGEMENT)
    assert recipients(Reason.MANAGEMENT_PRIORITIZED) == {member.pk for member in lab_members}


def test_a_lab_prioritization_does_not_email_the_lab(lab_members):
    idea = IdeaFactory(status=S.SENT_TO_MANAGEMENT)
    transition(idea, S.PRIORITIZED, lab_members[0], ActorRole.LAB)
    assert not recipients(Reason.MANAGEMENT_PRIORITIZED)
    assert recipients(Reason.STATUS_CHANGED) == {idea.author.pk}


def test_the_author_in_the_lab_gets_only_the_status_email(manager):
    """One e-mail per person: the author who is also in the Laboratório is told once."""
    idea = published(author__is_lab=True)
    transition(idea, S.PRIORITIZED, manager, ActorRole.MANAGEMENT)
    assert list(Notification.objects.values_list("recipient", "reason")) == [
        (idea.author.pk, Reason.STATUS_CHANGED)
    ]
