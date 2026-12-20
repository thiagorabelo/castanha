"""The idea's state machine (research R6; table in data-model.md)."""

from django.db import transaction
from django.utils import timezone

from apps.ideas.models import ActorRole, Idea, IdeaStatus, StatusChange
from apps.notifications.models import Notification
from apps.notifications.services import notify
from config.errors import DomainError

S = IdeaStatus

# Allowed (from, to) pairs per role. The Management row comes with US6.
TRANSITIONS = {
    ActorRole.AUTHOR: {(S.DRAFT, S.IN_REVIEW)},
    ActorRole.LAB: {  # FR-071
        (S.IN_REVIEW, S.REVIEW_CLOSED),
        (S.IN_REVIEW, S.SENT_TO_MANAGEMENT),
        (S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT),
        (S.SENT_TO_MANAGEMENT, S.PRIORITIZED),
        (S.PRIORITIZED, S.IN_EXECUTION),
        (S.IN_EXECUTION, S.IMPLEMENTED),
        (S.REVIEW_CLOSED, S.ARCHIVED),
        (S.SENT_TO_MANAGEMENT, S.ARCHIVED),
    },
}


class InvalidTransition(DomainError):
    def __init__(self):
        super().__init__(409, "invalid_transition", "Esta mudança de status não é permitida.")


class IdeaHidden(DomainError):
    def __init__(self):
        super().__init__(
            409, "idea_hidden", "A ideia está ocultada. Restaure-a antes de mudar o status."
        )


class RoleNotAllowed(DomainError):
    def __init__(self):
        super().__init__(403, "forbidden", "Seu perfil não permite esta mudança de status.")


class NothingToRevert(DomainError):
    def __init__(self):
        super().__init__(
            409,
            "nothing_to_revert",
            "Não há mudança de status para desfazer. A publicação não pode ser desfeita.",
        )


class MissingJustification(DomainError):
    def __init__(self):
        super().__init__(422, "validation_error", "Confira os dados: justification.")


def _holds_role(actor, role, idea):
    return {
        ActorRole.AUTHOR: actor.pk == idea.author_id,
        ActorRole.LAB: actor.is_lab,
        ActorRole.MANAGEMENT: actor.is_management,
    }[role]


def _check(idea, to, actor, role):
    if not _holds_role(actor, role, idea):
        raise RoleNotAllowed
    if idea.is_hidden:
        raise IdeaHidden
    pair = (idea.status, to)
    if pair not in TRANSITIONS.get(role, ()):
        if any(pair in pairs for pairs in TRANSITIONS.values()):
            raise RoleNotAllowed
        raise InvalidTransition


def _move(idea, to):
    """Sets the new status on the locked idea; leaving review reveals the author for good."""
    now = timezone.now()
    origin, idea.status = idea.status, to
    if origin == S.DRAFT:
        idea.published_at = now
    if origin == S.IN_REVIEW and not idea.author_revealed:
        idea.author_revealed = True  # never goes back to False (FR-061)
        idea.revealed_at = now
    idea.save(
        update_fields=["status", "published_at", "author_revealed", "revealed_at", "updated_at"]
    )
    return origin


def _notify_author(idea, change):
    """Every change made by someone else reaches the author by e-mail (FR-073, FR-088)."""
    if change.actor_is_author:
        return
    notify(
        recipient=idea.author,
        reason=Notification.Reason.STATUS_CHANGED,
        idea=idea,
        context={
            "from_status": S(change.from_status).label,
            "to_status": S(change.to_status).label,
            "justification": change.justification,
        },
    )


def _lock(idea):
    return Idea.objects.select_for_update().select_related("author").get(pk=idea.pk)


@transaction.atomic
def transition(idea, to, actor, role):
    """Moves the idea, records the change and refreshes the given instance."""
    locked = _lock(idea)
    _check(locked, to, actor, role)
    origin = _move(locked, to)
    change = StatusChange.objects.create(
        idea=locked,
        from_status=origin,
        to_status=to,
        actor=actor,
        actor_role=role,
        actor_is_author=actor.pk == locked.author_id,
    )
    _notify_author(locked, change)
    idea.refresh_from_db()
    return change


def _last_effective_change(idea):
    """The most recent change that is not a revert and was not reverted (data-model.md)."""
    return (
        StatusChange.objects.filter(idea=idea, is_revert=False, reverted_by__isnull=True)
        .order_by("-created_at")
        .first()
    )


def _revertible_change(idea):
    change = _last_effective_change(idea)
    if change is None or change.from_status == S.DRAFT or change.to_status != idea.status:
        return None
    return change


@transaction.atomic
def revert(idea, actor, justification):
    """Undoes the last effective change, one status at a time, never to a draft (FR-088)."""
    justification = justification.strip() if isinstance(justification, str) else ""
    if not justification:
        raise MissingJustification
    locked = _lock(idea)
    if not actor.is_lab:
        raise RoleNotAllowed
    if locked.is_hidden:
        raise IdeaHidden
    undone = _revertible_change(locked)
    if undone is None:
        raise NothingToRevert
    _move(locked, undone.from_status)
    change = StatusChange.objects.create(
        idea=locked,
        from_status=undone.to_status,
        to_status=undone.from_status,
        actor=actor,
        actor_role=ActorRole.LAB,
        actor_is_author=actor.pk == locked.author_id,
        is_revert=True,
        reverts=undone,
        justification=justification,
    )
    _notify_author(locked, change)
    idea.refresh_from_db()
    return change


def allowed_transitions(user, idea):
    """What the page may offer to this person. Management's prioritization arrives with US6."""
    if idea.is_hidden or not user.is_lab:
        return []
    return sorted(to for origin, to in TRANSITIONS[ActorRole.LAB] if origin == idea.status)


def can_revert(user, idea):
    return user.is_lab and not idea.is_hidden and _revertible_change(idea) is not None
