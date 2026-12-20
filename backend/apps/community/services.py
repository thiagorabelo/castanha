"""Voting and comments (FR-030 to FR-045; research R8)."""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from django.db import transaction
from django.db.models import Count, Sum
from django.http import Http404

from apps.accounts.models import User
from apps.community.models import COMMENT_MAX_LENGTH, Comment, Vote
from apps.community.policies import VoteBlock, vote_block_reason
from apps.ideas.models import Idea
from apps.notifications.models import Notification
from apps.notifications.services import notify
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


# --- Comments (FR-040 to FR-045; contracts/api.md) -----------------------------------------------

EXCERPT_LENGTH = 300


@dataclass
class CommentNode:
    """A comment as one person may see it: a hidden one has no text and no name (data-model)."""

    id: UUID
    parent_id: UUID | None
    hidden: bool
    author: User | None
    text: str | None
    created_at: datetime
    replies: list[CommentNode] = field(default_factory=list)


def comment_node(viewer, comment):
    shown = not comment.is_hidden or viewer.is_lab
    return CommentNode(
        id=comment.pk,
        parent_id=comment.parent_id,
        hidden=comment.is_hidden,
        author=comment.author if shown else None,
        text=comment.text if shown else None,
        created_at=comment.created_at,
    )


def comment_tree(viewer, idea):
    """Every comment of the idea as a tree, oldest first. Replies to hidden ones are kept."""
    nodes = {}
    roots = []
    for comment in Comment.objects.filter(idea=idea).select_related("author"):
        node = nodes[comment.pk] = comment_node(viewer, comment)
        # Oldest first, so a parent was already seen when its reply comes.
        (nodes[comment.parent_id].replies if comment.parent_id else roots).append(node)
    return roots


def _valid_text(text):
    cleaned = text.strip() if isinstance(text, str) else ""
    if not cleaned or len(cleaned) > COMMENT_MAX_LENGTH or "\x00" in cleaned:
        raise DomainError(422, "validation_error", "Confira os dados: text.")
    return cleaned


def create_comment(user, idea, text, parent_id=None):
    """Stores a comment or a reply and writes the e-mails, in one transaction (FR-043, FR-044)."""
    text = _valid_text(text)
    with transaction.atomic():
        locked = (
            Idea.objects.select_for_update().select_related("author").filter(pk=idea.pk).first()
        )
        if locked is None:
            raise Http404
        # Hidden ideas take comments only from the Laboratório (FR-045).
        if not locked.discussion_open or (locked.is_hidden and not user.is_lab):
            raise DomainError(409, "discussion_closed", "A discussão desta ideia está encerrada.")
        parent = None
        if parent_id is not None:
            parent = (
                Comment.objects.select_related("author").filter(pk=parent_id, idea=locked).first()
            )
            if parent is None:
                raise DomainError(422, "validation_error", "Confira os dados: parent_id.")
        comment = Comment.objects.create(idea=locked, author=user, parent=parent, text=text)
        _notify(user, locked, parent, text)
    return comment


def _notify(commenter, idea, parent, text):
    """One e-mail per person and comment, never to whoever wrote it.

    The author of the idea who is also the author of the answered comment gets only the reply.
    """
    context = {
        "commenter_name": commenter.full_name,
        "excerpt": text if len(text) <= EXCERPT_LENGTH else text[:EXCERPT_LENGTH] + "…",
    }
    replied_to = parent.author if parent else None
    if replied_to and replied_to != commenter:
        notify(
            recipient=replied_to,
            reason=Notification.Reason.NEW_REPLY,
            idea=idea,
            context=context,
        )
    if idea.author != commenter and idea.author != replied_to:
        notify(
            recipient=idea.author,
            reason=Notification.Reason.NEW_COMMENT,
            idea=idea,
            context=context,
        )


def refresh_vote_totals(idea_ids):
    """Recalculates the totals of these ideas, locked. For the emergency panel (research R11)."""
    with transaction.atomic():
        for idea in Idea.objects.select_for_update().filter(pk__in=set(idea_ids)).order_by("pk"):
            idea.vote_sum, idea.vote_count = recalculated_totals(idea)
            idea.save(update_fields=["vote_sum", "vote_count", "updated_at"])
