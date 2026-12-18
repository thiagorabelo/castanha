"""The idea's state machine (research R6; table in data-model.md)."""

from django.db import transaction
from django.utils import timezone

from apps.ideas.models import ActorRole, Idea, IdeaStatus, StatusChange
from config.errors import DomainError

# Allowed (from, to) pairs per role. The Laboratório and Management rows come with US5 and US6.
TRANSITIONS = {
    ActorRole.AUTHOR: {(IdeaStatus.DRAFT, IdeaStatus.IN_REVIEW)},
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


@transaction.atomic
def transition(idea, to, actor, role):
    """Moves the idea, records the change and refreshes the given instance."""
    locked = Idea.objects.select_for_update().get(pk=idea.pk)
    _check(locked, to, actor, role)

    now = timezone.now()
    origin, locked.status = locked.status, to
    if origin == IdeaStatus.DRAFT:
        locked.published_at = now
    if origin == IdeaStatus.IN_REVIEW and not locked.author_revealed:
        locked.author_revealed = True  # never goes back to False (FR-061)
        locked.revealed_at = now
    locked.save(
        update_fields=["status", "published_at", "author_revealed", "revealed_at", "updated_at"]
    )
    change = StatusChange.objects.create(
        idea=locked,
        from_status=origin,
        to_status=to,
        actor=actor,
        actor_role=role,
        actor_is_author=actor.pk == locked.author_id,
    )
    idea.refresh_from_db()
    return change
