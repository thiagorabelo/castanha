"""Creates the e-mails (contracts/notifications.md)."""

import logging

from django.conf import settings
from django.db import transaction
from django.template import Context
from django.template.loader import get_template

from apps.ideas.policies import can_see_author
from apps.notifications import tasks
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


def notify(*, recipient, reason, idea, context=None):
    """Renders and stores one e-mail, sent after the commit. Returns None for inactive users.

    The template `emails/<reason>.txt` has the subject on the first line and the body after it. It
    receives `idea_title`, `idea_url` and, only if the recipient may see it, `author_name`. Extra
    values must be plain text or numbers, so that no object can carry the author into the e-mail.
    """
    if not recipient.is_active:
        return None
    values = {
        "idea_title": idea.title,
        "idea_url": f"{settings.APP_BASE_URL}/ideias/{idea.pk}",
        "author_name": idea.author.full_name if can_see_author(recipient, idea) else None,
    }
    for name, value in (context or {}).items():
        if name in values or not isinstance(value, (str, int, float, type(None))):
            raise TypeError(f"'{name}' is not allowed in the e-mail context")
        values[name] = value

    template = get_template(f"emails/{reason.lower()}.txt").template
    subject, _, body = template.render(Context(values, autoescape=False)).partition("\n")
    notification = Notification.objects.create(
        recipient=recipient,
        reason=reason,
        idea=idea,
        subject=" ".join(subject.split())[:200],
        body_text=body.strip() + "\n",
    )
    transaction.on_commit(lambda: _enqueue(notification.pk))
    return notification


def _enqueue(notification_id):
    try:
        tasks.enqueue(notification_id)
    except Exception as exc:  # broker down: the periodic job picks it up (FR-091)
        logger.warning("notification %s not queued: %s", notification_id, exc)
