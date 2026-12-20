"""Comments and their e-mails never tell who the author is (T086; research R7, FR-041, FR-042).

Scenario 1: the author does not comment, so nothing anywhere has their name, id or e-mail.
Scenario 2: the author comments. Name and id then appear only in `CommentOut.author` (and as the
person who replied in a `NEW_REPLY`), with nothing that says "this is the author of the idea".
"""

import json

import pytest
from django.core import mail

from apps.ideas.models import IdeaStatus
from apps.notifications import tasks
from apps.notifications.models import Notification
from tests.conftest import logged_in
from tests.factories import CommentFactory, IdeaFactory, UserFactory

JSON = "application/json"
FLAGS = ("author", "is_author", "isauthor", "autor", "owner", "mine", "own")


@pytest.fixture(autouse=True)
def _settings(settings):
    settings.EMAIL_FROM = "catalogo@tre-pi.example"


@pytest.fixture
def idea(secret_author):
    return IdeaFactory(author=secret_author, status=IdeaStatus.IN_REVIEW)


@pytest.fixture
def send_all():
    """Sends every e-mail written so far and returns the messages, with their headers."""

    def send():
        for pk in Notification.objects.values_list("pk", flat=True):
            tasks.send_notification(str(pk))
        return [str(message.message()) for message in mail.outbox]

    return send


def url(idea):
    return f"/api/v1/ideas/{idea.pk}/comments"


# --- Scenario 1: the author does not comment ---------------------------------------------------


def test_comments_do_not_reveal_the_author(outsider, idea, assert_anonymous):
    other = CommentFactory(idea=idea, text="Comentário de uma pessoa")
    answers = [
        outsider.post(url(idea), {"text": "Meu comentário"}, JSON),
        outsider.post(url(idea), {"text": "Minha resposta", "parent_id": str(other.pk)}, JSON),
        outsider.get(url(idea)),
        outsider.get(f"/api/v1/ideas/{idea.pk}"),
    ]
    assert [answer.status_code for answer in answers] == [201, 201, 200, 200]
    for response in answers:
        assert_anonymous(response)


def test_a_refused_comment_does_not_reveal_the_author(outsider, secret_author, assert_anonymous):
    closed = IdeaFactory(author=secret_author, status=IdeaStatus.ARCHIVED)
    response = outsider.post(url(closed), {"text": "Tarde"}, JSON)
    assert response.status_code == 409
    assert_anonymous(response)


def test_the_e_mails_of_a_comment_do_not_carry_the_author(
    outsider, idea, secret_author, assert_anonymous, send_all
):
    """The reply is to someone else's comment, so only people who cannot see the author write."""
    parent = CommentFactory(idea=idea, author=UserFactory(full_name="Quem Comentou"))
    outsider.post(url(idea), {"text": "Resposta", "parent_id": str(parent.pk)}, JSON)
    messages = send_all()
    assert {n.recipient_id for n in Notification.objects.all()} == {
        parent.author.pk,
        secret_author.pk,
    }
    assert len(messages) == 2
    for notification in Notification.objects.all():
        assert_anonymous(notification.subject)
        assert_anonymous(notification.body_text)


def test_no_header_of_any_e_mail_has_the_author_except_to_the_author(
    outsider, idea, secret_author, send_all
):
    outsider.post(url(idea), {"text": "Gostei"}, JSON)
    [message] = send_all()
    headers, _, body = message.partition("\n\n")
    assert f"To: {secret_author.email}" in headers
    # The author is the recipient, but the sender is fixed and the name is nowhere else.
    assert "From: catalogo@tre-pi.example" in headers
    assert secret_author.full_name.split()[0].lower() not in (headers + body).lower()
    assert str(secret_author.pk) not in message and secret_author.oidc_sub not in message


# --- Scenario 2: the author comments -----------------------------------------------------------


def test_the_author_comment_has_nothing_that_says_so(secret_author, outsider, idea):
    logged_in(secret_author).post(url(idea), {"text": "Sou eu, esclarecendo"}, JSON)
    CommentFactory(idea=idea, text="Outro comentário", author=UserFactory())
    nodes = outsider.get(url(idea)).json()
    mine = next(node for node in nodes if node["text"] == "Sou eu, esclarecendo")
    other = next(node for node in nodes if node["text"] == "Outro comentário")
    assert set(mine) == set(other)
    assert set(mine["author"]) == set(other["author"]) == {"id", "name"}
    assert mine["hidden"] is other["hidden"] is False
    for key in mine:
        assert key.lower() not in FLAGS[1:], key


def test_the_name_and_id_appear_only_in_the_author_of_their_comment(secret_author, outsider, idea):
    logged_in(secret_author).post(url(idea), {"text": "Sou eu"}, JSON)
    CommentFactory(idea=idea, text="Outro", author=UserFactory())
    detail = outsider.get(f"/api/v1/ideas/{idea.pk}")
    assert detail.json()["author"] is None
    for needle in (secret_author.full_name, str(secret_author.pk), secret_author.email):
        assert needle not in detail.content.decode()

    nodes = outsider.get(url(idea)).json()
    stripped = json.dumps(
        [{**node, "author": None} if node["text"] == "Sou eu" else node for node in nodes]
    )
    for needle in (secret_author.full_name, str(secret_author.pk), secret_author.email):
        assert needle not in stripped
    assert any(node["author"]["name"] == secret_author.full_name for node in nodes)


def test_the_e_mail_of_a_reply_by_the_author_names_only_the_one_who_replied(
    secret_author, idea, send_all
):
    parent = CommentFactory(idea=idea, author=UserFactory(full_name="Quem Perguntou"))
    logged_in(secret_author).post(
        url(idea), {"text": "Respondendo.", "parent_id": str(parent.pk)}, JSON
    )
    [notification] = Notification.objects.all()
    assert notification.recipient == parent.author
    assert secret_author.full_name in notification.body_text  # as who replied
    text = (notification.subject + notification.body_text).lower()
    for word in ("autor da ideia", "autora da ideia", "sua ideia", "o autor", "a autora"):
        assert word not in text, word
    [message] = send_all()
    headers = message.partition("\n\n")[0]
    for secret in (secret_author.email, secret_author.username, secret_author.oidc_sub):
        assert secret not in headers
    assert "From: catalogo@tre-pi.example" in headers


def test_the_author_is_not_mentioned_in_the_subject_to_a_commenter(secret_author, idea):
    parent = CommentFactory(idea=idea)
    logged_in(secret_author).post(url(idea), {"text": "Oi", "parent_id": str(parent.pk)}, JSON)
    subject = Notification.objects.get().subject
    assert idea.title in subject
    assert secret_author.full_name not in subject


def test_a_hidden_comment_does_not_give_away_its_writer(
    outsider, idea, secret_author, assert_anonymous
):
    CommentFactory(idea=idea, author=secret_author, is_hidden=True, text="Apagado")
    response = outsider.get(url(idea))
    assert response.json()[0]["author"] is None
    assert_anonymous(response)
