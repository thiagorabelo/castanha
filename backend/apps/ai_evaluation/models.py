import uuid

from django.db import models
from django.db.models import Q
from django.utils import timezone

SCORES = ("cost_score", "feasibility_score", "execution_score")


class AIEvaluation(models.Model):
    """One request to the AI about one version of an idea (states in data-model.md)."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pendente"
        RUNNING = "RUNNING", "Em andamento"
        DONE = "DONE", "Concluída"
        FAILED = "FAILED", "Falhou"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.ForeignKey("ideas.Idea", models.CASCADE, related_name="ai_evaluations")
    status = models.CharField(max_length=7, choices=Status, default=Status.PENDING)
    evaluated_version = models.PositiveIntegerField()
    cost_score = models.PositiveSmallIntegerField(null=True, blank=True)
    feasibility_score = models.PositiveSmallIntegerField(null=True, blank=True)
    execution_score = models.PositiveSmallIntegerField(null=True, blank=True)
    suggestions = models.TextField(blank=True, default="")
    skipped_attachments = models.JSONField(default=list, blank=True)
    model_name = models.CharField(max_length=255, blank=True, default="")
    # Internal code; the author only sees that it failed.
    failure_reason = models.CharField(max_length=50, null=True, blank=True)  # noqa: DJ001
    attempts = models.PositiveSmallIntegerField(default=0)
    timeout_cycles = models.PositiveSmallIntegerField(default=0)
    queued_at = models.DateTimeField(default=timezone.now)
    requested_at = models.DateTimeField(default=timezone.now)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["idea"],
                condition=Q(status__in=["PENDING", "RUNNING"]),
                name="aievaluation_one_in_progress",
            ),
            models.CheckConstraint(
                condition=~Q(status="DONE")
                | Q(
                    **{f"{name}__isnull": False for name in SCORES},
                    suggestions__regex=r"\S",
                ),
                name="aievaluation_done_is_complete",
            ),
            *(
                models.CheckConstraint(
                    condition=Q(**{f"{name}__isnull": True}) | Q(**{f"{name}__range": (0, 5)}),
                    name=f"aievaluation_{name}_range",
                )
                for name in SCORES
            ),
        ]

    def __str__(self):
        return f"AIEvaluation {self.pk}"

    @property
    def outdated(self):
        """The content changed after the request (FR-020)."""
        return self.evaluated_version < self.idea.content_version
