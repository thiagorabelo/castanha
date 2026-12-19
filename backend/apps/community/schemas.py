from uuid import UUID

from ninja import Schema
from pydantic import Field, StrictInt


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
