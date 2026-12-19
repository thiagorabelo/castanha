"""Voting (FR-030 to FR-037; research R8)."""

from dataclasses import dataclass

from django.db import transaction
from django.db.models import Count, Sum
from django.http import Http404

from apps.accounts.models import User
from apps.community.models import Vote
from apps.community.policies import VoteBlock, vote_block_reason
from apps.ideas.models import Idea
from config.errors import DomainError

REFUSALS = {
    VoteBlock.VOTING_CLOSED: (409, "voting_closed", "A votação desta ideia está encerrada."),
    VoteBlock.AUTHOR: (403, "author_cannot_vote", "Você não pode avaliar a sua própria ideia."),
    VoteBlock.LAB: (
        403,
        "lab_cannot_vote",
        "Quem integra o Laboratório de Inovação não avalia ideias.",
    ),
    VoteBlock.EMERGENCY_ADMIN: (
        403,
        "emergency_admin_cannot_vote",
        "Quem tem acesso ao painel de emergência não avalia ideias.",
    ),
    VoteBlock.FORMER_LAB: (
        403,
        "former_lab_cannot_vote",
        "Esta ideia foi publicada antes da sua saída do Laboratório de Inovação. "
        "Você não pode avaliá-la.",
    ),
}


@dataclass
class VoteResult:
    average: float | None
    vote_count: int
    my_vote: int


def recalculated_totals(idea):
    """`(vote_sum, vote_count)` from the votes themselves."""
    totals = Vote.objects.filter(idea=idea).aggregate(total=Sum("stars"), count=Count("pk"))
    return totals["total"] or 0, totals["count"]


def cast_vote(user, idea, stars):
    """Inserts or swaps the vote and refreshes the totals, with the idea locked."""
    if not 1 <= stars <= 5:
        raise DomainError(422, "validation_error", "Confira os dados: stars.")
    with transaction.atomic():
        locked = Idea.objects.select_for_update().filter(pk=idea.pk).first()
        if locked is None:
            raise Http404
        reason = vote_block_reason(user, locked)
        if reason is not None:
            raise DomainError(*REFUSALS[reason])
        vote, created = Vote.objects.get_or_create(
            idea=locked, voter=user, defaults={"stars": stars}
        )
        if created or vote.stars != stars:  # the date of the last change is only for real changes
            if not created:
                vote.stars = stars
                vote.save(update_fields=["stars", "updated_at"])
            locked.vote_sum, locked.vote_count = recalculated_totals(locked)
            locked.save(update_fields=["vote_sum", "vote_count", "updated_at"])
    idea.refresh_from_db()
    return VoteResult(idea.average, idea.vote_count, stars)


def voters(idea):
    """Who voted, by name. The stars are not selected, so they cannot leak (FR-035)."""
    return User.objects.filter(votes__idea=idea).only("id", "full_name").order_by("full_name", "pk")
