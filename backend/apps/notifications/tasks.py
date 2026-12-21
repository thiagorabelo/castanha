"""Sends the outbox (contracts/notifications.md, "Garantias de entrega").

There is a single retry mechanism: the job that runs every minute. Attempt n+1 is due 2**n - 1
minutes after the creation, which gives exponential intervals without storing another date.
"""

import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMessage
from django.core.management import call_command
from django.db import transaction
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.accounts.retention import delete_expired_access_refusals
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)
Status = Notification.Status


def _is_due(notification, now):
    return now >= notification.created_at + timedelta(minutes=2**notification.attempts - 1)


def _unsent():
    return Notification.objects.exclude(status=Status.SENT).filter(
        attempts__lt=settings.EMAIL_MAX_ATTEMPTS
    )


def enqueue(notification_id):
    send_notification.apply_async((str(notification_id),), retry=False)


@shared_task
def send_notification(notification_id):
    """Safe to run more than once: the row is locked and checked again before sending."""
    with transaction.atomic():
        notification = (
            _unsent()
            .select_for_update(skip_locked=True, of=("self",))
            .select_related("recipient")
            .filter(pk=notification_id)
            .first()
        )
        now = timezone.now()
        if notification is None or not _is_due(notification, now):
            return
        notification.attempts += 1
        try:
            EmailMessage(
                notification.subject,
                notification.body_text,
                settings.EMAIL_FROM,
                [notification.recipient.email],
            ).send()
        except Exception as exc:  # any delivery problem is retried later
            notification.status = Status.FAILED
            notification.last_error = type(exc).__name__
            logger.warning("notification %s not sent: %s", notification_id, exc)
        else:
            notification.status = Status.SENT
            notification.sent_at = now
            notification.last_error = None
        notification.save(update_fields=["attempts", "status", "last_error", "sent_at"])


@shared_task
def resend_pending_notifications():
    """Every minute: e-mails never queued and the failed ones whose next attempt is due."""
    now = timezone.now()
    candidates = _unsent().filter(created_at__lte=now - timedelta(minutes=1))
    for notification in candidates.order_by("created_at").only("created_at", "attempts"):
        if _is_due(notification, now):
            enqueue(notification.pk)


@shared_task
def apply_retention():
    """Daily: e-mails and access refusals past their periods (FR-094, FR-107) and expired sessions.

    The sessions keep the ID token, with the name and the e-mail of the person (research R2).
    Nothing else is deleted automatically (FR-103).
    """
    limit = timezone.now() - timedelta(days=settings.EMAIL_RETENTION_DAYS)
    emails, _ = (
        Notification.objects.annotate(reference=Coalesce("sent_at", "created_at"))
        .filter(reference__lt=limit)
        .delete()
    )
    refusals = delete_expired_access_refusals()
    call_command("clearsessions")
    logger.info("retention: %s e-mails and %s access refusals deleted", emails, refusals)
