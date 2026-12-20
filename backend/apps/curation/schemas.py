from datetime import datetime
from typing import Annotated, Literal

from ninja import Schema
from pydantic import AfterValidator, StringConstraints

from apps.ideas.models import ActorRole, IdeaStatus
from apps.ideas.schemas import AuthorOut

JUSTIFICATION_MAX_LENGTH = 2000


def _no_null_character(value):
    if "\x00" in value:  # PostgreSQL cannot store it
        raise ValueError("invalid character")
    return value


Justification = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=JUSTIFICATION_MAX_LENGTH),
    AfterValidator(_no_null_character),
]


class TransitionIn(Schema):
    """The confirmation is asked by the interface (FR-072).

    `as_role` is for someone with both roles; without it, see `lifecycle.resolve_role`.
    """

    to_status: IdeaStatus
    as_role: Literal["LAB", "MANAGEMENT"] | None = None


class JustificationIn(Schema):
    justification: Justification


class OptionalJustificationIn(Schema):
    justification: Justification | None = None


class StatusChangeOut(Schema):
    """Only for the Laboratório, who already sees the author (FR-060)."""

    from_status: IdeaStatus
    to_status: IdeaStatus
    actor: AuthorOut
    actor_role: ActorRole
    actor_is_author: bool
    is_revert: bool
    justification: str | None
    created_at: datetime
