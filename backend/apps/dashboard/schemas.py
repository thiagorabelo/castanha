from datetime import date

from ninja import Field, Schema
from pydantic import model_validator

from apps.ai_evaluation.schemas import DISCLAIMER
from apps.ideas.schemas import IdeaSummaryOut


class AIScoresOut(Schema):
    """Only the scores: Management never gets the suggestions (FR-025)."""

    cost_score: int
    feasibility_score: int
    execution_score: int


class RankingItemOut(IdeaSummaryOut):
    """`author` follows the same policy as everywhere else (FR-085)."""

    ai: AIScoresOut | None
    ai_disclaimer: str = DISCLAIMER

    @staticmethod
    def resolve_ai(obj):
        if obj.ai_cost_score is None:
            return None
        return {
            "cost_score": obj.ai_cost_score,
            "feasibility_score": obj.ai_feasibility_score,
            "execution_score": obj.ai_execution_score,
        }


class PeriodIn(Schema):
    start: date | None = Field(None, alias="from")
    end: date | None = Field(None, alias="to")

    @model_validator(mode="after")
    def in_order(self):
        if self.start and self.end and self.start > self.end:
            raise ValueError("the period ends before it starts")
        return self


class ParticipationOut(Schema):
    ideas_published: int
    votes: int
    comments: int
    distinct_participants: int
