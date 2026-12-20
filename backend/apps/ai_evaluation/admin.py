from django.contrib import admin

from apps.ai_evaluation.models import AIEvaluation


@admin.register(AIEvaluation)
class AIEvaluationAdmin(admin.ModelAdmin):
    """The suggestions may repeat personal data of the idea, so they can be edited (FR-089)."""

    list_display = ["idea", "status", "evaluated_version", "requested_at", "completed_at"]
    list_filter = ["status"]
    raw_id_fields = ["idea"]
    fields = [
        "idea",
        "status",
        "evaluated_version",
        "cost_score",
        "feasibility_score",
        "execution_score",
        "suggestions",
        "skipped_attachments",
        "model_name",
        "failure_reason",
        "attempts",
        "timeout_cycles",
        "queued_at",
        "requested_at",
        "started_at",
        "completed_at",
    ]
    readonly_fields = [
        name
        for name in fields
        if name
        not in {"status", "cost_score", "feasibility_score", "execution_score", "suggestions"}
    ]

    def has_add_permission(self, request):
        return False
