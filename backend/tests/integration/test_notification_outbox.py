"""E-mail outbox (T016; contracts/notifications.md)."""

import smtplib
from datetime import timedelta

import pytest
from django.core import mail
from django.db import transaction
from django.utils import timezone
from kombu.exceptions import OperationalError

from apps.ideas.models import IdeaStatus
from apps.notifications import tasks
from apps.notifications.models import Notification
from apps.notifications.services import notify
from tests.factories import IdeaFactory, UserFactory

REASON = Notification.Reason.NEW_COMMENT
TEMPLATE = """Novo comentário em "{{ idea_title }}"

{{ commenter_name }} comentou.{% if author_name %} Autoria: {{ author_name }}.{% endif %}
{{ idea_url }}
"""


@pytest.fixture(autouse=True)
def _template(settings, tmp_path):
    (tmp_path / "emails").mkdir()
    (tmp_path / "emails" / "new_comment.txt").write_text(TEMPLATE)
    settings.TEMPLATES = [{**settings.TEMPLATES[0], "DIRS": [tmp_path]}]
    settings.EMAIL_MAX_ATTEMPTS = 3
    settings.EMAIL_FROM = "catalogo@tre-pi.example"


@pytest.fixture
def eager(monkeypatch):
    """Runs the send task in-process as soon as it is queued."""
    monkeypatch.setattr(
        tasks.send_notification, "apply_async", lambda args, **kw: tasks.send_notification(*args)
    )


@pytest.fixture
def idea(db):
    return IdeaFactory(title="Filas & <senhas>", status=IdeaStatus.IN_REVIEW)


def create(idea, **kwargs):
    recipient = kwargs.pop("recipient", idea.author)
    context = {"commenter_name": "João D'Ávila", **kwargs}
    return notify(recipient=recipient, reason=REASON, idea=idea, context=context)


def age(notification, **delta):
    Notification.objects.filter(pk=notification.pk).update(
        created_at=timezone.now() - timedelta(**delta)
    )


@pytest.fixture
def broken_smtp(monkeypatch):
    def fail(self, *args, **kwargs):
        raise smtplib.SMTPServerDisconnected("maria.silva@tre-pi.example")

    monkeypatch.setattr("django.core.mail.EmailMessage.send", fail)


@pytest.mark.django_db
def test_rendered_at_the_event(idea):
    notification = create(idea)
    assert notification.subject == 'Novo comentário em "Filas & <senhas>"'
    assert notification.body_text.startswith("João D'Ávila comentou.")
    assert f"http://localhost:8080/ideias/{idea.pk}" in notification.body_text
    assert (notification.status, notification.attempts) == ("PENDING", 0)


@pytest.mark.django_db
def test_subject_is_a_single_line_within_the_limit():
    idea = IdeaFactory(title="a\nBcc: x@y.z " + "t" * 130, status=IdeaStatus.IN_REVIEW)
    subject = create(idea).subject
    assert "\n" not in subject and len(subject) <= 200


@pytest.mark.django_db
def test_author_reaches_the_template_only_when_the_policy_allows(idea):
    name = idea.author.full_name
    assert name in create(idea).body_text
    assert name in create(idea, recipient=UserFactory(lab=True)).body_text
    assert name not in create(idea, recipient=UserFactory()).body_text
    assert name not in create(idea, recipient=UserFactory(management=True)).body_text


@pytest.mark.django_db
def test_objects_and_the_author_cannot_be_passed_in_the_context(idea):
    for context in ({"author": idea.author}, {"idea": idea}, {"author_name": "x"}):
        with pytest.raises(TypeError):
            create(idea, recipient=UserFactory(), **context)
    assert not Notification.objects.exists()


@pytest.mark.django_db
def test_nothing_is_created_for_inactive_users(idea):
    assert create(idea, recipient=UserFactory(is_active=False)) is None
    assert not Notification.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_sent_only_after_the_commit(idea, eager):
    with transaction.atomic():
        notification = create(idea)
        assert mail.outbox == []
    [message] = mail.outbox
    assert message.from_email == "catalogo@tre-pi.example"
    assert message.to == [idea.author.email]
    notification.refresh_from_db()
    assert notification.status == "SENT" and notification.sent_at and notification.attempts == 1


@pytest.mark.django_db(transaction=True)
def test_rolled_back_with_the_event(idea, eager):
    with pytest.raises(RuntimeError), transaction.atomic():
        create(idea)
        raise RuntimeError
    assert not Notification.objects.exists() and mail.outbox == []


@pytest.mark.django_db(transaction=True)
def test_redis_down_does_not_break_the_action(idea, monkeypatch):
    def down(*args, **kwargs):
        raise OperationalError("redis")

    monkeypatch.setattr(tasks.send_notification, "apply_async", down)
    notification = create(idea)
    assert Notification.objects.get() == notification

    queued = []
    monkeypatch.setattr(
        tasks.send_notification, "apply_async", lambda args, **kw: queued.append(args)
    )
    tasks.resend_pending_notifications()
    assert queued == []  # less than a minute old
    age(notification, seconds=61)
    tasks.resend_pending_notifications()
    assert queued == [(str(notification.pk),)]


@pytest.mark.django_db(transaction=True)
def test_smtp_down_does_not_break_the_action(idea, eager, broken_smtp):
    notification = create(idea)
    notification.refresh_from_db()
    assert (notification.status, notification.attempts) == ("FAILED", 1)
    assert notification.last_error == "SMTPServerDisconnected"


@pytest.mark.django_db
def test_retries_back_off_until_the_maximum(idea, eager, broken_smtp):
    notification = create(idea)

    def attempts_at(**delta):
        age(notification, **delta)
        tasks.resend_pending_notifications()
        notification.refresh_from_db()
        return notification.attempts

    assert attempts_at(seconds=61) == 1
    assert attempts_at(seconds=90) == 2
    assert attempts_at(minutes=2) == 2  # the next one is due at 3 minutes
    assert attempts_at(minutes=3, seconds=1) == 3
    assert attempts_at(days=2) == 3  # EMAIL_MAX_ATTEMPTS
    assert notification.status == "FAILED"


@pytest.mark.django_db
def test_recovers_when_smtp_is_back(idea, eager):
    notification = create(idea)
    Notification.objects.update(status="FAILED", attempts=1, last_error="OSError")
    age(notification, minutes=5)
    tasks.resend_pending_notifications()
    notification.refresh_from_db()
    assert (notification.status, notification.last_error) == ("SENT", None)
    assert len(mail.outbox) == 1


@pytest.mark.django_db
def test_a_repeated_task_does_not_send_twice(idea):
    notification = create(idea)
    for _ in range(3):
        tasks.send_notification(str(notification.pk))
    assert len(mail.outbox) == 1
    tasks.send_notification("00000000-0000-0000-0000-000000000000")  # deleted meanwhile
