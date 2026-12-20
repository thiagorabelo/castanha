"""Hiding and restoring ideas and comments (FR-074 to FR-079).

Always a human action of the Laboratório: nothing here is called by the AI or by a job (FR-076).
Nothing is deleted: votes, comments and replies stay (FR-077).
"""

from django.db import transaction

from apps.community.models import Comment
from apps.curation.models import ModerationAction
from apps.ideas.models import Idea, IdeaStatus
from apps.notifications.models import Notification
from apps.notifications.services import notify
from config.errors import DomainError

Action = ModerationAction.Action
EXCERPT_LENGTH = 300


def _require_lab(actor):
    if not actor.is_lab:
        raise DomainError(403, "forbidden", "Só o Laboratório de Inovação modera conteúdo.")


def _clean(justification, *, required):
    cleaned = justification.strip() if isinstance(justification, str) else ""
    if "\x00" in cleaned or (required and not cleaned):
        raise DomainError(422, "validation_error", "Confira os dados: justification.")
    return cleaned or None


def _check_state(target, hiding):
    if hiding and target.is_hidden:
        raise DomainError(409, "already_hidden", "Este conteúdo já está ocultado.")
    if not hiding and not target.is_hidden:
        raise DomainError(409, "not_hidden", "Este conteúdo não está ocultado.")


def _set_idea_hidden(actor, idea, justification, hiding):
    _require_lab(actor)
    justification = _clean(justification, required=hiding)
    with transaction.atomic():
        locked = Idea.objects.select_for_update().select_related("author").get(pk=idea.pk)
        if locked.status == IdeaStatus.DRAFT:
            raise DomainError(409, "not_published", "Só ideias publicadas podem ser moderadas.")
        _check_state(locked, hiding)
        locked.is_hidden = hiding
        locked.save(update_fields=["is_hidden", "updated_at"])
        action = ModerationAction.objects.create(
            target_idea=locked,
            action=Action.HIDE if hiding else Action.RESTORE,
            justification=justification,
            actor=actor,
            actor_is_author=actor.pk == locked.author_id,
        )
        if hiding and actor.pk != locked.author_id:
            _notify_hidden(locked.author, locked, justification)
    idea.refresh_from_db()
    return action


def _set_comment_hidden(actor, comment, justification, hiding):
    _require_lab(actor)
    justification = _clean(justification, required=hiding)
    with transaction.atomic():
        locked = (
            Comment.objects.select_for_update(of=("self",))
            .select_related("author", "idea__author")
            .get(pk=comment.pk)
        )
        _check_state(locked, hiding)
        locked.is_hidden = hiding
        locked.save(update_fields=["is_hidden"])
        idea = locked.idea
        action = ModerationAction.objects.create(
            target_comment=locked,
            action=Action.HIDE if hiding else Action.RESTORE,
            justification=justification,
            actor=actor,
            actor_is_author=actor.pk in (locked.author_id, idea.author_id),
        )
        if hiding and actor.pk != locked.author_id:
            text = locked.text
            excerpt = text if len(text) <= EXCERPT_LENGTH else text[:EXCERPT_LENGTH] + "…"
            _notify_hidden(locked.author, idea, justification, excerpt)
    comment.refresh_from_db()
    return action


def _notify_hidden(recipient, idea, justification, excerpt=None):
    """To the author of the content only; the excerpt marks a comment.

    The template never names the author of the idea.
    """
    notify(
        recipient=recipient,
        reason=Notification.Reason.CONTENT_HIDDEN,
        idea=idea,
        context={"justification": justification, "excerpt": excerpt},
    )


def hide_idea(actor, idea, justification):
    return _set_idea_hidden(actor, idea, justification, hiding=True)


def restore_idea(actor, idea, justification=None):
    return _set_idea_hidden(actor, idea, justification, hiding=False)


def hide_comment(actor, comment, justification):
    return _set_comment_hidden(actor, comment, justification, hiding=True)


def restore_comment(actor, comment, justification=None):
    return _set_comment_hidden(actor, comment, justification, hiding=False)
