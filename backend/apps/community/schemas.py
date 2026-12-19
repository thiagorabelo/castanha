from datetime import datetime
from typing import Annotated
from uuid import UUID

from ninja import Schema
from pydantic import AfterValidator, Field, StrictInt, StringConstraints

from apps.community.models import COMMENT_MAX_LENGTH
from apps.ideas.schemas import AuthorOut


class VoteIn(Schema):
    stars: StrictInt = Field(ge=1, le=5)


class VoteOut(Schema):
    average: float | None
    vote_count: int
    my_vote: int


class VoterOut(Schema):
    """Never has the stars (FR-035)."""

    id: UUID
    name: str

    @staticmethod
    def resolve_name(obj):
        return obj.full_name


def _no_null_character(value):
    if "\x00" in value:  # PostgreSQL cannot store it
        raise ValueError("invalid character")
    return value


CommentText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=COMMENT_MAX_LENGTH),
    AfterValidator(_no_null_character),
]


class CommentIn(Schema):
    text: CommentText
    parent_id: UUID | None = None


class CommentOut(Schema):
    """No field says who wrote the idea (FR-042). A hidden comment has no author and no text."""

    id: UUID
    parent_id: UUID | None
    hidden: bool
    author: AuthorOut | None
    text: str | None
    created_at: datetime
    replies: list[CommentOut]
