"""E-mails are deleted after the retention period; nothing else is (T139; FR-094, FR-103)."""

from datetime import timedelta

import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.contrib.sessions.models import Session
from django.utils import timezone

from apps.accounts.models import AccessRefusal, RoleGrant
from apps.community.models import Comment, Vote
from apps.curation.models import ModerationAction
from apps.ideas.models import Idea, IdeaStatus, StatusChange
from apps.notifications.models import Notification
from apps.notifications.tasks import apply_retention
from tests.factories import (
    AccessRefusalFactory,
    CommentFactory,
    IdeaFactory,
    RoleGrantFactory,
    StatusChangeFactory,
    UserFactory,
    VoteFactory,
)

pytestmark = pytest.mark.django_db
Status = Notification.Status


def make(days_old, *, sent_days_ago=None, status=Status.PENDING):
    now = timezone.now()
    notification = Notification.objects.create(
        recipient=UserFactory(),
        reason=Notification.Reason.NEW_COMMENT,
        idea=IdeaFactory(status=IdeaStatus.IN_REVIEW),
        subject="Assunto",
        body_text="Texto",
        status=status,
    )
    Notification.objects.filter(pk=notification.pk).update(
        created_at=now - timedelta(days=days_old),
        sent_at=None if sent_days_ago is None else now - timedelta(days=sent_days_ago),
    )
    return notification


def remaining():
    return set(Notification.objects.values_list("pk", flat=True))


def test_sent_e_mails_go_after_the_period_from_the_sending(settings):
    settings.EMAIL_RETENTION_DAYS = 90
    old = make(200, sent_days_ago=91, status=Status.SENT)
    # Created long ago, but sent recently: the period counts from the sending.
    recent = make(200, sent_days_ago=89, status=Status.SENT)
    apply_retention()
    assert remaining() == {recent.pk}
    assert old.pk not in remaining()


@pytest.mark.parametrize("status", [Status.PENDING, Status.FAILED])
def test_never_delivered_go_after_the_period_from_the_creation(settings, status):
    settings.EMAIL_RETENTION_DAYS = 90
    old = make(91, status=status)
    recent = make(89, status=status)
    apply_retention()
    assert remaining() == {recent.pk}
    assert old.pk not in remaining()


def test_the_period_is_configurable(settings):
    settings.EMAIL_RETENTION_DAYS = 10
    old = make(11, sent_days_ago=11, status=Status.SENT)
    recent = make(9, sent_days_ago=9, status=Status.SENT)
    apply_retention()
    assert remaining() == {recent.pk}
    assert old.pk not in remaining()


def test_the_job_also_deletes_expired_access_refusals(settings):
    settings.ACCESS_REFUSAL_RETENTION_DAYS = 90
    old = AccessRefusalFactory()
    AccessRefusal.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=91))
    recent = AccessRefusalFactory()
    apply_retention()
    assert list(AccessRefusal.objects.all()) == [recent]


def test_the_job_also_deletes_expired_sessions():
    """They keep the ID token, with the name and the e-mail (research R2)."""
    now = timezone.now()
    Session.objects.create(session_key="old", session_data="x", expire_date=now - timedelta(1))
    Session.objects.create(session_key="open", session_data="x", expire_date=now + timedelta(1))
    apply_retention()
    assert list(Session.objects.values_list("pk", flat=True)) == ["open"]


def test_old_content_and_audit_records_are_kept(settings):
    """FR-103: only e-mails, access refusals and expired sessions are deleted."""
    settings.EMAIL_RETENTION_DAYS = 1
    settings.ACCESS_REFUSAL_RETENTION_DAYS = 1
    long_ago = timezone.now() - timedelta(days=3650)

    idea = IdeaFactory(status=IdeaStatus.ARCHIVED)
    VoteFactory(idea=idea)
    comment = CommentFactory(idea=idea)
    StatusChangeFactory(idea=idea)
    lab = UserFactory(lab=True)
    ModerationAction.objects.create(
        target_comment=comment,
        action=ModerationAction.Action.HIDE,
        justification="Motivo",
        actor=lab,
        actor_is_author=False,
    )
    RoleGrantFactory()
    LogEntry.objects.log_actions(
        user_id=lab.pk,
        queryset=[idea],
        action_flag=CHANGE,
        change_message="x",
        single_object=True,
    )
    Idea.objects.update(created_at=long_ago, published_at=long_ago)
    Vote.objects.update(updated_at=long_ago)
    Comment.objects.update(created_at=long_ago)
    LogEntry.objects.update(action_time=long_ago)

    counts = {
        model: model._base_manager.count()
        for model in (Idea, Vote, Comment, StatusChange, ModerationAction, RoleGrant, LogEntry)
    }
    apply_retention()
    assert counts == {model: model._base_manager.count() for model in counts}
    assert ContentType.objects.exists()


def test_the_job_is_scheduled_daily(settings):
    [entry] = [
        entry
        for entry in settings.CELERY_BEAT_SCHEDULE.values()
        if entry["task"] == "apps.notifications.tasks.apply_retention"
    ]
    assert entry["schedule"].remaining_estimate(timezone.now()) <= timedelta(days=1)
