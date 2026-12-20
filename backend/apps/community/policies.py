"""Who may vote on an idea (research R12; FR-031, FR-033, FR-036, FR-037).

The vote service and the `can_vote` field use this one function.
"""

from django.db import models

from apps.accounts.models import RoleGrant
from apps.accounts.policies import has_emergency_access
from apps.ideas.models import IdeaStatus


class VoteBlock(models.TextChoices):
    VOTING_CLOSED = "VOTING_CLOSED"
    AUTHOR = "AUTHOR"
    LAB = "LAB"
    EMERGENCY_ADMIN = "EMERGENCY_ADMIN"
    FORMER_LAB = "FORMER_LAB"


def _left_lab_after(user, idea):
    """The idea was published before the most recent exit from the Laboratório."""
    left_at = (
        RoleGrant.objects.filter(
            subject=user, role=RoleGrant.Role.LAB, action=RoleGrant.Action.REVOKE
        )
        .order_by("-created_at")
        .values_list("created_at", flat=True)
        .first()
    )
    return left_at is not None and idea.published_at <= left_at


def vote_block_reason(user, idea):
    """The first reason that applies, or None when the vote is allowed."""
    if idea.status != IdeaStatus.IN_REVIEW:
        return VoteBlock.VOTING_CLOSED
    if idea.author_id == user.pk:
        return VoteBlock.AUTHOR
    if user.is_lab:
        return VoteBlock.LAB
    if has_emergency_access(user):
        return VoteBlock.EMERGENCY_ADMIN
    if _left_lab_after(user, idea):
        return VoteBlock.FORMER_LAB
    return None
