from datetime import datetime

from ninja import Schema

from apps.ai_evaluation.models import AIEvaluation

DISCLAIMER = "Avaliação gerada automaticamente por IA; é apenas uma orientação."


class AIEvaluationOut(Schema):
    """Only for the author and the Laboratório: see `can_see_ai_evaluation`."""

    status: AIEvaluation.Status
    cost_score: int | None
    feasibility_score: int | None
    execution_score: int | None
    suggestions: str | None
    skipped_attachments: list[str]
    outdated: bool
    requested_at: datetime
    completed_at: datetime | None
    disclaimer: str = DISCLAIMER

    @staticmethod
    def resolve_suggestions(obj):
        return obj.suggestions or None

    @staticmethod
    def resolve_skipped_attachments(obj):
        """With the names these readers see in the list of attachments (FR-029)."""
        if not obj.skipped_attachments:
            return []
        names = dict(obj.idea.attachments.values_list("display_name", "original_name"))
        return [names.get(name, name) for name in obj.skipped_attachments]
