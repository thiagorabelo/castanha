"""Every field that may identify the author goes through apps/ideas/policies.py (research R7)."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from ninja import Schema
from pydantic import AfterValidator, StringConstraints

from apps.attachments.schemas import AttachmentOut
from apps.community.policies import VoteBlock, vote_block_reason
from apps.ideas.lifecycle import allowed_transitions, can_prioritize, can_revert
from apps.ideas.models import DESCRIPTION_MAX_LENGTH, IdeaStatus
from apps.ideas.policies import can_see_author


def _no_null_character(value):
    if "\x00" in value:  # PostgreSQL cannot store it
        raise ValueError("invalid character")
    return value


Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=150),
    AfterValidator(_no_null_character),
]
Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH),
    AfterValidator(_no_null_character),
]


class IdeaIn(Schema):
    title: Title
    description: Description


class IdeaPatchIn(Schema):
    title: Title | None = None
    description: Description | None = None


class AuthorOut(Schema):
    id: UUID
    name: str

    @staticmethod
    def resolve_name(obj):
        return obj.full_name


class IdeaSummaryOut(Schema):
    id: UUID
    title: str
    status: IdeaStatus
    published_at: datetime | None
    average: float | None
    vote_count: int
    author: AuthorOut | None
    is_hidden: bool

    @staticmethod
    def resolve_author(obj, context):
        return obj.author if can_see_author(context["request"].user, obj) else None


class IdeaDetailOut(IdeaSummaryOut):
    description: str
    attachments: list[AttachmentOut]
    voting_open: bool
    discussion_open: bool
    editable: bool
    content_version: int | None
    my_vote: int | None
    can_vote: bool
    vote_block_reason: VoteBlock | None
    allowed_transitions: list[IdeaStatus]
    can_revert: bool
    can_prioritize: bool

    @staticmethod
    def resolve_attachments(obj):
        attachments = list(obj.attachments.all())
        for attachment in attachments:
            attachment.idea = obj  # the file name policy needs it
        return attachments

    @staticmethod
    def resolve_editable(obj, context):
        return obj.editable and obj.author_id == context["request"].user.pk

    @staticmethod
    def resolve_my_vote(obj, context):
        """Only the person's own stars (FR-035)."""
        return (
            obj.votes.filter(voter=context["request"].user).values_list("stars", flat=True).first()
        )

    @staticmethod
    def resolve_can_vote(obj, context):
        return vote_block_reason(context["request"].user, obj) is None

    @staticmethod
    def resolve_vote_block_reason(obj, context):
        """ "AUTHOR" only reaches the author, because it is about whoever asks (research R12)."""
        return vote_block_reason(context["request"].user, obj)

    @staticmethod
    def resolve_allowed_transitions(obj, context):
        """Empty for whoever may not change the status (contracts/api.md)."""
        return allowed_transitions(context["request"].user, obj)

    @staticmethod
    def resolve_can_revert(obj, context):
        return can_revert(context["request"].user, obj)

    @staticmethod
    def resolve_can_prioritize(obj, context):
        """Management's action, from the dashboard or the page of the idea (FR-086)."""
        return can_prioritize(context["request"].user, obj)

    @staticmethod
    def resolve_content_version(obj, context):
        is_author = obj.author_id == context["request"].user.pk
        return obj.content_version if is_author else None


class IdeaUpdatedOut(IdeaDetailOut):
    evaluation_cancelled: bool
