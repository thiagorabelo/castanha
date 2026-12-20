"""`STATUS_CHANGED` and `CONTENT_HIDDEN` (T105; FR-073, FR-074, contracts/notifications.md)."""

import pytest

from apps.curation.services import hide_comment, hide_idea, restore_comment, restore_idea
from apps.ideas.lifecycle import revert, transition
from apps.ideas.models import ActorRole, IdeaStatus
from apps.notifications.models import Notification
from tests.factories import CommentFactory, IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
S = IdeaStatus
Reason = Notification.Reason


@pytest.fixture
def lab():
    return UserFactory(lab=True)


def published(**fields):
    idea = IdeaFactory(title="Horta no estacionamento", **fields)
    transition(idea, S.IN_REVIEW, idea.author, ActorRole.AUTHOR)
    return idea


def test_publishing_writes_no_email():
    published()
    assert not Notification.objects.exists()


def test_a_lab_change_emails_the_author(lab):
    idea = published()
    transition(idea, S.REVIEW_CLOSED, lab, ActorRole.LAB)
    email = Notification.objects.get()
    assert (email.recipient, email.reason, email.idea) == (idea.author, Reason.STATUS_CHANGED, idea)
    text = email.subject + email.body_text
    assert "Horta no estacionamento" in text
    assert "Em avaliação" in email.body_text and "Avaliação encerrada" in email.body_text
    assert f"/ideias/{idea.pk}" in email.body_text
    assert "Justificativa" not in email.body_text


def test_every_forward_change_emails_the_author(lab):
    idea = published()
    for target in (S.SENT_TO_MANAGEMENT, S.PRIORITIZED, S.IN_EXECUTION, S.IMPLEMENTED):
        transition(idea, target, lab, ActorRole.LAB)
    emails = Notification.objects.filter(recipient=idea.author, reason=Reason.STATUS_CHANGED)
    assert emails.count() == 4


def test_a_revert_emails_the_author_with_the_justification(lab):
    idea = published()
    transition(idea, S.REVIEW_CLOSED, lab, ActorRole.LAB)
    revert(idea, lab, "A votação foi encerrada por engano.")
    email = Notification.objects.order_by("created_at").last()
    assert email.reason == Reason.STATUS_CHANGED and email.recipient == idea.author
    assert "A votação foi encerrada por engano." in email.body_text
    assert email.body_text.index("Avaliação encerrada") < email.body_text.index("Em avaliação")


def test_no_email_about_the_authors_own_change():
    idea = published(author__is_lab=True)
    transition(idea, S.REVIEW_CLOSED, idea.author, ActorRole.LAB)
    revert(idea, idea.author, "Engano")
    assert not Notification.objects.exists()


def test_no_status_email_to_an_inactive_author(lab):
    idea = published(author__is_active=False)
    transition(idea, S.REVIEW_CLOSED, lab, ActorRole.LAB)
    assert not Notification.objects.exists()


def test_hiding_an_idea_emails_the_author_with_the_justification(lab):
    idea = published()
    hide_idea(lab, idea, "Traz dados pessoais de terceiros.")
    email = Notification.objects.get()
    assert (email.recipient, email.reason) == (idea.author, Reason.CONTENT_HIDDEN)
    assert "Traz dados pessoais de terceiros." in email.body_text
    assert "Horta no estacionamento" in email.subject + email.body_text
    assert f"/ideias/{idea.pk}" in email.body_text


def test_hiding_a_comment_emails_its_author(lab):
    idea = published()
    comment = CommentFactory(idea=idea, text="Isso nunca vai dar certo, seus incompetentes.")
    hide_comment(lab, comment, "Ofensivo.")
    email = Notification.objects.get()
    assert (email.recipient, email.reason, email.idea) == (
        comment.author,
        Reason.CONTENT_HIDDEN,
        idea,
    )
    assert "Ofensivo." in email.body_text
    assert "comentário" in email.body_text
    assert f"/ideias/{idea.pk}" in email.body_text


def test_the_email_about_a_hidden_comment_does_not_reveal_the_idea_author(lab):
    idea = published(author__full_name="Ubaldina Ferraz Quixadá")
    hide_comment(lab, CommentFactory(idea=idea), "Fora do tema.")
    email = Notification.objects.get()
    text = email.subject + email.body_text
    for part in ("Ubaldina", "Quixadá", idea.author.email, str(idea.author.pk)):
        assert part not in text


def test_no_email_about_hiding_ones_own_content():
    lab = UserFactory(lab=True)
    idea = published(author=lab)
    hide_comment(lab, CommentFactory(idea=idea, author=lab), "Escrevi errado.")
    hide_idea(lab, idea, "Publiquei por engano.")
    assert not Notification.objects.exists()


def test_the_idea_author_in_the_lab_hiding_another_comment_emails_its_author():
    lab = UserFactory(lab=True)
    idea = published(author=lab)
    comment = CommentFactory(idea=idea)
    hide_comment(lab, comment, "Fora do tema.")
    assert Notification.objects.get().recipient == comment.author


def test_no_hidden_email_to_an_inactive_author(lab):
    idea = published()
    hide_comment(lab, CommentFactory(idea=idea, author__is_active=False), "Fora do tema.")
    assert not Notification.objects.exists()


def test_restoring_writes_no_email(lab):
    idea = published()
    comment = CommentFactory(idea=idea)
    hide_comment(lab, comment, "Fora do tema.")
    hide_idea(lab, idea, "Dados pessoais.")
    Notification.objects.all().delete()
    restore_comment(lab, comment)
    restore_idea(lab, idea)
    assert not Notification.objects.exists()
